"""SageMaker training entry point (sklearn framework container, script mode). ml/train.py is not modified.

The job stages ml/{features,labels,train,export,sagemaker_entry}.py, so `ml` imports work. Input channel `train`
(SM_CHANNEL_TRAIN) holds nights.parquet (ml.nights.load_all() output); the model goes to SM_MODEL_DIR.
Trains on all 9 winters and also writes model.json (the Lambda format).
"""
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))   # staged layout: entry next to the ml/ folder
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from ml.export import to_json  # noqa: E402
from ml.features import FEATURES  # noqa: E402
from ml.train import ALL_WINTERS, add_label, fit, get_table, save  # noqa: E402


def main():
    out = Path(os.environ.get("SM_MODEL_DIR", "/opt/ml/model"))
    df = add_label(get_table())                      # reads $SM_CHANNEL_TRAIN/nights.parquet
    df = df[df["winter"].isin(ALL_WINTERS)].dropna(subset=FEATURES + ["y"])
    model, _ = fit(df)
    save(model, out)
    (out / "model.json").write_text(json.dumps(to_json(model), indent=1))
    print(f"trained on {len(df)} nights, positives {int(df['y'].sum())}")


if __name__ == "__main__":
    main()
