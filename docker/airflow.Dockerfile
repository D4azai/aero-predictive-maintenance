FROM apache/airflow:2.10.5-python3.11
USER root
RUN apt-get update && apt-get install -y --no-install-recommends openjdk-17-jre-headless && rm -rf /var/lib/apt/lists/*
COPY pyproject.toml /opt/aero-project/pyproject.toml
COPY src /opt/aero-project/src
RUN python -m venv /opt/etl-venv && /opt/etl-venv/bin/pip install '/opt/aero-project[etl]'
RUN mkdir -p /opt/aero-data && chown airflow:0 /opt/aero-data
COPY config/requirements-dbt.txt /opt/requirements-dbt.txt
RUN python -m venv /opt/dbt-venv && /opt/dbt-venv/bin/pip install -r /opt/requirements-dbt.txt
COPY dbt /opt/aero-dbt
COPY config/requirements-ml.txt /opt/requirements-ml.txt
RUN python -m venv /opt/ml-venv && /opt/ml-venv/bin/pip install -r /opt/requirements-ml.txt && /opt/ml-venv/bin/pip install --no-deps /opt/aero-project
USER airflow
