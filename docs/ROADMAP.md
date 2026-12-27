# Roadmap

- [x] M1: repository foundation, configuration, logging, local service definitions, tests and documentation.
- [x] M1 runtime gate: Docker builds, healthy services, restart persistence and optional Airflow validation on a Docker-equipped host.
- [x] M2: FD001 Bronze acquisition, PySpark Silver ETL, PostgreSQL loading, Airflow orchestration and EDA; verified on official NASA simulation data.
- [x] M3: dimensional dbt Gold warehouse, 49 data tests, documentation/lineage and full Airflow ETL → dbt build → docs verified.
- [x] M4: causal features, engine-level validation, baseline/Linear Regression/Random Forest/XGBoost comparison, MLflow, persisted inference, PostgreSQL outputs and Airflow verified. Optional LSTM deferred.
- [x] M5: read-only FastAPI monitoring application and eight-view React dashboard; API/frontend tests, production build and browser navigation verified. Deployment hardening remains.
- [ ] M6: React dashboards and Power BI analytics using real pipeline outputs.
- [ ] M7: Airflow end-to-end automation, integration CI and operational checks.
- [ ] M8: French academic report, reproducibility audit and final demonstration.

Advance only after documenting validation evidence and remaining gates in PROGRESS.md. No model performance results exist yet.
