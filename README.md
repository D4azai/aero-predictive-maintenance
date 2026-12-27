# Aero Predictive Maintenance

**Author: Aymane CHELLAK** · Final-year Data Science and Computer Science engineering project.

A reproducible platform for NASA C-MAPSS turbofan engine simulation data. The foundation, FD001 ETL, dbt warehouse and measured RUL models are implemented; API and dashboards remain planned.

Business objectives: predict Remaining Useful Life (RUL), monitor sensor degradation and engine health, identify engines approaching failure, recommend maintenance, provide interactive analytics, automate pipelines and compare ML experiments. Academic outputs are decision-support demonstrations, not certified aircraft maintenance guidance.

```mermaid
flowchart LR
    NASA[NASA C-MAPSS FD001] --> Bronze[Bronze: immutable files and provenance]
    Bronze --> Spark[PySpark validation and cleaning]
    Spark --> Silver[Silver: typed measurements]
    Silver --> DB[(PostgreSQL)]
    DB --> dbt[dbt transformations and tests]
    dbt --> Gold[Gold: features and KPIs]
    Gold --> ML[Scikit-learn / XGBoost]
    ML --> Tracking[MLflow]
    ML --> API[FastAPI]
    API --> UI[React / TypeScript / ECharts]
    Gold --> BI[Power BI]
    Airflow[Airflow orchestration] -.-> Spark
    Airflow -.-> dbt
    Airflow -.-> ML
```

This diagram describes the target architecture. PostgreSQL, MLflow, FD001 ETL and optional Airflow orchestration are implemented.

## Local installation

Prerequisites: Python 3.11 (3.12 supported by package metadata and CI), Git, Make and Docker Compose v2. From the repository root:

```sh
cp .env.example .env
# Set POSTGRES_PASSWORD to a locally generated password in .env.
make setup
make test
make lint
make up
make status
make down
```

MLflow: http://127.0.0.1:5000. PostgreSQL: localhost:5432, database/user `aero`. `make down` preserves volumes; do not use `down -v` unless intentionally deleting all stored data. Password changes in .env do not change existing PostgreSQL users in initialized volumes.

Optional Airflow: set AIRFLOW_DB_PASSWORD to a random URL-safe password, then run `docker compose --profile airflow up -d --build --wait`. Visit http://127.0.0.1:8080; standalone generates development admin credentials (inspect container logs/local standalone password file). This profile uses its own PostgreSQL metadata volume. Stop it with `make down`. Never expose these unauthenticated development services publicly.

Windows users can use WSL2 or run the equivalent commands with `.venv/Scripts/python.exe`: `python -m venv .venv`, `python -m pip install -e ".[dev]"`, `python -m pytest`, `python -m ruff check .` after activating the environment. Python settings read `.env`; paths are relative to the working directory. Run commands from the repository root.

## Repository layout

```text
.github/workflows/   CI
 airflow/dags/      Future orchestration
 backend/ frontend/ Future API and dashboard
 config/ docker/    Configuration and container build
 data/              bronze/ silver/ gold/ (ignored contents)
 dbt/               Future warehouse SQL models
 docs/              architecture/ data_dictionary/ report/ ROADMAP.md
 notebooks/ powerbi/ scripts/
 src/aero_maintenance/
   ingestion/ processing/ features/ models/ evaluation/ utils/
 tests/             Foundation smoke tests
```

See [system design](docs/architecture/system-design.md), [dataset acquisition](docs/data_dictionary/dataset-acquisition.md), [roadmap](docs/ROADMAP.md), and [validation status](PROGRESS.md). Existing `main.py` is a preserved IDE sample, not an application entry point.

## Milestone 2 ETL

Install Java 17 and `python -m pip install -e '.[dev,etl]'`. On Homebrew macOS set `JAVA_HOME=/opt/homebrew/opt/openjdk@17/libexec/openjdk.jdk/Contents/Home`. Run `aero-etl` to acquire the NASA-referenced archive, validate FD001 and publish Silver Parquet. Run again to verify idempotence. For an authorized local archive use `aero-etl --archive /path/CMAPSSData.zip`; artificial archives must also specify `--synthetic`. These are isolated under `synthetic/`.

Set `AERO_DATABASE_URL` to your local PostgreSQL connection URI (URL-encode credentials) and run `aero-etl --load-postgres`. The warehouse transaction either commits all measurements, labels and metadata or rolls back. See [FD001 contract](docs/data_dictionary/fd001.md). Open `notebooks/01_fd001_eda.ipynb` in the project environment after ETL. Only training measurements drive EDA.

The optional Airflow image contains an isolated ETL virtual environment and Java 17. Trigger `cmapss_fd001_etl` manually in Airflow; it retries the complete idempotent pipeline and stores data in the `etl-data` volume. Supply URL-safe development passwords for Compose connection URIs. No ML model is trained.

On macOS with Homebrew Colima, ensure `/opt/homebrew/bin` is on PATH, run `colima start --cpu 2 --memory 4`, and use `make COMPOSE=docker-compose up` if the Compose plugin is not registered. Export `JAVA_HOME` as above and optionally `SPARK_LOCAL_IP=127.0.0.1` before Spark tests. Runtime acceptance scripts are `python scripts/verify_services.py` (rerun after container restart) and `python scripts/verify_etl.py` (real FD001 labels, load idempotence and rollback). Both require the project virtual environment and local .env credentials.

## Milestone 3 warehouse

`make setup-dbt` installs isolated dbt Core/PostgreSQL dependencies. With PostgreSQL and Silver data available, run `make warehouse` and `make warehouse-docs`. Browse lineage with `./scripts/dbt.sh docs serve --port 8081`. See [warehouse design](docs/architecture/data-warehouse.md) for grains, primary keys, relationships, incremental processing and KPI definitions. Predictions/alerts remain empty until real model outputs exist. Ground-truth RUL is isolated from causal health indicators.

## Milestone 4: RUL models and MLflow

Run `make setup-ml` to create an isolated CPU ML environment, and `make test-ml` for leakage and inference tests. On Homebrew macOS, XGBoost requires `brew install libomp`. Start MLflow/PostgreSQL first. Train with:

```sh
.venv-ml/bin/python -m aero_maintenance.models.train \
  --silver data/silver/nasa/FD001/nasa-FD001-74bef434a34db25c7bf72e668ea4cd52afe5f2cf8e44367c55a82bfd91a5a34f-v1
```

The default output is `data/gold/ml/fd001-v1`; reruns verify and reuse a completed model. Use a new output directory for an explicitly versioned protocol change. `--publish` requires `AERO_DATABASE_URL` and upserts actual endpoint predictions into `ml.predictions`; dbt refreshes Gold. Model loading is restricted to trusted local artifacts. `predict_history` in `models/inference.py` accepts complete observed engine histories without labels. `make test` remains the ETL environment's test suite; `make test-ml` uses the separate ML dependencies.

The manually triggered Airflow DAG `cmapss_fd001_training` trains/evaluates/publishes, then rebuilds prediction marts. Run the ETL DAG first. It is deliberately separate from routine ingestion so the official test set is not repeatedly used for model selection. Model comparison, limitations and measured final results are in [the experiment protocol](docs/experiments/ml-protocol.md) and [FD001 results](docs/experiments/fd001-results.md). LSTM is deferred as an optional experiment.

## Milestone 5 application

Start PostgreSQL, then run the API and frontend in separate terminals:

```sh
python3 -m venv .venv-api
.venv-api/bin/pip install -r backend/requirements.txt
.venv-api/bin/uvicorn backend.app:app --host 127.0.0.1 --port 8000
cd frontend
npm ci
npm run dev
```

Open http://127.0.0.1:5173. API documentation: http://127.0.0.1:8000/docs. Vite proxies `/api` to FastAPI. A production reverse proxy must route `/api` to the backend and serve `frontend/dist`. Run `npm test`, `npm run build`, and `.venv-api/bin/python -m pytest backend/test_api.py` from their respective directories. Credentials come from the existing ignored `.env`.

All dashboard values come from PostgreSQL or the persisted measured model report. Pipeline monitoring displays persisted ingestion metadata rather than claiming live scheduler status. The Three.js turbofan is an interactive illustrative model, not a calibrated physical digital twin. Maintenance alerts correctly remain empty until an alert policy exists. This local read-only application has no authentication and must not be exposed publicly without deployment hardening.
