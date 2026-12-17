"""functions/paala_common.py (pure python) must equal ml/features.py + sklearn on cached rows."""
import json

import joblib
import numpy as np
import pandas as pd
import pytest

from tests import fn_env  # noqa: F401  (sys.path)
import paala_common as pc
from ml.features import FEATURES
from ml.nights import CACHE, load_all

FINAL = fn_env.ROOT / "ml" / "export" / "_final" / "model.joblib"
MODEL_JSON = fn_env.ROOT / "ml" / "export" / "model.json"
pytestmark = pytest.mark.skipif(not (FINAL.exists() and MODEL_JSON.exists()), reason="run python -m ml.export")


def test_feature_names_match():
    assert pc.FEATURES == FEATURES


def test_features_and_prediction_parity():
    nights = load_all()
    hf = pd.read_parquet(CACHE / "hf.parquet")
    model = joblib.load(FINAL)
    mj = json.loads(MODEL_JSON.read_text())
    n_checked = 0
    for pid, winter in [("P053", "2023-24"), ("P052", "2018-19"), ("P054", "2024-25")]:
        h = hf[(hf.point_id == pid) & (hf.winter == winter)].sort_values("time")
        hourly = {"time": h["time"].dt.strftime("%Y-%m-%dT%H:%M").tolist(),
                  **{k: h[k].tolist() for k in pc.HOURLY_VARS}}
        rows = nights[(nights.point_id == pid) & (nights.winter == winter)].dropna(subset=FEATURES)
        assert len(rows) > 50
        sk = model["pipe"].predict_proba(rows[FEATURES].values)[:, 1]
        sk = model["iso"].predict(sk)
        for (_, r), p_sk in zip(rows.iterrows(), sk):
            night = r["night"].strftime("%Y-%m-%d")
            f = pc.night_features(hourly, night, r["elevation_m"])
            assert f is not None
            for k in FEATURES:
                assert f[k] == pytest.approx(r[k], abs=1e-6), (night, k)
            assert pc.predict(mj, f) == pytest.approx(p_sk, abs=1e-6)
            n_checked += 1
    assert n_checked > 150


def test_shift_matches_ml_feedback():
    from ml.feedback import fit_shift, apply_shift
    rng = np.random.default_rng(1)
    p = rng.uniform(0.01, 0.9, 40)
    y = (rng.uniform(size=40) < np.clip(p * 1.8, 0, 1)).astype(float)
    assert pc.fit_shift(p, y) == pytest.approx(fit_shift(p, y), abs=1e-6)
    assert pc.apply_shift(0.3, 0.5) == pytest.approx(float(apply_shift(0.3, 0.5)), abs=1e-9)
