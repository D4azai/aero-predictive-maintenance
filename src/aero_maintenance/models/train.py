"""Frozen engine-level validation protocol, model selection, final evaluation and tracking."""

import argparse
import hashlib
import json
import os
from importlib.metadata import distributions
from pathlib import Path

import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import mlflow
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import RandomForestRegressor
from sklearn.feature_selection import VarianceThreshold
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import GroupShuffleSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBRegressor

from aero_maintenance.evaluation.metrics import evaluate
from aero_maintenance.features.causal import SENSORS, build_features
from aero_maintenance.ingestion.acquire import sha256
from aero_maintenance.models.inference import predict_history

SEED = 42


def split_engines(frame):
    fit, validation = next(
        GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=SEED).split(
            frame, groups=frame.engine_id
        )
    )
    return fit, validation


def candidates():
    estimators = {
        "mean_baseline": DummyRegressor(strategy="mean"),
        "linear_regression": LinearRegression(),
        "random_forest": RandomForestRegressor(
            n_estimators=100, max_depth=12, min_samples_leaf=5, random_state=SEED, n_jobs=2
        ),
        "xgboost": XGBRegressor(
            n_estimators=250,
            max_depth=4,
            learning_rate=0.05,
            subsample=0.8,
            colsample_bytree=0.8,
            objective="reg:squarederror",
            tree_method="hist",
            random_state=SEED,
            n_jobs=2,
        ),
    }
    return {
        name: Pipeline(
            [
                ("imputer", SimpleImputer(strategy="median", keep_empty_features=True)),
                ("selection", VarianceThreshold(threshold=1e-10)),
                ("scaler", StandardScaler()),
                ("model", estimator),
            ]
        )
        for name, estimator in estimators.items()
    }


def publish(output: Path, dsn: str) -> None:
    import psycopg

    report = json.loads((output / "results.json").read_text())
    predictions = pd.read_csv(output / "test_predictions.csv")
    with psycopg.connect(dsn) as conn:
        conn.execute("CREATE SCHEMA IF NOT EXISTS ml")
        conn.execute(
            "CREATE TABLE IF NOT EXISTS ml.predictions (prediction_key text PRIMARY KEY, "
            "cycle_key text NOT NULL, model_version text NOT NULL, predicted_rul double "
            "precision NOT NULL CHECK(predicted_rul >= 0), predicted_at timestamptz "
            "NOT NULL DEFAULT now(), mlflow_run_id text NOT NULL)"
        )
        for row in predictions.itertuples():
            cycle_key = f"{report['dataset_key']}:test:{row.engine_id}:{row.cycle}"
            key = f"{report['model_version']}:{cycle_key}"
            conn.execute(
                "INSERT INTO ml.predictions (prediction_key, cycle_key, model_version, "
                "predicted_rul, mlflow_run_id) VALUES (%s,%s,%s,%s,%s) "
                "ON CONFLICT(prediction_key) DO NOTHING",
                (
                    key,
                    cycle_key,
                    report["model_version"],
                    row.predicted_rul,
                    report["final_mlflow_run_id"],
                ),
            )


def run(silver: Path, output: Path, tracking_uri: str) -> dict:
    output.mkdir(parents=True, exist_ok=True)
    manifest = json.loads((silver / "_SUCCESS.json").read_text())
    if (output / "results.json").exists():
        cached = json.loads((output / "results.json").read_text())
        if cached["dataset_key"] != manifest["run_id"]:
            raise ValueError("Output directory belongs to a different dataset version")
        if cached.get("model_sha256") != sha256(output / "model.joblib"):
            raise ValueError("Persisted model integrity check failed")
        return cached
    if manifest["provenance"]["synthetic"]:
        raise ValueError("Experimental reports require official NASA data")
    for name, digest in manifest["outputs"].items():
        if sha256(silver / name) != digest:
            raise ValueError("Silver checksum mismatch")
    train = (
        pd.read_parquet(silver / "train/measurements")
        .sort_values(["engine_id", "cycle"])
        .reset_index(drop=True)
    )
    labels = pd.read_parquet(silver / "train/labels")
    y = train[["engine_id", "cycle"]].merge(labels, validate="one_to_one")["rul"].to_numpy()
    fit_idx, val_idx = split_engines(train)
    fit_ids = sorted(train.iloc[fit_idx].engine_id.unique().tolist())
    val_ids = sorted(train.iloc[val_idx].engine_id.unique().tolist())
    assert not set(fit_ids) & set(val_ids)
    # One deterministic truncated prefix per held-out engine, with no test-set inspection.
    rng = np.random.default_rng(SEED)
    endpoints = {}
    for engine in val_ids:
        length = int(train.loc[train.engine_id == engine, "cycle"].max())
        endpoints[engine] = int(rng.integers(max(1, length // 3), max(2, length)))
    validation = train.loc[train.engine_id.isin(val_ids)].copy()
    validation = validation.loc[validation.cycle <= validation.engine_id.map(endpoints)]
    final_mask = validation.cycle == validation.engine_id.map(endpoints)
    x_fit = build_features(train.iloc[fit_idx])
    x_val = build_features(validation).loc[final_mask]
    y_val = y[validation.loc[final_mask].index]
    protocol = {
        "seed": SEED,
        "fit_engine_ids": fit_ids,
        "validation_engine_ids": val_ids,
        "validation_cutoffs": endpoints,
        "selection_metric": "validation_endpoint_rmse",
        "target": "uncapped_rul",
        "dataset_key": manifest["run_id"],
    }
    (output / "protocol.json").write_text(json.dumps(protocol, indent=2))
    train.iloc[fit_idx][SENSORS].describe().T.to_csv(output / "sensor_statistics.csv")
    train.iloc[fit_idx][SENSORS].corr().to_csv(output / "sensor_correlations.csv")
    mlflow.set_tracking_uri(tracking_uri)
    mlflow.set_experiment("aero-fd001-rul")
    source_root = Path(__file__).resolve().parents[1]
    provenance = {
        "source_sha256": {
            str(p.relative_to(source_root)): sha256(p) for p in source_root.rglob("*.py")
        },
        "packages": {d.metadata["Name"]: d.version for d in distributions()},
    }
    (output / "execution_provenance.json").write_text(json.dumps(provenance, indent=2))
    scores, fitted = {}, {}
    for name, pipeline in candidates().items():
        with mlflow.start_run(run_name=name):
            mlflow.log_params(
                {
                    "seed": SEED,
                    "fit_engines": len(fit_ids),
                    "validation_engines": len(val_ids),
                    "target": "uncapped",
                }
            )
            mlflow.log_params(
                {
                    f"model_{key}": str(value)
                    for key, value in pipeline.named_steps["model"].get_params().items()
                }
            )
            mlflow.log_dict({"pipeline": repr(pipeline)}, "pipeline.json")
            mlflow.log_artifact(str(output / "protocol.json"))
            mlflow.log_artifact(str(output / "execution_provenance.json"))
            pipeline.fit(x_fit, y[fit_idx])
            predicted = np.maximum(pipeline.predict(x_val), 0)
            scores[name] = evaluate(y_val, predicted)
            mlflow.log_metrics({f"validation_{k}": v for k, v in scores[name].items()})
            fitted[name] = pipeline
    best = min(scores, key=lambda name: (scores[name]["rmse"], name))
    selected = fitted[best]
    retained = x_fit.columns[selected.named_steps["selection"].get_support()].tolist()
    (output / "selected_features.json").write_text(json.dumps(retained, indent=2))
    importance = permutation_importance(
        selected,
        x_val,
        y_val,
        scoring="neg_root_mean_squared_error",
        n_repeats=3,
        random_state=SEED,
        n_jobs=1,
    )
    pd.Series(importance.importances_mean, index=x_fit.columns).sort_values(ascending=False).to_csv(
        output / "validation_permutation_importance.csv"
    )
    errors = validation.loc[final_mask, ["engine_id", "cycle"]].copy()
    errors["actual_rul"] = y_val
    errors["predicted_rul"] = np.maximum(selected.predict(x_val), 0)
    errors["error"] = errors.predicted_rul - errors.actual_rul
    errors.to_csv(output / "validation_errors.csv", index=False)
    # Freeze selection before loading official test measurements or labels.
    (output / "selection.json").write_text(json.dumps({"best_model": best, "validation": scores}))
    final = clone(selected).fit(build_features(train), y)
    version = hashlib.sha256(
        (json.dumps(protocol, sort_keys=True) + best + repr(final.get_params())).encode()
    ).hexdigest()[:16]
    model_path = output / "model.joblib"
    joblib.dump({"pipeline": final, "model_version": version, "feature_version": 1}, model_path)
    test = (
        pd.read_parquet(silver / "test/measurements")
        .sort_values(["engine_id", "cycle"])
        .reset_index(drop=True)
    )
    predictions = predict_history(model_path, test).groupby("engine_id", as_index=False).tail(1)
    official = pd.read_parquet(silver / "test/labels")
    evaluation = predictions.merge(official, on=["engine_id", "cycle"], validate="one_to_one")
    test_metrics = evaluate(evaluation.rul, evaluation.predicted_rul)
    predictions.to_csv(output / "test_predictions.csv", index=False)
    evaluation.assign(error=evaluation.predicted_rul - evaluation.rul).to_csv(
        output / "test_errors.csv", index=False
    )
    plt.rcParams.update({"font.size": 10, "figure.dpi": 150, "savefig.dpi": 300})
    fig, axes = plt.subplots(1, 3, figsize=(13, 4), constrained_layout=True)
    axes[0].bar(scores.keys(), [s["rmse"] for s in scores.values()])
    axes[0].tick_params(axis="x", rotation=35)
    axes[0].set(title="Held-out engines: endpoint RMSE", ylabel="Cycles")
    axes[1].scatter(evaluation.rul, evaluation.predicted_rul, s=18, alpha=0.7)
    upper = max(evaluation.rul.max(), evaluation.predicted_rul.max())
    axes[1].plot([0, upper], [0, upper], "--", color="black")
    axes[1].set(
        xlabel="Actual RUL (cycles)",
        ylabel="Predicted RUL (cycles)",
        title="Official test endpoints",
    )
    axes[2].hist(evaluation.predicted_rul - evaluation.rul, bins=20)
    axes[2].set(
        xlabel="Prediction minus actual (cycles)", ylabel="Engines", title="Official test errors"
    )
    for extension in ["png", "pdf"]:
        fig.savefig(output / f"results.{extension}")
    plt.close(fig)
    with mlflow.start_run(run_name=f"final-{best}") as active:
        mlflow.log_params(
            {
                "selected_model": best,
                "model_version": version,
                "training_engines": 100,
                "test_engines": len(evaluation),
            }
        )
        mlflow.log_metrics({f"test_{k}": v for k, v in test_metrics.items()})
        mlflow.log_artifacts(str(output))
        run_id = active.info.run_id
    report = {
        "dataset_key": manifest["run_id"],
        "model_version": version,
        "best_model": best,
        "validation": scores,
        "official_test": test_metrics,
        "final_mlflow_run_id": run_id,
        "test_engines": len(evaluation),
        "model_sha256": sha256(model_path),
        "selected_features": len(retained),
    }
    (output / "results.json").write_text(json.dumps(report, indent=2))
    mlflow.MlflowClient().log_artifact(run_id, str(output / "results.json"))
    return report


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--silver", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=Path("data/gold/ml/fd001-v1"))
    parser.add_argument("--publish", action="store_true")
    args = parser.parse_args()
    from dotenv import load_dotenv

    load_dotenv()
    report = run(
        args.silver, args.output, os.getenv("MLFLOW_TRACKING_URI", "http://127.0.0.1:5000")
    )
    if args.publish:
        publish(args.output, os.environ["AERO_DATABASE_URL"])
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
