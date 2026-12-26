#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
set -a
source .env
set +a
command="${1:?Supply a dbt command}"
shift
exec .venv-dbt/bin/dbt "$command" "$@" --project-dir dbt --profiles-dir dbt
