"""Strict FD001 validation and Spark transformation; labels are separate from features."""

import json
import math
import os
import shutil
import uuid
from pathlib import Path

from aero_maintenance.ingestion.acquire import FILES, sha256

COLUMNS = (
    ["engine_id", "cycle"]
    + [f"setting_{i}" for i in range(1, 4)]
    + [f"sensor_{i:02d}" for i in range(1, 22)]
)
VERSION = "1"


def parse_measurements(path: Path) -> tuple[list[tuple], dict]:
    rows, seen, cycles = [], set(), {}
    for number, line in enumerate(path.read_text().splitlines(), 1):
        tokens = line.split()
        if len(tokens) != 26:
            raise ValueError(f"{path.name}:{number}: expected 26 fields")
        values = [float(token) for token in tokens]
        if not all(math.isfinite(value) for value in values):
            raise ValueError(f"{path.name}:{number}: missing/nonfinite value")
        if any(value <= 0 or not value.is_integer() for value in values[:2]):
            raise ValueError("Engine IDs and cycles must be positive integers")
        key = (int(values[0]), int(values[1]))
        if key in seen:
            raise ValueError(f"Duplicate engine/cycle: {key}")
        seen.add(key)
        cycles.setdefault(key[0], []).append(key[1])
        rows.append((*key, *values[2:]))
    if not rows:
        raise ValueError("Empty measurement file")
    if sorted(cycles) != list(range(1, len(cycles) + 1)):
        raise ValueError("Engine IDs must be contiguous from one")
    for sequence in cycles.values():
        if sorted(sequence) != list(range(1, len(sequence) + 1)):
            raise ValueError("Cycles must be contiguous from one")
    return rows, {
        "rows": len(rows),
        "engines": len(cycles),
        "missing": 0,
        "duplicates": 0,
        "invalid_cycles": 0,
    }


def transform(bronze: Path, silver: Path, spark) -> Path:
    from pyspark.sql import Window
    from pyspark.sql import functions as F
    from pyspark.sql.types import DoubleType, IntegerType, StructField, StructType

    manifest = json.loads((bronze / "manifest.json").read_text())
    for name in FILES:
        if sha256(bronze / name) != manifest["files"][name]:
            raise ValueError("Bronze integrity violation")
    origin = "synthetic" if manifest["synthetic"] else "nasa"
    run_id = origin + "-FD001-" + manifest["archive_sha256"] + "-v" + VERSION
    destination = silver / origin / "FD001" / run_id
    if (destination / "_SUCCESS.json").exists():
        complete = json.loads((destination / "_SUCCESS.json").read_text())
        for name, checksum in complete["outputs"].items():
            if sha256(destination / name) != checksum:
                raise ValueError("Silver integrity violation; remove corrupt version and rerun")
        return destination
    destination.parent.mkdir(parents=True, exist_ok=True)
    stage = destination.parent / (".staging-" + uuid.uuid4().hex)
    stage.mkdir()
    schema = StructType(
        [
            StructField(name, IntegerType() if i < 2 else DoubleType(), False)
            for i, name in enumerate(COLUMNS)
        ]
    )
    quality = {}
    try:
        for split in ["train", "test"]:
            rows, quality[split] = parse_measurements(bronze / f"{split}_FD001.txt")
            frame = spark.createDataFrame(rows, schema)
            maximum = F.max("cycle").over(Window.partitionBy("engine_id"))
            labels = frame.select("engine_id", "cycle", (maximum - F.col("cycle")).alias("rul"))
            if split == "test":
                raw = (bronze / "RUL_FD001.txt").read_text().splitlines()
                offsets = [int(line.strip()) for line in raw]
                if len(offsets) != quality[split]["engines"] or any(x < 0 for x in offsets):
                    raise ValueError("Invalid official test RUL labels")
                endpoint = spark.createDataFrame(
                    list(enumerate(offsets, 1)), ["engine_id", "offset"]
                )
                labels = labels.join(endpoint, "engine_id").select(
                    "engine_id", "cycle", (F.col("rul") + F.col("offset")).alias("rul")
                )
            # Descriptive anomaly screening only; never remove plausible degradation readings.
            stats = frame.select(*[F.stddev_pop(c).alias(c) for c in COLUMNS[2:]]).first().asDict()
            quality[split]["constant_columns"] = [c for c, value in stats.items() if value == 0]
            quality[split]["ranges"] = (
                frame.agg(
                    *[
                        expression
                        for c in COLUMNS[2:]
                        for expression in [F.min(c).alias(c + "_min"), F.max(c).alias(c + "_max")]
                    ]
                )
                .first()
                .asDict()
            )
            frame.orderBy("engine_id", "cycle").write.parquet(str(stage / split / "measurements"))
            labels.write.parquet(str(stage / split / "labels"))
        report = {
            "run_id": run_id,
            "transform_version": VERSION,
            "provenance": manifest,
            "quality": quality,
        }
        report["outputs"] = {str(p.relative_to(stage)): sha256(p) for p in stage.rglob("*.parquet")}
        (stage / "_SUCCESS.json").write_text(json.dumps(report, indent=2))
        os.rename(stage, destination)
    finally:
        if stage.exists():
            shutil.rmtree(stage)
    return destination
