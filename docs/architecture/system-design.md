# System design

## Scope and boundaries

Milestone 1 creates the foundation; Milestone 2 implements FD001 acquisition, Spark Silver transformation, PostgreSQL loading, Airflow orchestration and EDA. Models and user interfaces remain out of scope. Local disk plus PostgreSQL avoids an unnecessary distributed cluster on a student laptop.

```mermaid
flowchart TB
    Host[Developer host] --> PG[PostgreSQL 16 warehouse]
    Host --> MF[MLflow tracking server]
    MF --> MV[(Persistent SQLite metadata and artifacts)]
    AF[Optional Airflow standalone] --> AM[(Separate PostgreSQL metadata)]
    AF --> DAG[Read-only DAG mount]
```

Bronze stores original archives/files and ingestion manifests without mutation. Silver will contain typed, validated Parquet records. Gold will expose analytical tables, causal features, maintenance KPIs and versioned predictions in PostgreSQL. PySpark handles file processing; dbt owns SQL transformations, documentation and warehouse tests. Future Airflow DAGs orchestrate these reusable modules rather than duplicate business logic.

Keys will include dataset subset, split, engine ID and cycle: engine IDs alone are not globally unique. Reject malformed schemas, duplicate keys, nonpositive cycles and nonfinite sensor values. Quarantine failures explicitly. Hash-based manifests and transactional warehouse upserts will support retries without duplication.

Split training engines before feature fitting. Fit scalers and feature selection on training engines only. Rolling features must use current/past cycles. Official test endpoints and RUL labels remain held out. Record dataset hash, split seed, code revision and parameters with each future experiment. Do not compute training labels using a truncated test engine's last observed cycle.

## Compatibility decisions

Python 3.11 is the baseline; 3.12 is included in CI. Pydantic Settings 2.8.1 supplies typed environment and dotenv parsing; pytest 8.3.5 and Ruff 0.11.2 are fixed direct development dependencies. Setuptools 75.8.0 supplies src-layout editable packaging. These are explicit baseline pins, not claims of latest versions; transitive dependencies are not yet locked.

PostgreSQL 16.8 is pinned to a major/patch image. MLflow 2.22.0 runs in an independent Python 3.11 image with SQLite metadata and proxied artifacts on one persistent volume, sufficient for single-developer tracking. This keeps MLflow dependency resolution separate from the application. Airflow 2.10.5 uses its official Python 3.11 image and separate PostgreSQL storage; standalone is development-only. Image base tags are mutable; digest pinning and dependency security review are required before deployment.

PySpark (with a compatible Java runtime), dbt Core/postgres adapter, Pandas, NumPy, scikit-learn, XGBoost and FastAPI will receive independently resolved dependency groups when implemented. React, TypeScript, Tailwind and ECharts will use a frontend lockfile. Power BI remains a separate consumer. Avoid installing the entire future stack before it can be integration-tested.

## Operations

Services bind to loopback. Credentials come from ignored .env files. Volumes persist across container recreation. Back up warehouse SQL and MLflow volume together with source/data manifests before upgrades. No production auth, TLS, automated backups or secrets manager is supplied. Configure logging explicitly; it emits JSON timestamp, level, logger and message. Callers must keep secrets out of messages. Configuration creates no directories or network connections on import.

Docker runtime verification was completed using Colima on macOS. PostgreSQL/MLflow health, restart persistence and artifact operations passed. The Airflow DAG ran successfully against official FD001 data. See PROGRESS.md for exact evidence.

## Milestone 2 implementation

ETL extras pin PySpark 3.5.5, psycopg 3.2.6, Pandas 2.2.3, PyArrow 19.0.1 and Matplotlib 3.10.1. Java 17 is selected from Spark's documented supported runtimes: https://spark.apache.org/docs/3.5.5/. Airflow continues to use its vendor Python environment; ETL dependencies live in `/opt/etl-venv` to avoid provider/version conflicts. The single retryable DAG task executes acquisition, validation, transformation and transactional loading; later milestones can split orchestration into independently observable stages.

FD001 is parsed strictly before Spark conversion. This bounds scope to the small source files; the Python parsing stage is not a distributed ingestion implementation. Spark computes labels and diagnostics and writes typed Parquet. A content-addressed archive plus transform version identifies each output. Feature measurements and retrospective labels remain separate. Invalid data fails without publishing Silver, while completed runs verify Parquet checksums before reuse. PostgreSQL transactions preserve prior data if a replacement fails.

Runtime verification exposed an MLflow 2.22.0 incompatibility with SQLAlchemy 2.1.10 (removed `FallbackAsyncAdaptedQueuePool` import). The MLflow image now explicitly installs SQLAlchemy 2.0.39; server health and artifact operations were verified with this pin. `config/requirements-dev-macos-py311.lock.txt` captures the resolved local environment, including transitive versions; it is a macOS arm64 snapshot, not a portable hashed lock.

## Milestone 4 training boundary

The ML pipeline uses a separate Python 3.11 environment with pinned sklearn/XGBoost/NumPy dependencies. Pandas builds per-engine causal features; sklearn pipelines fit imputation, variance selection and scaling only on fitting engines. A separate manually triggered Airflow DAG performs the frozen experiment, actual inference publication and dbt mart refresh. No model training is automatically coupled to ingestion. Official test outputs are evaluation predictions, not certified maintenance advice. Model artifact checksums and persisted completion reports support replay without retraining; use new output/version directories for deliberate protocol changes. Source snapshots and environment metadata are attached to MLflow runs. Native XGBoost results differed across macOS and Linux; the selected Random Forest's metrics matched. See the experiment report for exact values and limits.
