"""Export the final model as pure JSON for Lambda (no sklearn there).

    uv run python -m ml.export            # trains on all 9 winters if ml/export/_final/model.joblib is missing

Writes ml/export/model.json and ml/export/calibration.json (empty: district_shift 0, no PIN shifts).
"""
import json
from pathlib import Path

import joblib

from ml.train import ALL_WINTERS, add_label, fit, get_table, save
from ml.features import FEATURES

OUT = Path(__file__).parent / "export"
FINAL = OUT / "_final"


def final_model():
    path = FINAL / "model.joblib"
    if not path.exists():
        df = add_label(get_table())
        df = df[df["winter"].isin(ALL_WINTERS)].dropna(subset=FEATURES + ["y"])
        model, _ = fit(df)
        save(model, FINAL)
    return joblib.load(path)


def to_json(model):
    sc, lr = model["pipe"][0], model["pipe"][-1]
    wins = model["train_winters"]
    return dict(
        version=f"lr-iso-{wins[0][:4]}-{wins[-1][:4]}",
        features=list(model["features"]),
        train_winters=list(wins),
        mean=list(map(float, sc.mean_)),
        scale=list(map(float, sc.scale_)),
        coef=list(map(float, lr.coef_[0])),
        intercept=float(lr.intercept_[0]),
        iso_x=list(map(float, model["iso"].X_thresholds_)),
        iso_y=list(map(float, model["iso"].y_thresholds_)),
    )


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    js = to_json(final_model())
    (OUT / "model.json").write_text(json.dumps(js, indent=1))
    (OUT / "calibration.json").write_text(json.dumps({"district_shift": 0, "pins": {}}))
    print(f"exported {js['version']} ({len(js['iso_x'])} isotonic knots) to {OUT}")


if __name__ == "__main__":
    main()
