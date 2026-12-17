"""Calls per farmer per season under the deployed policy, on the pooled 9-winter leave-one-winter-out backtest.

A farmer = a grid point (one farmer per point and crop). Per point and season (1 Dec-15 Feb nights present):
  alerts          nights with p >= crop threshold, 2-in-7 cap (ml.callrule)
  feedback after  one feedback call per alert
  random checks   uncalled nights with BORDERLINE_P_MIN <= p < threshold, each kept with prob 10% (20 seeds
                  averaged), at most one per 14 nights per point
Crop thresholds as in the contract (potato/vegetables 0.20, mustard/chickpea 0.30) and the demo crop mix
(mustard 40%, potato 20%, chickpea 15%, vegetables 25%) for the weighted row.
Run: uv run python -m ml.call_volume  -> docs/call-volume.json
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "functions"))
import paala_common as pc  # noqa: E402
from ml.callrule import apply_call_cap  # noqa: E402
from ml.evaluate import run  # noqa: E402

MIX = {"mustard": 0.40, "potato": 0.20, "chickpea": 0.15, "vegetables": 0.25}
SEEDS = 20


def volume(pooled, thr):
    a = chk = 0.0
    n_ps = 0
    for (pid, w), g in pooled.groupby(["point_id", "winter"]):
        g = g.sort_values("night")
        p, d = g["p"].values, g["night"].values
        alerts = apply_call_cap(d, p >= thr)
        band = ~alerts & (p >= pc.BORDERLINE_P_MIN) & (p < thr)
        days = pd.to_datetime(g["night"]).values.astype("datetime64[D]").astype(np.int64)
        c = []
        for s in range(SEEDS):
            r = np.random.default_rng(1000 + s).random(len(p)) < pc.RANDOM_CHECK_SAMPLE
            last, k = None, 0
            for i in np.flatnonzero(band & r):
                if last is None or days[i] - last >= pc.RANDOM_CHECK_GAP_NIGHTS:
                    k += 1
                    last = days[i]
            c.append(k)
        a += alerts.sum()
        chk += np.mean(c)
        n_ps += 1
    return dict(alerts=a / n_ps, feedback_after_alert=a / n_ps, random_checks=chk / n_ps,
                total=(2 * a + chk) / n_ps, point_seasons=n_ps)


def main():
    _, _, _, pooled = run()
    out = {}
    for name, sub in (("all_points", pooled), ("pilot_points", pooled[pooled["pilot"]])):
        per = {c: volume(sub, t) for c, t in pc.CROP_THRESHOLDS.items() if c in ("mustard", "potato")}
        per["chickpea"], per["vegetables"] = per["mustard"], per["potato"]    # same thresholds
        mix = {k: sum(MIX[c] * per[c][k] for c in MIX) for k in ("alerts", "feedback_after_alert", "random_checks", "total")}
        out[name] = dict(by_crop={c: per[c] for c in MIX}, crop_mix_weighted=mix)
    out["_note"] = ("calls per farmer per season (1 Dec-15 Feb); LOO probabilities, 9 winters; random checks only for "
                    "near-misses 0.05 <= p < threshold, 10% sampled, max 1 per 14 nights; feedback after alert = 1 per alert")
    (ROOT / "docs" / "call-volume.json").write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v["crop_mix_weighted"] for k, v in out.items() if k != "_note"}, indent=1))


if __name__ == "__main__":
    main()
