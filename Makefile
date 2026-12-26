PYTHON ?= python3
COMPOSE ?= docker compose
VENV = .venv/bin
.PHONY: setup up down test lint format status
setup:
	$(PYTHON) -m venv .venv
	$(VENV)/python -m pip install -e '.[dev]'
up:
	$(COMPOSE) up -d --build --wait
down:
	$(COMPOSE) --profile airflow down
test:
	$(VENV)/python -m pytest --ignore=tests/test_ml.py
lint:
	$(VENV)/ruff check .
	$(VENV)/ruff format --check .
format:
	$(VENV)/ruff check --fix .
	$(VENV)/ruff format .
status:
	$(COMPOSE) --profile airflow ps

.PHONY: setup-etl etl
setup-etl:
	$(VENV)/python -m pip install -e '.[dev,etl]'
etl:
	$(VENV)/aero-etl

.PHONY: setup-dbt warehouse warehouse-docs
setup-dbt:
	$(PYTHON) -m venv .venv-dbt
	.venv-dbt/bin/pip install -r config/requirements-dbt.txt
warehouse:
	./scripts/dbt.sh build
warehouse-docs:
	./scripts/dbt.sh docs generate

.PHONY: setup-ml test-ml
setup-ml:
	$(PYTHON) -m venv .venv-ml
	.venv-ml/bin/pip install -r config/requirements-ml.txt -e .
test-ml:
	.venv-ml/bin/pytest -q tests/test_ml.py
