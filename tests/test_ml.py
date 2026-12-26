"""Artificial fixtures test leakage boundaries, not model performance."""

import numpy as np
import pandas as pd
import pytest

from aero_maintenance.evaluation.metrics import evaluate
from aero_maintenance.features.causal import RAW, build_features
from aero_maintenance.models.train import candidates, split_engines


def fixture():
    return pd.DataFrame(
        [
            {"engine_id": e, **{c: float(t + e) for c in RAW}, "cycle": t}
            for e in range(1, 11)
            for t in range(1, 21)
        ]
    )


def test_features_do_not_see_future_or_other_engine():
    original = fixture()
    before = build_features(original)
    changed = original.copy()
    changed.loc[(changed.engine_id == 1) & (changed.cycle > 10), "sensor_02"] = 99999
    changed.loc[changed.engine_id == 2, "sensor_02"] = -99999
    after = build_features(changed)
    idx = original.index[(original.engine_id == 1) & (original.cycle <= 10)]
    pd.testing.assert_frame_equal(before.loc[idx], after.loc[idx])
    assert pd.isna(before.loc[0, "sensor_02_lag_1"])
    assert before.loc[5, "sensor_02_trend_5"] == 1


def test_engine_split_and_training_only_preprocessing():
    data = fixture()
    a, b = split_engines(data)
    assert not set(data.iloc[a].engine_id) & set(data.iloc[b].engine_id)
    model = candidates()["linear_regression"]
    features = build_features(data.iloc[a])
    model.fit(features, np.arange(len(a)))
    means = model.named_steps["scaler"].mean_.copy()
    model.predict(build_features(data.iloc[b]) * 100)
    np.testing.assert_array_equal(means, model.named_steps["scaler"].mean_)


def test_asymmetric_score():
    assert evaluate([10, 20], [10, 20])["nasa_score"] == 0
    early = evaluate([100, 100], [90, 90])["nasa_score"]
    late = evaluate([100, 100], [110, 110])["nasa_score"]
    assert late > early
    assert late == pytest.approx(2 * np.expm1(1))


def test_labels_are_not_features_and_gaps_rejected():
    data = fixture()
    expected = build_features(data)
    data["rul"] = 999
    data["future_max_cycle"] = 999
    pd.testing.assert_frame_equal(expected, build_features(data))
    with pytest.raises(ValueError, match="contiguous"):
        build_features(data.drop(index=3))


def test_persistence_inference_roundtrip(tmp_path):
    import joblib

    from aero_maintenance.models.inference import predict_history

    data = fixture()
    model = candidates()["linear_regression"].fit(build_features(data), np.arange(len(data)))
    target = tmp_path / "trusted.joblib"
    joblib.dump({"pipeline": model}, target)
    actual = predict_history(target, data)
    np.testing.assert_allclose(
        actual.predicted_rul, np.maximum(model.predict(build_features(data)), 0)
    )
