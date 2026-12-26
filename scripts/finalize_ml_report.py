"""Publish measured experiment summaries and provenance; does not train or tune models."""

import json
from importlib.metadata import distributions
from pathlib import Path
from urllib.parse import quote

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import mlflow
import pandas as pd
from dotenv import dotenv_values

from aero_maintenance.ingestion.acquire import sha256
from aero_maintenance.models.train import candidates, publish


def main() -> None:
    output = Path("data/gold/ml/fd001-v1")
    result = json.loads((output / "results.json").read_text())
    result["model_sha256"] = sha256(output / "model.joblib")
    (output / "results.json").write_text(json.dumps(result, indent=2))
    provenance = {
        "source_sha256": {str(p): sha256(p) for p in Path("src").rglob("*.py")},
        "packages": {d.metadata["Name"]: d.version for d in distributions()},
    }
    (output / "execution_provenance.json").write_text(json.dumps(provenance, indent=2))
    mlflow.set_tracking_uri("http://127.0.0.1:5000")
    client = mlflow.MlflowClient()
    experiment = client.get_experiment_by_name("aero-fd001-rul")
    for run in client.search_runs([experiment.experiment_id]):
        name = run.data.tags.get("mlflow.runName")
        if name in candidates():
            with mlflow.start_run(run_id=run.info.run_id):
                mlflow.log_params(
                    {
                        f"model_{k}": str(v)
                        for k, v in candidates()[name].named_steps["model"].get_params().items()
                    }
                )
                mlflow.log_artifact(str(output / "execution_provenance.json"))
    figures = Path("docs/experiments/figures")
    figures.mkdir(parents=True, exist_ok=True)
    for ext in ["png", "pdf"]:
        (figures / f"fd001_results.{ext}").write_bytes((output / f"results.{ext}").read_bytes())
    importance = pd.read_csv(output / "validation_permutation_importance.csv", index_col=0).iloc[
        :, 0
    ]
    fig, ax = plt.subplots(figsize=(8, 5), constrained_layout=True)
    importance.head(15).sort_values().plot.barh(ax=ax)
    ax.set(
        xlabel="Increase in validation RMSE after permutation (cycles)",
        title="Validation permutation importance: selected model",
    )
    for ext in ["png", "pdf"]:
        fig.savefig(figures / f"fd001_importance.{ext}", dpi=300)
    plt.close(fig)
    errors = pd.read_csv(output / "test_errors.csv")
    lines = [
        "# FD001 measured results",
        "",
        "Uncapped RUL; 20 validation endpoints and 100 official test endpoints. "
        "Model selection used validation only. No test-driven retuning was performed.",
        "",
        "| Model | Validation MAE | RMSE | R² | NASA sum |",
        "|---|---:|---:|---:|---:|",
    ]
    for name, metrics in result["validation"].items():
        lines.append(
            f"| {name} | {metrics['mae']:.3f} | {metrics['rmse']:.3f} | "
            f"{metrics['r2']:.3f} | {metrics['nasa_score']:.3f} |"
        )
    lines += [
        "",
        f"Selected model: **{result['best_model']}**.",
        "",
        "## Final official test evaluation",
        "",
    ]
    for key, value in result["official_test"].items():
        lines.append(f"- {key}: {value:.6f}")
    lines += [
        "",
        f"Overestimation fraction: {(errors.error > 0).mean():.1%}.",
        f"Median absolute error: {errors.error.abs().median():.3f} cycles.",
        f"95th percentile absolute error: {errors.error.abs().quantile(0.95):.3f} cycles.",
        f"Selected nonconstant development features: {result['selected_features']}.",
        f"MLflow final run: `{result['final_mlflow_run_id']}`.",
        f"Dataset version: `{result['dataset_key']}`.",
        "",
        "The single 20-engine validation split does not establish statistical superiority "
        "or state-of-the-art performance. Test errors are descriptive and were not used "
        "to change the selected model. LSTM was not run.",
        "",
        "![Comparison and test errors](figures/fd001_results.png)",
        "",
        "![Permutation importance](figures/fd001_importance.png)",
    ]
    Path("docs/experiments/fd001-results.md").write_text("\n".join(lines) + "\n")
    with mlflow.start_run(run_id=result["final_mlflow_run_id"]):
        mlflow.log_artifacts(str(output))
        mlflow.log_artifacts(str(figures), artifact_path="publication_figures")
    env = dotenv_values(".env")
    password = quote(env["POSTGRES_PASSWORD"], safe="")
    dsn = f"postgresql://{env['POSTGRES_USER']}:{password}@127.0.0.1:5432/{env['POSTGRES_DB']}"
    publish(output, dsn)
    publish(output, dsn)
    print("Measured report, provenance, figures and idempotent prediction publication completed")


if __name__ == "__main__":
    main()
