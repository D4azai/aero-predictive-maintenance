# Engineering conventions
Complete one milestone at a time and update PROGRESS.md and docs/ROADMAP.md.
Preserve existing user work. Never commit credentials, datasets or model binaries.
Use Python 3.11, src packaging, type hints, environment configuration and JSON logging.
Keep modules focused; no infrastructure or network side effects at import time.
Run pytest, Ruff lint and format checks; report actual results and limitations.
Use English for code/docs and French for the academic report.
NASA C-MAPSS contains simulation data: never claim real aircraft observations or fabricate results.
Bronze is immutable; record source URL, SHA-256, acquisition time and dataset subset.
Make ingestion idempotent by content hash. Partition all data by subset and split.
Split by engine before fitting transforms; use causal windows and training-only statistics.
Never tune on official test labels. Keep Airflow dependencies isolated from application packages.
No model training or full frontend in Milestone 1. Prefer small local services and explicit profiles.
