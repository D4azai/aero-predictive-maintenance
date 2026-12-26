"""Pure causal features; callers provide one dataset/split at a time."""

import numpy as np
import pandas as pd

SENSORS = [f"sensor_{i:02d}" for i in range(1, 22)]
RAW = ["cycle", "setting_1", "setting_2", "setting_3", *SENSORS]


def build_features(frame: pd.DataFrame) -> pd.DataFrame:
    required = ["engine_id", *RAW]
    if not set(required).issubset(frame.columns):
        raise ValueError("Missing measurement columns")
    if frame.duplicated(["engine_id", "cycle"]).any():
        raise ValueError("Duplicate engine/cycle")
    data = frame[required].sort_values(["engine_id", "cycle"]).copy()
    if not np.isfinite(data.to_numpy()).all():
        raise ValueError("Nonfinite input")
    if (data[["engine_id", "cycle"]] <= 0).any().any():
        raise ValueError("Identifiers and cycles must be positive")
    if (data[["engine_id", "cycle"]] % 1 != 0).any().any():
        raise ValueError("Identifiers and cycles must be integral")
    for _, history in data.groupby("engine_id"):
        if history.cycle.tolist() != list(range(1, len(history) + 1)):
            raise ValueError("Inference requires complete contiguous history from cycle one")
    grouped = data.groupby("engine_id", sort=False)
    parts = [data[RAW]]
    for window in (5, 15):
        for stat in ("mean", "std"):
            rolled = grouped[SENSORS].transform(
                lambda s, w=window, method=stat: getattr(s.rolling(w, min_periods=1), method)()
            )
            parts.append(rolled.add_suffix(f"_{stat}_{window}"))
    for lag in (1, 5):
        parts.append(grouped[SENSORS].shift(lag).add_suffix(f"_lag_{lag}"))
    parts.append(((data[SENSORS] - grouped[SENSORS].shift(5)) / 5).add_suffix("_trend_5"))
    return pd.concat(parts, axis=1).reindex(frame.index)
