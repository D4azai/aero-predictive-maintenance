"""Explicitly triggered ML experiment; never retrains automatically with every ETL run."""

from datetime import datetime, timedelta

from airflow import DAG
from airflow.operators.bash import BashOperator

with DAG(
    "cmapss_fd001_training",
    start_date=datetime(2026, 1, 1),
    schedule=None,
    catchup=False,
    max_active_runs=1,
    default_args={"retries": 1, "retry_delay": timedelta(minutes=1)},
    tags=["cmapss", "ml"],
) as dag:
    train = BashOperator(
        task_id="train_evaluate_publish",
        bash_command="set -e; set -- /opt/aero-data/silver/nasa/FD001/*/_SUCCESS.json; "
        '[ "$#" -eq 1 ]; /opt/ml-venv/bin/python -m aero_maintenance.models.train '
        '--silver "$(dirname "$1")" --output /opt/aero-data/gold/ml/fd001-v1 --publish',
    )
    refresh = BashOperator(
        task_id="refresh_prediction_marts",
        bash_command="/opt/dbt-venv/bin/dbt build --project-dir /opt/aero-dbt "
        "--profiles-dir /opt/aero-dbt --target-path /opt/aero-data/dbt-target "
        "--log-path /opt/aero-data/dbt-logs",
    )
    train >> refresh
