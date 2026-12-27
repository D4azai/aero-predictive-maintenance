"""Read-only historical simulation API."""

import os
from contextlib import contextmanager

import psycopg
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from psycopg.rows import dict_row

load_dotenv()
app = FastAPI(
    title="Aero Predictive Maintenance",
    version="0.5.0",
    description=(
        "Historical NASA simulation analytics. Not live telemetry or certified maintenance advice."
    ),
)
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173"], allow_methods=["GET"])


@contextmanager
def database():
    try:
        with psycopg.connect(
            host=os.getenv("POSTGRES_HOST", "127.0.0.1"),
            dbname=os.getenv("POSTGRES_DB", "aero"),
            user=os.getenv("POSTGRES_USER", "aero"),
            password=os.environ["POSTGRES_PASSWORD"],
            connect_timeout=5,
            row_factory=dict_row,
        ) as conn:
            conn.execute("SET TRANSACTION READ ONLY")
            yield conn
    except psycopg.Error as exc:
        raise HTTPException(503, "Warehouse unavailable") from exc


def query(sql, params=()):
    with database() as conn:
        return conn.execute(sql, params).fetchall()


@app.get("/api/health")
def health():
    query("select 1")
    return {"status": "ok", "mode": "historical_simulation"}


@app.get("/api/engines")
def engines():
    return query("select * from gold.dim_engine order by split, engine_id")


@app.get("/api/engines/{engine_key:path}/history")
def history(engine_key: str, sensor: int = Query(2, ge=1, le=21)):
    return query(
        "select cycle, value from gold.fact_sensor_measurements "
        "where engine_key=%s and sensor_id=%s order by cycle",
        (engine_key, sensor),
    )


@app.get("/api/engine")
def engine(key: str):
    rows = query("select * from gold.dim_engine where engine_key=%s", (key,))
    if not rows:
        raise HTTPException(404, "Engine not found")
    return rows[0]


@app.get("/api/predictions")
def predictions():
    return query(
        "select p.*, c.engine_key, c.cycle from gold.fact_predictions p "
        "join gold.fact_engine_cycles c using(cycle_key) order by predicted_rul"
    )


@app.get("/api/alerts")
def alerts():
    return query("select * from gold.fact_maintenance_alerts")


@app.get("/api/fleet")
def fleet():
    return query(
        "select (select count(*) from gold.dim_engine) as engines, "
        "(select count(*) from gold.fact_engine_cycles) as cycles, "
        "(select count(*) from gold.fact_sensor_measurements) as measurements, "
        "(select count(*) from gold.fact_predictions) as predictions"
    )[0]


@app.get("/api/pipeline")
def pipeline():
    return query("select run_id, metadata from silver.runs")


@app.get("/api/models")
def models():
    import json
    from pathlib import Path

    path = Path(os.getenv("MODEL_REPORT", "data/gold/ml/fd001-v1/results.json"))
    if not path.exists():
        raise HTTPException(404, "Measured model report unavailable")
    return json.loads(path.read_text())
