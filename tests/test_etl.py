"""Artificial fixtures: these values are not NASA observations."""

import zipfile

import pytest

from aero_maintenance.ingestion.acquire import acquire
from aero_maintenance.processing.etl import parse_measurements, transform


def fixture_archive(tmp_path, labels="5\n8\n"):
    archive = tmp_path / "synthetic.zip"
    with zipfile.ZipFile(archive, "w") as bundle:
        for split in ["train", "test"]:
            rows = [" ".join(map(str, [e, c] + [float(c)] * 24)) for e in [1, 2] for c in [1, 2, 3]]
            bundle.writestr(f"{split}_FD001.txt", "\n".join(rows))
        bundle.writestr("RUL_FD001.txt", labels)
    return archive


def test_bronze_idempotence_and_integrity(tmp_path):
    archive = fixture_archive(tmp_path)
    bronze = acquire(tmp_path / "bronze", archive, synthetic=True)
    assert acquire(tmp_path / "bronze", archive, synthetic=True) == bronze
    (bronze / "train_FD001.txt").write_text("corrupt")
    with pytest.raises(ValueError, match="integrity"):
        acquire(tmp_path / "bronze", archive, synthetic=True)


@pytest.mark.parametrize(
    "content", ["1 1", " ".join(["1", "1"] + ["nan"] * 24), " ".join(["1", "0"] + ["2"] * 24)]
)
def test_reject_bad_rows(tmp_path, content):
    path = tmp_path / "invalid.txt"
    path.write_text(content)
    with pytest.raises(ValueError):
        parse_measurements(path)


def test_duplicate_rejected(tmp_path):
    path = tmp_path / "duplicate.txt"
    row = " ".join(["1"] * 26)
    path.write_text(row + "\n" + row)
    with pytest.raises(ValueError, match="Duplicate"):
        parse_measurements(path)


def test_spark_labels_and_retry(tmp_path):
    from pyspark.sql import SparkSession

    spark = SparkSession.builder.master("local[2]").appName("etl-test").getOrCreate()
    try:
        bronze = acquire(tmp_path / "bronze", fixture_archive(tmp_path), synthetic=True)
        silver = transform(bronze, tmp_path / "silver", spark)
        assert transform(bronze, tmp_path / "silver", spark) == silver
        train = spark.read.parquet(str(silver / "train" / "labels"))
        assert [r.rul for r in train.filter("engine_id = 1").orderBy("cycle").collect()] == [
            2,
            1,
            0,
        ]
        test = spark.read.parquet(str(silver / "test" / "labels"))
        assert [r.rul for r in test.filter("engine_id = 1").orderBy("cycle").collect()] == [7, 6, 5]
        assert "rul" not in spark.read.parquet(str(silver / "test" / "measurements")).columns
    finally:
        spark.stop()


def test_failed_transform_does_not_publish(tmp_path):
    from pyspark.sql import SparkSession

    spark = SparkSession.builder.master("local[2]").appName("failure-test").getOrCreate()
    try:
        archive = fixture_archive(tmp_path, labels="-1\n8\n")
        bronze = acquire(tmp_path / "bronze", archive, synthetic=True)
        with pytest.raises(ValueError, match="RUL"):
            transform(bronze, tmp_path / "silver", spark)
        assert not list((tmp_path / "silver").rglob("_SUCCESS.json"))
        assert not list((tmp_path / "silver").rglob(".staging-*"))
    finally:
        spark.stop()
