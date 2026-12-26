"""Real FD001 acceptance checks, including transactional retry and rollback."""

import json
import os
from pathlib import Path
from unittest.mock import patch
from urllib.parse import quote

import psycopg
from dotenv import load_dotenv
from pyspark.sql import SparkSession

from aero_maintenance.processing.etl import transform
from aero_maintenance.processing.warehouse import load


def main() -> None:
    load_dotenv()
    dsn = (
        f"postgresql://{quote(os.environ.get('POSTGRES_USER', 'aero'), safe='')}:"
        f"{quote(os.environ['POSTGRES_PASSWORD'], safe='')}@127.0.0.1:5432/"
        f"{os.environ.get('POSTGRES_DB', 'aero')}"
    )
    spark = SparkSession.builder.master("local[2]").appName("aero-verification").getOrCreate()
    try:
        bronze = next(Path("data/bronze/nasa/FD001").iterdir())
        silver = transform(bronze, Path("data/silver"), spark)
        assert transform(bronze, Path("data/silver"), spark) == silver
        report = json.loads((silver / "_SUCCESS.json").read_text())
        assert report["quality"]["train"]["rows"] == 20631
        assert report["quality"]["test"]["rows"] == 13096
        for split in ["train", "test"]:
            labels = spark.read.parquet(str(silver / split / "labels"))
            endpoints = labels.groupBy("engine_id").max("cycle")
            last = (
                labels.join(endpoints, "engine_id")
                .filter(labels.cycle == endpoints["max(cycle)"])
                .select("engine_id", "rul")
            )
            expected = (
                [0] * 100
                if split == "train"
                else [int(x) for x in (bronze / "RUL_FD001.txt").read_text().split()]
            )
            assert [r.rul for r in last.orderBy("engine_id").collect()] == expected
        load(silver, spark, dsn)
        load(silver, spark, dsn)
        with psycopg.connect(dsn) as conn:
            for table in ["measurements", "labels"]:
                result = conn.execute(
                    f"SELECT split, count(*) FROM silver.{table} WHERE run_id = %s GROUP BY split",
                    (report["run_id"],),
                ).fetchall()
                assert dict(result) == {"train": 20631, "test": 13096}
        # Fail after the DELETE inside the load transaction; prior rows must survive.
        with patch.object(spark.read.__class__, "parquet", side_effect=RuntimeError("injected")):
            try:
                load(silver, spark, dsn)
            except RuntimeError:
                pass
            else:
                raise AssertionError("Injected load failure did not occur")
        with psycopg.connect(dsn) as conn:
            assert (
                conn.execute(
                    "SELECT count(*) FROM silver.measurements WHERE run_id = %s",
                    (report["run_id"],),
                ).fetchone()[0]
                == 33727
            )
        print("FD001 Parquet, endpoint labels, repeated loads and rollback verified")
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
