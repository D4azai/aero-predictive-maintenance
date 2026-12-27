# Project progress

## Milestones 1 and 2 — implemented and verified

Author: Aymane CHELLAK. Foundation validation: 2026-12-25; ML validation: 2026-12-26. Later milestone results are recorded below.

### Milestone 1 infrastructure

The repository foundation, src package, configuration, JSON logging, documentation, Make targets and CI are implemented. Existing user work was preserved. Java 17, Docker CLI, Compose and Colima were installed for verification; Colima uses two CPUs and 4 GiB RAM.

PostgreSQL, MLflow, Airflow and its isolated metadata PostgreSQL all reached healthy status. PostgreSQL records and MLflow experiment/run/artifact persisted across service restart. MLflow initially failed with SQLAlchemy 2.1.10; pinning SQLAlchemy 2.0.39 fixed the incompatible import. Compose profile validation passes. Services remain available locally; `make COMPOSE=docker-compose down` stops them without deleting volumes.

### Milestone 2 implementation

- Official FD001 acquisition through the Zenodo URL referenced by NASA ProgPy. The legacy NASA portal returned HTTP 403; no unofficial dataset substitution was used.
- Content-addressed Bronze archive, extracted FD001 files/readme and timestamped SHA-256 provenance manifest.
- Strict 26-column schema mapping, integer identifiers/cycles, finite numeric validation, duplicate/gap rejection and descriptive anomaly diagnostics.
- PySpark typed measurement Parquet and separate retrospective labels. Training RUL uses maximum training cycle minus current cycle. Test RUL adds official endpoint offsets. Labels are excluded from measurement inputs.
- Silver checksum manifests, atomic staging publication and reuse of completed outputs.
- Transactional PostgreSQL COPY loading with versioned keys, advisory lock, idempotent replacement and rollback.
- Airflow DAG, data dictionary, EDA notebook and synthetic-fixture tests. Fixtures are clearly labeled and isolated from NASA data.

Archive SHA-256: `74bef434a34db25c7bf72e668ea4cd52afe5f2cf8e44367c55a82bfd91a5a34f`.

| Verified output | Train | Test |
|---|---:|---:|
| Engines | 100 | 100 |
| Measurement rows | 20,631 | 13,096 |
| Label rows | 20,631 | 13,096 |
| Missing/nonfinite values | 0 | 0 |
| Duplicate engine/cycle keys | 0 | 0 |
| Invalid cycles/gaps | 0 | 0 |

### Executed validation

- Full pytest: **11 passed in 31.23 seconds**. Includes Spark label arithmetic, Bronze integrity/idempotence, invalid input rejection, Silver retry and failed-stage cleanup.
- `scripts/verify_etl.py`: real FD001 Parquet checks, all engine endpoint labels, repeated PostgreSQL loads and injected-failure rollback passed. A self-join ambiguity in the verification script was corrected before the successful run.
- `aero-etl --archive /tmp/aero-CMAPSSData.zip`: passed and reused existing output.
- `scripts/verify_services.py`: database and MLflow artifact checks passed before and after restart.
- Airflow import errors: empty list. Scheduler run `milestone2-verification` succeeded, 17:19:27–17:19:56 UTC, including network acquisition and warehouse loading.
- EDA notebook executed through the IDE; lifetime histogram, sensor trajectories and correlation heatmap rendered and were inspected. Only training data drives EDA.
- Ruff lint and format checks passed (18 Python files); pip dependency consistency and git whitespace checks passed.

### Practical limitations

FD001 validation currently reads text on the Python driver before Spark transformation; this is suitable for FD001 but not yet distributed ingestion for large collections. Spark emitted nonfatal task-size and native-Hadoop-library warnings locally. Anomaly analysis reports constant columns/ranges without invented physical thresholds or destructive filtering. FD002–FD004 and production deployment remain unverified. CI is configured but has not been executed remotely. Python 3.12 is not locally tested. The environment snapshot is macOS/Python 3.11-specific; container base images are not digest-locked. Airflow standalone is development-only. Local credentials and all datasets remain ignored; no commit or push was made.

Historical Milestone 2 completion; subsequent warehouse and ML milestones are documented below.

Final orchestration check: Airflow and metadata PostgreSQL restarted successfully; the original DAG run remained recorded. Second scheduler run `milestone2-idempotence` succeeded at 17:21:08 UTC (about 17 seconds). Warehouse counts remained exactly 20,631 train and 13,096 test rows after this rerun. Both Milestone 1 runtime gates and Milestone 2 acceptance checks are closed.

## Milestone 3 — implemented and verified

Implemented dbt Core 1.9.8/dbt-postgres 1.9.1 in an isolated virtual environment. PostgreSQL Gold now has dataset/engine/sensor dimensions, cycle/sensor facts, separately stored ground-truth RUL and typed empty prediction/alert contracts. Composite identifiers include immutable dataset version, split and engine number. PostgreSQL primary keys are enforced; dbt tests enforce logical relationships. Health indicators are causal descriptive sensor changes; retrospective RUL bands are explicitly separated; operational prediction-based priority remains empty.

Local validation: `dbt build` passed **66/66 nodes**, including **49 data tests**, with no warnings/errors. `dbt docs generate` produced catalog/manifest/index artifacts. Warehouse counts: 1 dataset version, 200 engines, 21 sensors, 33,727 cycles, 708,267 readings, zero predictions and zero alerts. Incremental rerun preserved counts. Initial incremental anti-join exhausted PostgreSQL shared memory; replacing it with a distinct dataset-version comparison fixed it. Python suite: **11 passed in 18.70 seconds**.

Airflow adds sequential dbt build and docs tasks after Silver loading, using a separate `/opt/dbt-venv`. Image build and scheduler verification completed successfully. No ML models were trained.


### Final Milestone 3 verification — confirmed 2026-12-26

Airflow run `milestone3-verification` completed all tasks successfully on 2026-12-25: ETL (17:31:16–17:31:33 UTC), dbt build (17:31:33–17:31:41), and dbt docs (17:31:41–17:31:44). After restarting Colima and services on December 26, task history, 708,267 warehouse sensor facts, and persisted dbt catalog/manifest remained intact. Local artifact verification confirms label-free ancestry for health and measurement marts. Ruff lint/format and whitespace checks passed. Generated documentation is available in `dbt/target` locally and `/opt/aero-data/dbt-target` inside Airflow.

Limitations: referential integrity is checked by dbt tests rather than physical foreign keys; primary keys are physically enforced. Incremental loads assume immutable dataset versions. Prediction and alert tables intentionally remain empty contracts. KPI thresholds are illustrative, not certified maintenance policy. Remote GitHub Actions execution remains unverified. No model training or prediction fabrication occurred.

Milestone 3 is complete. The subsequent engine-grouped ML implementation is documented below.


## Milestone 4 — implemented and verified

Implemented training-only sensor statistics/correlations, causal rolling means/std, lags, trends, variance feature selection, median imputation and scaling. Seed-42 GroupShuffleSplit reserves 20 engines; deterministic truncated endpoints support validation. No cycles from one engine cross the fitting/validation boundary. Official test labels are used only after model selection and full-training refit.

Measured validation endpoint RMSE: mean baseline 61.118651, Linear Regression 30.234853, Random Forest 20.959852, XGBoost 21.986254 cycles. Random Forest selected solely by validation RMSE. Final official test: MAE 19.269065, RMSE 27.152618, R² 0.573063, NASA sum 58073.990116 (100 engines). No test-driven tuning occurred. LSTM remains optional and was not run.

MLflow contains four candidate runs and a final model run (`ad6ba4f9b6294822876d21852348f403`), with metrics, parameters, model artifact, protocol, source/environment provenance and error/importance artifacts. Model and data outputs remain ignored. Measured report and 300-DPI PNG/vector PDF figures are under docs/experiments. Five ML tests passed, with dependency deprecation warnings. Prediction publication was run twice and preserved 100 rows in both ml.predictions and gold.fact_predictions. Alerts remain empty. dbt passed 69 nodes including hook and 51 tests; docs regenerated.

Remaining gate: execute the separate Airflow training DAG in its isolated ML environment. No API/frontend milestone started.

### Milestone 4 validation update

The complete existing suite passed (11 tests, 16.68 seconds), and the isolated ML suite passed (5 tests). Saved-model inference reproduced all 100 published endpoint predictions. A container-only packaging omission (`python-dotenv`, brought in by pydantic-settings) was diagnosed before training began and corrected in requirements. Airflow retried successfully into model fitting; its unchanged-protocol replay and final image rebuild are still running. The official test set is not used for new model selection during this replay.

Airflow run `milestone4-verification` succeeded after correcting the missing runtime dependency: training/evaluation/publication completed 21:09:10–21:11:16 UTC on 2026-12-26; dbt refresh completed 21:11:26. The unchanged-protocol Linux replay selected Random Forest and reproduced final test metrics to floating-point precision. XGBoost validation RMSE differed (25.467705 Linux versus 21.986254 macOS); both measured results are preserved and no cross-platform bitwise reproducibility is claimed. The cause has not been isolated. No parameters were changed after final test inspection. Final image rebuild is pending so the dependency correction persists beyond the running container.


### Final Milestone 4 acceptance

The corrected image was rebuilt and deployed; its isolated ML environment passes pip dependency checks. Airflow run `milestone4-persistence` reused the checksum-verified persisted model and republished successfully in about 3.4 seconds, then refreshed dbt marts. Warehouse counts remained 100 predictions/100 unique keys with zero fabricated alerts. Final checks: 11 ETL/foundation tests plus 5 ML tests passed; Ruff lint/format and git whitespace checks passed; dbt build passed 69 nodes including 51 data tests and its initialization hook. Local and Airflow experiment results, source/environment metadata and model artifacts are tracked in MLflow. The exact figures and limitations are documented in docs/experiments/fd001-results.md.

LSTM remains explicitly deferred as optional. One validation split, high asymmetric test penalty and native XGBoost variation are limitations, not hidden successes. No API/frontend work or further test-driven tuning was performed. Next milestone is FastAPI inference and model-serving contracts.

## Milestone 5 — application implementation

Added a read-only FastAPI application with engine listing/details, sensor history, predictions, fleet counts, alerts, persisted model performance, ingestion provenance, health and OpenAPI endpoints. PostgreSQL queries use bound parameters and read-only transactions. Added React/TypeScript/Tailwind/ECharts views for all eight requested pages, responsive sidebar, loading/error/empty states and a Three.js orbitable turbofan illustration. Historical simulation status and research-only limitations are visible throughout.

Validation: four API tests passed, two frontend route tests passed, TypeScript and Vite production build passed. Live API returned 200 engines, 33,727 cycles, 708,267 readings and 100 predictions. Warehouse-unavailable error state was observed in the browser before restarting PostgreSQL. Browser navigation verification is recorded below. Build reports a large bundled JavaScript payload (~1.73 MB before compression); lazy loading and deeper frontend interaction tests remain improvements. Pipeline monitoring is a persisted provenance view, not live Airflow monitoring. No authentication/production deployment is included.

Browser verification completed: all eight routes rendered their expected headings with no application error states; sensor chart and Three.js canvases rendered; Maintenance Center correctly showed an empty state. A stale-response transition crash was found and fixed before rerunning navigation. API returned actual warehouse counts. Four API tests and two frontend tests passed; production build passed. The initial favicon 404 was addressed with an inline empty icon. This is a local application baseline: advanced filtering/pagination, calibrated digital-twin physics, live scheduler integration, authentication and larger UI test coverage remain outside this implementation.
