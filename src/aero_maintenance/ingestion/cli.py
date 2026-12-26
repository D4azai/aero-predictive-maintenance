"""Run acquisition, Spark ETL and optional warehouse loading."""

import argparse
import os
from pathlib import Path

from aero_maintenance.ingestion.acquire import acquire
from aero_maintenance.processing.etl import transform
from aero_maintenance.utils.config import Settings
from aero_maintenance.utils.logging import configure_logging


def main() -> None:
    settings = Settings()
    parser = argparse.ArgumentParser()
    parser.add_argument("--archive", type=Path)
    parser.add_argument("--synthetic", action="store_true")
    parser.add_argument("--data-root", type=Path, default=settings.data_root)
    parser.add_argument("--load-postgres", action="store_true")
    args = parser.parse_args()
    if args.synthetic and args.archive is None:
        parser.error("--synthetic requires an explicitly supplied fixture archive")
    logger = configure_logging(settings.log_level)
    from pyspark.sql import SparkSession

    spark = SparkSession.builder.master("local[2]").appName("aero-etl").getOrCreate()
    try:
        logger.info("ETL started")
        bronze = acquire(args.data_root / "bronze", args.archive, args.synthetic)
        silver = transform(bronze, args.data_root / "silver", spark)
        if args.load_postgres:
            from aero_maintenance.processing.warehouse import load

            load(silver, spark, os.environ["AERO_DATABASE_URL"])
        logger.info("ETL succeeded: %s", silver)
    except Exception:
        logger.error("ETL failed; inspect validation error and retry unchanged inputs")
        raise
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
