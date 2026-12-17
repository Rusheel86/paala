"""Train the Paala frost-risk model: StandardScaler + LogisticRegression, then isotonic calibration fitted on
out-of-fold (inner leave-one-winter-out) predictions from the training winters only.

Local:      uv run python -m ml.train --train-winters 2017-18 2018-19 ... 2024-25
SageMaker:  if SM_CHANNEL_TRAIN is set, nights.parquet is read from that directory and artifacts are written to
            SM_MODEL_DIR; otherwise the table is built from data/cache and written to ml/artifacts.
"""
import argparse
import json
import os
import warnings
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from ml.features import FEATURES
from ml.labels import frost_risk_night

warnings.filterwarnings("ignore", category=FutureWarning, module="sklearn")

ALL_WINTERS = [f"{y}-{str(y + 1)[2:]}" for y in range(2017, 2026)]


def _pipe():
    return make_pipeline(StandardScaler(), LogisticRegression(C=1.0, max_iter=1000))


def add_label(df):
    df = df.copy()
    df["y"] = frost_risk_night(df["era5_tmin"], df["era5_cloud"], df["era5_wind"]).astype(int)
    return df


def fit(train):
    """train: nights with FEATURES, y, winter. Returns (model dict, oof probabilities aligned to train rows)."""
    train = train.reset_index(drop=True)
    X, y = train[FEATURES].values, train["y"].values
    wins = sorted(train["winter"].unique())
    oof = np.full(len(train), np.nan)
    if len(wins) >= 2:
        for w in wins:
            te = (train["winter"] == w).values
            if y[~te].sum() == 0 or y[~te].min() == y[~te].max():
                continue
            m = _pipe().fit(X[~te], y[~te])
            oof[te] = m.predict_proba(X[te])[:, 1]
    ok = ~np.isnan(oof)
    iso = IsotonicRegression(y_min=0, y_max=1, out_of_bounds="clip").fit(oof[ok], y[ok])
    pipe = _pipe().fit(X, y)
    model = dict(pipe=pipe, iso=iso, features=FEATURES, train_winters=wins)
    oof_cal = np.where(ok, iso.predict(np.where(ok, oof, 0.0)), 0.0)
    return model, oof_cal


def predict(model, df):
    p = model["pipe"].predict_proba(df[model["features"]].values)[:, 1]
    return model["iso"].predict(p)


def save(model, outdir):
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, outdir / "model.joblib")
    lr = model["pipe"][-1]
    sc = model["pipe"][0]
    js = dict(features=model["features"], train_winters=model["train_winters"],
              intercept=float(lr.intercept_[0]),
              coef_standardised=dict(zip(model["features"], map(float, lr.coef_[0]))),
              feature_mean=dict(zip(model["features"], map(float, sc.mean_))),
              feature_scale=dict(zip(model["features"], map(float, sc.scale_))),
              isotonic_x=list(map(float, model["iso"].X_thresholds_)),
              isotonic_y=list(map(float, model["iso"].y_thresholds_)))
    (outdir / "coefficients.json").write_text(json.dumps(js, indent=1))


def get_table():
    ch = os.environ.get("SM_CHANNEL_TRAIN")
    if ch:
        return pd.read_parquet(Path(ch) / "nights.parquet")
    from ml.nights import load_all
    return load_all()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--train-winters", nargs="*", default=ALL_WINTERS[:-1])
    ap.add_argument("--out", default=os.environ.get("SM_MODEL_DIR", str(Path(__file__).parent / "artifacts")))
    a = ap.parse_args()
    df = add_label(get_table())
    df = df[df["winter"].isin(a.train_winters)].dropna(subset=FEATURES + ["y"])
    model, _ = fit(df)
    save(model, a.out)
    print(f"trained on {len(df)} nights, {len(model['train_winters'])} winters, positives {int(df['y'].sum())}; saved to {a.out}")


if __name__ == "__main__":
    main()
