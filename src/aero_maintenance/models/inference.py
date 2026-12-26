"""Inference from trusted local model artifacts and complete causal engine histories."""

from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from aero_maintenance.features.causal import build_features


def predict_history(model_path: Path, measurements: pd.DataFrame) -> pd.DataFrame:
    # Only load artifacts produced by this project; joblib is not an untrusted interchange format.
    bundle = joblib.load(model_path)
    features = build_features(measurements)
    prediction = np.maximum(bundle["pipeline"].predict(features), 0)
    result = measurements[["engine_id", "cycle"]].copy()
    result["predicted_rul"] = prediction
    return result
