"""Transactional PostgreSQL load with atomic replacement of a versioned dataset."""

import json
from pathlib import Path

import psycopg
from psycopg import sql

from aero_maintenance.ingestion.acquire import sha256
from aero_maintenance.processing.etl import COLUMNS


def load(silver: Path, spark, dsn: str) -> None:
    report = json.loads((silver / "_SUCCESS.json").read_text())
    for name, checksum in report["outputs"].items():
        if sha256(silver / name) != checksum:
            raise ValueError("Silver integrity violation")
    run_id = report["run_id"]
    definitions = ", ".join(
        f"{c} {'integer' if i < 2 else 'double precision'} NOT NULL" for i, c in enumerate(COLUMNS)
    )
    with psycopg.connect(dsn) as conn:
        conn.execute("SELECT pg_advisory_xact_lock(819237)")
        conn.execute("CREATE SCHEMA IF NOT EXISTS silver")
        conn.execute(
            f"CREATE TABLE IF NOT EXISTS silver.measurements (run_id text, "
            f"split text, {definitions}, PRIMARY KEY(run_id, split, engine_id, cycle))"
        )
        conn.execute(
            "CREATE TABLE IF NOT EXISTS silver.labels (run_id text, split text, "
            "engine_id integer, cycle integer, rul integer CHECK(rul >= 0), "
            "PRIMARY KEY(run_id, split, engine_id, cycle))"
        )
        conn.execute(
            "CREATE TABLE IF NOT EXISTS silver.runs (run_id text PRIMARY KEY, metadata jsonb)"
        )
        for table in ["measurements", "labels"]:
            conn.execute(
                sql.SQL("DELETE FROM silver.{} WHERE run_id = %s").format(sql.Identifier(table)),
                (run_id,),
            )
            for split in ["train", "test"]:
                frame = spark.read.parquet(str(silver / split / table))
                columns = COLUMNS if table == "measurements" else ["engine_id", "cycle", "rul"]
                with conn.cursor().copy(
                    sql.SQL("COPY silver.{} FROM STDIN").format(sql.Identifier(table))
                ) as copy:
                    for row in frame.select(*columns).toLocalIterator():
                        copy.write_row((run_id, split, *row))
        conn.execute(
            "INSERT INTO silver.runs VALUES (%s, %s) ON CONFLICT(run_id) DO UPDATE "
            "SET metadata = EXCLUDED.metadata",
            (run_id, json.dumps(report)),
        )
