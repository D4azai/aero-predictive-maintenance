"""Verify local PostgreSQL and MLflow persistence; rerun after restarting services."""

import json
import os
import urllib.request
from pathlib import Path
from urllib.parse import quote

import psycopg
from dotenv import load_dotenv


def main() -> None:
    load_dotenv()
    dsn = (
        f"postgresql://{quote(os.environ.get('POSTGRES_USER', 'aero'), safe='')}:"
        f"{quote(os.environ['POSTGRES_PASSWORD'], safe='')}@127.0.0.1:5432/"
        f"{os.environ.get('POSTGRES_DB', 'aero')}"
    )
    state = Path("data/service-probe.json")
    with psycopg.connect(dsn) as conn:
        if not state.exists():
            conn.execute(
                "CREATE TABLE IF NOT EXISTS public.milestone_probe (id integer PRIMARY KEY)"
            )
            conn.execute("INSERT INTO public.milestone_probe VALUES (1) ON CONFLICT DO NOTHING")
        assert conn.execute("SELECT count(*) FROM public.milestone_probe").fetchone()[0] == 1

    base = "http://127.0.0.1:5000"
    assert urllib.request.urlopen(base + "/health").status == 200
    state = Path("data/service-probe.json")

    def post(path, payload):
        request = urllib.request.Request(
            base + path,
            data=json.dumps(payload).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        return json.load(urllib.request.urlopen(request))

    existing = state.exists()
    if not existing:
        experiment = post(
            "/api/2.0/mlflow/experiments/create", {"name": "milestone-1-verification"}
        )
        run = post("/api/2.0/mlflow/runs/create", {"experiment_id": experiment["experiment_id"]})
        state.write_text(json.dumps(run["run"]["info"]))
    info = json.loads(state.read_text())
    run_id = info["run_id"]
    assert json.load(urllib.request.urlopen(base + "/api/2.0/mlflow/runs/get?run_id=" + run_id))
    artifact = (
        f"/api/2.0/mlflow-artifacts/artifacts/{info['experiment_id']}/{run_id}/artifacts/probe.txt"
    )
    if existing:
        assert urllib.request.urlopen(base + artifact).read() == b"Persistence verification"
    request = urllib.request.Request(
        base + artifact, data=b"Persistence verification", method="PUT"
    )
    assert urllib.request.urlopen(request).status in (200, 201)
    assert urllib.request.urlopen(base + artifact).read() == b"Persistence verification"
    print("PostgreSQL probe, MLflow run and artifact verified")


if __name__ == "__main__":
    main()
