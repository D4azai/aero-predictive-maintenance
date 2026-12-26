# Dimensional warehouse

PostgreSQL `silver` is the ETL-owned source; dbt owns `gold`. Staging views standardize names, intermediate views unpivot sensors and calculate causal descriptive indicators, and marts expose the dimensional warehouse. dbt Core 1.9.8 and dbt-postgres 1.9.1 run in an isolated environment, independently of Spark and Airflow. This is a fixed compatible baseline, not a claim of latest versions.

## Grain and keys

| Relation | One row represents | Primary key | Relationships |
|---|---|---|---|
| dim_dataset | An immutable archive/transform version and origin | dataset_key (Silver run_id) | Parent of engines/cycles |
| dim_engine | Engine within dataset version and train/test split | engine_key = dataset_key:split:engine_id | dataset_key → dim_dataset |
| dim_sensor | One of 21 source sensor positions | sensor_id (1–21) | Parent of measurements |
| fact_engine_cycles | One engine at one observed cycle | cycle_key = engine_key:cycle | engine_key → dim_engine; dataset_key → dim_dataset |
| fact_sensor_measurements | One sensor reading at one engine cycle | measurement_key = cycle_key:sensor_id | cycle_key → fact_engine_cycles; sensor_id → dim_sensor; engine_key → dim_engine |
| fact_rul_ground_truth | Retrospective RUL label at one cycle | cycle_key | cycle_key → fact_engine_cycles |
| fact_predictions | Future model-version prediction event at a cycle | prediction_key (producer-defined event ID) | cycle_key → fact_engine_cycles |
| fact_maintenance_alerts | Future rule-version alert event for a prediction | alert_key (producer-defined event ID) | prediction_key → fact_predictions; cycle_key → fact_engine_cycles |

All fact and dimension primary keys are enforced by PostgreSQL. Relationships are enforced as dbt referential-integrity tests, rather than physical foreign keys that would prevent dbt's transactional table replacement. Grain uniqueness and non-null keys are tested. Dataset version identity prevents accidental aggregation across revised inputs; consumers must select one intended version. Training and test engine 1 are different entities. Delimiters are safe for the controlled run-ID format produced by this project.

Sensor units and physical names are not invented: the catalog preserves sensor positions and marks units unspecified. Settings and measurements retain source units. Ground-truth labels are never included in cycle or sensor facts or causal health views.

## KPI semantics

- `mart_engine_health`: one engine cycle; sensor 2 change from that engine's first reading, trailing ten-observation average and single-cycle change. These are descriptive degradation indicators, not a calibrated health percentage or failure diagnosis. All windows end at the current cycle.
- `mart_rul_retrospective`: one engine cycle; ground-truth RUL and explicitly retrospective 30/60-cycle bands. For academic evaluation and historical analysis only, never inference features or operational alerts.
- `mart_maintenance_priority`: one prediction event; illustrative high/medium/low priority at predicted RUL ≤30/≤60/>60. Empty until genuine predictions exist; thresholds are not approved maintenance policy.
- Prediction and alert fact tables are deliberately empty, typed contracts. The no-fabrication test enforces this milestone's boundary. A later model milestone must replace their producers and retire that test deliberately. Never insert predictions directly into these dbt-owned placeholder tables; builds replace them.

## Incremental and recovery policy

Only the long sensor fact is incremental (708,267 rows for FD001). Its filter selects unseen immutable dataset versions, and a unique measurement key/primary key prevents duplicate rows. Other small marts rebuild transactionally. Same-version source corrections violate the immutable contract: create a new transform version, or run `dbt build --full-refresh` after an explicitly authorized repair. Source/target reconciliation detects missing or stale counts. Concurrent dbt builds are unsupported; the Airflow DAG has max_active_runs=1. Do not manually run dbt against the same schema during a DAG build.

A failed model transaction rolls back; subsequent `dbt build` is safe. Tests can fail after a model commits: consumers should treat successful `dbt build` as the publication gate, not the mere existence of a relation. Warehouse-wide atomic swapping is out of scope for this laptop development deployment.

## Execution and lineage

Run `make setup-dbt`, `make warehouse`, then `make warehouse-docs`. The wrapper loads local .env credentials. `./scripts/dbt.sh build --full-refresh` reconstructs incremental data. `./scripts/dbt.sh docs serve --port 8081` serves generated docs; artifacts are under dbt/target and ignored by Git. Documentation exposes data lineage through source()/ref() dependencies.

Airflow order: acquisition/Spark/Silver load → dbt build (seeds, models, tests) → dbt docs generate. dbt executes in `/opt/dbt-venv`; project files live at `/opt/aero-dbt`; logs/catalog/manifest are persisted under `/opt/aero-data/dbt-*`. Credentials are environment variables and never embedded in profiles.

```mermaid
flowchart LR
    Silver[Silver runs/measurements/labels] --> Staging[dbt staging views]
    Staging --> Intermediate[Unpivot and causal windows]
    Staging --> Dimensions[Dataset / engine / sensor dimensions]
    Intermediate --> Facts[Cycle and sensor facts]
    Staging --> Labels[Separate ground-truth fact]
    Facts --> Health[Causal descriptive health]
    Labels --> RUL[Retrospective RUL analysis]
    Predictions[Empty prediction contract] --> Priority[Empty priority mart]
    Predictions --> Alerts[Empty alert contract]
```

## Verified FD001 result

One dataset version produces 200 split-qualified engines, 21 sensor definitions, 33,727 cycle facts and 708,267 sensor facts. Predictions and alerts contain zero rows. The successful incremental build executed 66 nodes including 49 tests; generated artifact validation also confirms label-free ancestry for inference-facing measurements and health. All counts describe NASA simulation data, not operational aircraft observations.


## Milestone 4 prediction producer

The former empty prediction contract is now populated from `ml.predictions`, owned by the trained-model publisher. Each event includes its model version and producing MLflow run ID. dbt bootstraps an empty source table for fresh installations and validates source/Gold parity. The first measured run produced 100 official test endpoint predictions. Alerts remain empty pending an approved policy. Earlier empty-table statements above describe the Milestone 3 state.
