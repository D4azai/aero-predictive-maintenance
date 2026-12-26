"""Uncapped RUL metrics; late predictions receive the larger NASA penalty."""

import numpy as np
from sklearn.metrics import mean_absolute_error, r2_score, root_mean_squared_error


def evaluate(actual, predicted) -> dict[str, float]:
    error = np.asarray(predicted) - np.asarray(actual)
    if not np.isfinite(error).all():
        raise ValueError("Nonfinite prediction error")
    penalty = np.expm1(np.where(error < 0, -error / 13.0, error / 10.0))
    return {
        "mae": float(mean_absolute_error(actual, predicted)),
        "rmse": float(root_mean_squared_error(actual, predicted)),
        "r2": float(r2_score(actual, predicted)),
        "nasa_score": float(penalty.sum()),
        "nasa_score_mean": float(penalty.mean()),
    }
