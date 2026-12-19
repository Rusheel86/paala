"""Seed ~300 SIMULATED farmers and 8 REPLAYED real nights so the dashboard and recalibration have content.

    uv run python scripts/demo_seed.py        # writes .paala_local/state.json; then run scripts/local_run.py

What is real and what is simulated:
  * REAL: forecasts and frost labels. The 8 consecutive nights of winter 2025-26 with the most ERA5 frost-risk
    positives at the 8 pilot grid points are replayed (chosen by ml.labels on data/cache). Each night's forecast is
    the cached Open-Meteo Historical Forecast for the PIN's grid point -> the same feature code and model as live.
    The replay model is the 8-winter model ml/artifacts/model.joblib (2017-24), which never saw winter 2025-26,
    so the replayed probabilities are out-of-sample. Tonight is NOT replayed: tonight runs on the live forecast
    in scripts/local_run.py (and may well be warm, with no calls).
  * SIMULATED (simulated=true everywhere): the farmers and their answers.
      - 300 fictitious phone numbers over the 28 PINs (random per-PIN weights, fixed seed 20261220), crops mustard
        40% / potato 20% / chickpea 15% / vegetables 25%.
      - Each replayed night runs the real chain: recalibrate -> score -> select -> call; the next morning the real
        `morning` rule asks last night's called farmers + a seeded 10% of the rest.
      - 75% of asked farmers pick up. The truth they report is the ERA5 frost-risk label (ml/labels.py) at the PIN's
        grid point that night; 10% of answers are flipped (misreport rate). Stated local bias: farmers in four
        "frost pocket" PINs (335001, 335002, 335022, 335025) say "yes" with probability 0.30 even when the label is
        no (the model under-warns there), so recalibration has a real-ish signal to learn.
      - Alert calls are marked answered with probability 0.8 (else "placed").
"""
import json
import math
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import aws_local  # noqa: E402
sys.path.insert(0, str(ROOT))

aws_local.set_env("simulator")
from moto import mock_aws  # noqa: E402

SEED, N_FARMERS, N_NIGHTS, PICKUP, FLIP, POCKET_YES = 20261220, 300, 8, 0.75, 0.10, 0.30
POCKETS = {"335001", "335002", "335022", "335025"}
WINTER = "2025-26"


def pick_nights(table):
    """The N_NIGHTS consecutive nights of WINTER with most label positives at the pilot points."""
    t = table[(table["winter"] == WINTER) & table["pilot"]]
    per = t.groupby("night")["y"].sum().sort_index()
    per = per.reindex(__import__("pandas").date_range(per.index.min(), per.index.max()), fill_value=0)
    roll = per.rolling(N_NIGHTS).sum().dropna()
    end = roll.idxmax()
    return [d.strftime("%Y-%m-%d") for d in per.loc[:end].index[-N_NIGHTS:]], int(roll.max())


def seed():
    import pandas as pd
    import joblib
    import answer
    import call
    import morning
    import paala_common as pc
    import recalibrate
    import score
    import select_calls
    from ml.export import to_json
    from ml.nights import CACHE, load_all
    from ml.train import add_label
    from local_run import STATE
    rng = random.Random(SEED)
    table = add_label(load_all())
    nights, n_pos = pick_nights(table)
    truth = {(r.point_id, r.night.strftime("%Y-%m-%d")): int(r.y) for r in table.itertuples()}
    hf = pd.read_parquet(CACHE / "hf.parquet")
    hf = hf[hf["winter"] == WINTER].sort_values("time")
    pinmap = pc.pin_map()
    hourly = {}
    for pid, g in hf.groupby("point_id"):
        hourly[pid] = {"time": g["time"].dt.strftime("%Y-%m-%dT%H:%M").tolist(), **{k: g[k].tolist() for k in pc.HOURLY_VARS}}
    pins = [p["pincode"] for p in pc.load_pins()]
    weights = [rng.uniform(0.5, 2.0) for _ in pins]
    model_json = to_json(joblib.load(ROOT / "ml" / "artifacts" / "model.joblib"))
    with mock_aws():
        aws_local.create_resources()
        pc.s3_put_json("model/model.json", model_json)    # replay model: never saw winter 2025-26
        crops = rng.choices(["1", "2", "3", "4"], weights=[40, 20, 15, 25], k=N_FARMERS)
        for i, (crop, pin) in enumerate(zip(crops, rng.choices(pins, weights, k=N_FARMERS))):
            r = answer.handler({"action": "signup", "phone": f"+91900000{i:04d}", "pincode": pin, "crop": crop,
                                "simulated": True})
            assert r["status"] == "ok"
        phone = {f["farmer_id"]: f["phone"] for f in pc.scan_all("farmers")}
        forecasts = {}
        for n in nights:
            locs = {}
            for pin in pins:
                h = hourly[pinmap[pin]["point_id"]]
                lo = h["time"].index(f"{pc.night_offset(n, -1)}T00:00")
                locs[pin] = {k: v[lo:lo + 72] for k, v in h.items()}
            forecasts[n] = {"night": n, "source": "replay", "locations": locs}
            pc.s3_put_json(f"forecasts/{n}.json", forecasts[n])
            recalibrate.handler({"night": n})
            score.handler({"night": n})
            for s in select_calls.handler({"night": n}):
                call.handler(s)
                pc.update_call(s["farmer_id"], f"{n}#alert", status="answered" if rng.random() < 0.8 else "placed")
            minute = 0
            for m in morning.handler({"night": n}):
                call.handler(m)
                if rng.random() > PICKUP:
                    continue
                yes = truth.get((pinmap[m["pincode"]]["point_id"], n), 0) == 1
                if m["pincode"] in POCKETS and not yes:
                    yes = rng.random() < POCKET_YES
                if rng.random() < FLIP:
                    yes = not yes
                minute += 1
                answer.handler({"action": "feedback", "phone": phone[m["farmer_id"]], "night": n, "simulated": True,
                                "answer": "1" if yes else "2",
                                "created_at": f"{pc.night_offset(n, 1)}T08:{(minute // 2) % 60:02d}:00+05:30"})
        aws_local.dump_state(STATE)
        (STATE.parent / "model_replay.json").write_text(json.dumps(model_json))
        (STATE.parent / "replay_forecasts.json").write_text(json.dumps(forecasts))   # for scripts/seed_aws.py
        fb = pc.scan_all("feedback")
        calls = pc.scan_all("calls")
        p_all = [r["p_model"] for r in pc.scan_all("risk")]
    print(f"replayed nights {nights[0]}..{nights[-1]} ({n_pos} frost-risk positives at pilot points); "
          f"{N_FARMERS} simulated farmers, {sum(1 for c in calls if c['sk'].endswith('#alert'))} alert calls, "
          f"{len(fb)} answers ({sum(1 for f in fb if f['answer'] == 1)} yes); "
          f"P(frost) on replayed nights {min(p_all):.3f}-{max(p_all):.3f}")


if __name__ == "__main__":
    seed()
