"""Manually triggered, retry-safe FD001 ETL; no model training."""

from datetime import datetime, timedelta

from airflow import DAG
from airflow.operators.bash import BashOperator

with DAG(
    "cmapss_fd001_etl",
    start_date=datetime(2026, 1, 1),
    schedule=None,
    catchup=False,
    max_active_runs=1,
    default_args={"retries": 2, "retry_delay": timedelta(minutes=2)},
    tags=["cmapss", "etl"],
) as dag:
    etl = BashOperator(
        task_id="acquire_validate_transform_load",
        bash_command="/opt/etl-venv/bin/aero-etl --data-root /opt/aero-data --load-postgres",
    )

    warehouse = BashOperator(
        task_id="dbt_build",
        bash_command="/opt/dbt-venv/bin/dbt build --project-dir /opt/aero-dbt "
        "--profiles-dir /opt/aero-dbt --target-path /opt/aero-data/dbt-target "
        "--log-path /opt/aero-data/dbt-logs",
    )
    documentation = BashOperator(
        task_id="dbt_docs",
        bash_command="/opt/dbt-venv/bin/dbt docs generate --project-dir /opt/aero-dbt "
        "--profiles-dir /opt/aero-dbt --target-path /opt/aero-data/dbt-target "
        "--log-path /opt/aero-data/dbt-logs",
    )
    etl >> warehouse >> documentation
