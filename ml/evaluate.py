"""Backtest: leave-one-winter-out over all winters (train on the others) plus the headline
"train 2017-18..2024-25, test 2025-26" (identical to the 2025-26 fold). Never random splits.

Systems (a "call" needs the rule to fire AND < 2 calls at that point in the previous 7 nights):
  baseline: fire if forecast night-min 2 m temperature <= 3 C
  Paala:    fire if calibrated probability >= threshold; the threshold is chosen on the TRAINING winters (from
            out-of-fold probabilities) as the lowest value that makes no more calls than the baseline makes on
            the same training winters.
Each grid point is treated as one farmer.

Run: uv run python -m ml.evaluate     -> docs/results.json, docs/results_tables.md, docs/figures/*.png
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from ml.callrule import apply_call_cap_df
from ml.labels import CLOUD_MAX, T_THRESH, WIND_MAX
from ml.nights import load_all
from ml.train import ALL_WINTERS, FEATURES, add_label, fit, predict

ROOT = Path(__file__).resolve().parents[1]
BASE_T = 3.0
GRID = np.round(np.arange(0.02, 0.96, 0.02), 2)
FIXED = (0.2, 0.3, 0.5)
SEED = 20260101


def baseline_fire(df):
    return (df["fc_tmin"] <= BASE_T).values


def choose_threshold(tr, p_tr):
    target = int(apply_call_cap_df(tr, baseline_fire(tr)).sum())
    grid = np.round(np.arange(0.005, 1.0, 0.005), 3)
    lo, hi = 0, len(grid) - 1  # bisection for the lowest threshold with calls <= target (calls fall as t rises)
    if int(apply_call_cap_df(tr, p_tr >= grid[hi]).sum()) > target:
        return 1.0, target
    while lo < hi:
        mid = (lo + hi) // 2
        if int(apply_call_cap_df(tr, p_tr >= grid[mid]).sum()) <= target:
            hi = mid
        else:
            lo = mid + 1
    return float(grid[lo]), target


def counts(te, calls, sub=None):
    m = np.ones(len(te), bool) if sub is None else sub
    y = te["y"].values[m] == 1
    c = np.asarray(calls)[m]
    return dict(positives=int(y.sum()), caught=int((y & c).sum()), calls=int(c.sum()),
                false_calls=int((~y & c).sum()), n_points=int(te.loc[m, "point_id"].nunique()),
                n_nights=int(m.sum()))


def run():
    df = add_label(load_all())
    df = df.dropna(subset=FEATURES + ["y"]).reset_index(drop=True)
    winters = [w for w in ALL_WINTERS if w in set(df["winter"])]
    folds, pooled_te = [], []
    for w in winters:
        tr = df[df["winter"] != w].reset_index(drop=True)
        te = df[df["winter"] == w].reset_index(drop=True)
        model, oof = fit(tr)
        te["p"] = predict(model, te)
        thr, tgt = choose_threshold(tr, oof)
        clim = float(tr["y"].mean())
        res = dict(winter=w, threshold=thr, train_baseline_calls=tgt, train_base_rate=clim)
        fires = {"baseline": baseline_fire(te), "paala": te["p"].values >= thr}
        for f in FIXED:
            fires[f"p>={f}"] = te["p"].values >= f
        for k, fire in fires.items():
            calls = apply_call_cap_df(te, fire).values
            res[k] = {"all": counts(te, calls), "pilot": counts(te, calls, te["pilot"].values)}
        res["curve"] = {str(t): {"all": counts(te, apply_call_cap_df(te, te["p"].values >= t).values),
                                 "pilot": counts(te, apply_call_cap_df(te, te["p"].values >= t).values,
                                                 te["pilot"].values)} for t in GRID}
        for sub, m in (("all", np.ones(len(te), bool)), ("pilot", te["pilot"].values)):
            y = te["y"].values[m]
            res[f"brier_{sub}"] = dict(
                n=int(m.sum()), paala=float(np.sum((te["p"].values[m] - y) ** 2)),
                baseline=float(np.sum((baseline_fire(te)[m].astype(float) - y) ** 2)),
                climatology=float(np.sum((clim - y) ** 2)))
        folds.append(res)
        pooled_te.append(te[["point_id", "night", "winter", "y", "p", "pilot"]])
    return df, winters, folds, pd.concat(pooled_te, ignore_index=True)


def agg(folds, key, sub, which=None):
    """Pool counts over the given fold list for system key."""
    out = dict(positives=0, caught=0, calls=0, false_calls=0, n_nights=0)
    for f in folds:
        c = f[key][sub] if which is None else f["curve"][which][sub]
        for k in out:
            out[k] += c[k]
    out["n_points"] = folds[0][key][sub]["n_points"] if which is None else folds[0]["curve"][which][sub]["n_points"]
    out["caught_pct"] = 100 * out["caught"] / out["positives"] if out["positives"] else float("nan")
    out["false_per_farmer_season"] = out["false_calls"] / (out["n_points"] * len(folds))
    out["caught_per_farmer_season"] = out["caught"] / (out["n_points"] * len(folds))
    out["positives_per_farmer_season"] = out["positives"] / (out["n_points"] * len(folds))
    return out


def brier(folds, sub):
    n = sum(f[f"brier_{sub}"]["n"] for f in folds)
    b = {k: sum(f[f"brier_{sub}"][k] for f in folds) / n for k in ("paala", "baseline", "climatology")}
    b["bss_paala"] = 1 - b["paala"] / b["climatology"]
    b["bss_baseline"] = 1 - b["baseline"] / b["climatology"]
    return b


def bootstrap(folds, sub, n_boot=5000):
    rng = np.random.default_rng(SEED)
    d_c, d_f = [], []
    for _ in range(n_boot):
        s = [folds[i] for i in rng.integers(0, len(folds), len(folds))]
        a, b = agg(s, "paala", sub), agg(s, "baseline", sub)
        if a["positives"] == 0:
            continue
        d_c.append(a["caught_pct"] - b["caught_pct"])
        d_f.append(a["false_per_farmer_season"] - b["false_per_farmer_season"])
    q = lambda x: [float(np.percentile(x, 2.5)), float(np.percentile(x, 97.5))]
    return dict(n_boot=len(d_c), caught_pct_diff_ci95=q(d_c), false_per_farmer_diff_ci95=q(d_f),
                frac_boot_paala_more_caught=float(np.mean(np.array(d_c) > 0)),
                frac_boot_paala_fewer_false=float(np.mean(np.array(d_f) < 0)))


def reliability_plot(pooled, path):
    edges = np.array([0, .02, .05, .1, .2, .3, .5, .7, 1.0001])
    b = np.digitize(pooled["p"], edges) - 1
    rows = []
    for i in range(len(edges) - 1):
        m = b == i
        if m.sum():
            rows.append((pooled.loc[m, "p"].mean(), pooled.loc[m, "y"].mean(), int(m.sum())))
    r = np.array(rows)
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(5.2, 6.2), gridspec_kw=dict(height_ratios=[3, 1]), sharex=True)
    a1.plot([0, 1], [0, 1], color="0.6", lw=1, ls="--", label="perfect calibration")
    a1.plot(r[:, 0], r[:, 1], "o-", color="#1f5f8b", label="Paala (pooled leave-one-winter-out)")
    a1.set_ylabel("Observed frequency of frost-risk night")
    a1.set_xlim(0, 1)
    a1.set_ylim(0, 1)
    a1.legend(frameon=False, loc="upper left")
    a2.bar(r[:, 0], r[:, 2], width=0.03, color="#1f5f8b")
    a2.set_yscale("log")
    a2.set_ylabel("Point-nights (log)")
    a2.set_xlabel("Predicted probability (mean per bin)")
    for a in (a1, a2):
        a.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)
    return [dict(mean_p=float(x[0]), observed=float(x[1]), n=int(x[2])) for x in r]


def curve_plot(folds, headline, path):
    fig, ax = plt.subplots(figsize=(5.8, 4.4))
    for sub_folds, label, col, ls in ((folds, "Paala, all 9 winters (leave-one-winter-out)", "#1f5f8b", "-"),
                                      ([headline], "Paala, 2025-26 only", "#1f5f8b", ":")):
        xs = [agg(sub_folds, "paala", "all", which=str(t))["false_per_farmer_season"] for t in GRID]
        ys = [agg(sub_folds, "paala", "all", which=str(t))["caught_pct"] for t in GRID]
        ax.plot(xs, ys, ls, color=col, lw=1.6, label=label)
    for sub_folds, label, mk in ((folds, "Baseline (forecast min <= 3 C), 9 winters", "s"),
                                 ([headline], "Baseline, 2025-26 only", "D")):
        a = agg(sub_folds, "baseline", "all")
        ax.plot(a["false_per_farmer_season"], a["caught_pct"], mk, color="#c0392b", label=label)
    ax.set_xlabel("False-alarm calls per farmer per season (1 Dec - 15 Feb)")
    ax.set_ylabel("Frost-risk nights caught (% of all frost-risk nights)")
    ax.legend(frameon=False, fontsize=8, loc="lower right")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def f1(x):
    return "n/a" if x != x else f"{x:.1f}"


def tables(res):
    L = []
    for sub, title in (("all", "Whole region"), ("pilot", "Sri Ganganagar pilot points")):
        L.append(f"### {title}\n")
        L.append("Per test winter (leave-one-winter-out). Positives = frost-risk point-nights; caught = positives on "
                 "which a call was made; false calls = calls on non-positive nights. Per farmer = per grid point.\n")
        L.append("| Winter | Positives (point-nights) | Positives per farmer | Baseline caught % | Baseline false calls/farmer | "
                 "Paala caught % | Paala false calls/farmer | Paala p threshold |")
        L.append("|---|---|---|---|---|---|---|---|")
        for f in res["folds"]:
            b, p = f["baseline"][sub], f["paala"][sub]
            np_ = b["n_points"]
            L.append(f"| {f['winter']} | {b['positives']} | {b['positives']/np_:.2f} | "
                     f"{f1(100*b['caught']/b['positives'] if b['positives'] else float('nan'))} | {b['false_calls']/np_:.2f} | "
                     f"{f1(100*p['caught']/p['positives'] if p['positives'] else float('nan'))} | {p['false_calls']/np_:.2f} | {f['threshold']:.3f} |")
        L.append("")
        L.append("Pooled (sums over test winters), and headline winter 2025-26:\n")
        L.append("| Scope | System | Positives/farmer/season | Caught % | Caught nights/farmer/season | False calls/farmer/season | Calls/farmer/season |")
        L.append("|---|---|---|---|---|---|---|")
        for scope, key in (("9 winters LOWO", "pooled"), ("2025-26 headline", "headline")):
            for sysname, k in (("Baseline (<=3 C)", "baseline"), ("Paala (train-matched threshold)", "paala"),
                               ("Paala p>=0.2", "p>=0.2"), ("Paala p>=0.3", "p>=0.3"), ("Paala p>=0.5", "p>=0.5")):
                a = res[key][k][sub]
                L.append(f"| {scope} | {sysname} | {a['positives_per_farmer_season']:.2f} | {f1(a['caught_pct'])} | "
                         f"{a['caught_per_farmer_season']:.2f} | {a['false_per_farmer_season']:.2f} | "
                         f"{(a['caught']+a['false_calls'])/(a['n_points']*(9 if key=='pooled' else 1)):.2f} |")
        L.append("")
        bs = res["brier"][sub]
        L.append(f"Brier (pooled LOWO, {sub}): Paala {bs['paala']:.4f}, baseline 0/1 forecast {bs['baseline']:.4f}, "
                 f"climatology {bs['climatology']:.4f}; skill score vs climatology: Paala {bs['bss_paala']:.3f}, baseline {bs['bss_baseline']:.3f}.\n")
        bt = res["bootstrap"][sub]
        L.append(f"Bootstrap over winters ({bt['n_boot']} resamples of the 9 test winters), Paala minus baseline: caught % "
                 f"95% interval [{bt['caught_pct_diff_ci95'][0]:.1f}, {bt['caught_pct_diff_ci95'][1]:.1f}] percentage points; "
                 f"false calls/farmer/season 95% interval [{bt['false_per_farmer_diff_ci95'][0]:.2f}, {bt['false_per_farmer_diff_ci95'][1]:.2f}].\n")
    return "\n".join(L)


def main():
    df, winters, folds, pooled = run()
    figs = ROOT / "docs" / "figures"
    figs.mkdir(parents=True, exist_ok=True)
    head = [f for f in folds if f["winter"] == "2025-26"][0]
    res = dict(label=dict(t_thresh=T_THRESH, cloud_max=CLOUD_MAX, wind_max=WIND_MAX), baseline_threshold_c=BASE_T,
               n_points=int(df["point_id"].nunique()), n_point_nights=int(len(df)), winters=winters,
               features=FEATURES, folds=[{k: v for k, v in f.items() if k != "curve"} for f in folds])
    res["pooled"] = {k: {s: agg(folds, k, s) for s in ("all", "pilot")} for k in ("baseline", "paala", "p>=0.2", "p>=0.3", "p>=0.5")}
    res["headline"] = {k: {s: agg([head], k, s) for s in ("all", "pilot")} for k in ("baseline", "paala", "p>=0.2", "p>=0.3", "p>=0.5")}
    res["brier"] = {s: brier(folds, s) for s in ("all", "pilot")}
    res["brier_headline"] = {s: brier([head], s) for s in ("all", "pilot")}
    res["bootstrap"] = {s: bootstrap(folds, s) for s in ("all", "pilot")}
    res["winters_paala_better_caught_and_not_more_false"] = [
        f["winter"] for f in folds
        if f["paala"]["all"]["caught"] / max(f["paala"]["all"]["positives"], 1) >= f["baseline"]["all"]["caught"] / max(f["baseline"]["all"]["positives"], 1)
        and f["paala"]["all"]["false_calls"] <= f["baseline"]["all"]["false_calls"]]
    res["curve_pooled"] = {str(t): agg(folds, "paala", "all", which=str(t)) for t in GRID}
    res["reliability"] = reliability_plot(pooled, figs / "reliability.png")
    curve_plot(folds, head, figs / "caught_vs_false_alarms.png")
    (ROOT / "docs" / "results.json").write_text(json.dumps(res, indent=1))
    (ROOT / "docs" / "results_tables.md").write_text(tables(res))
    print(tables(res))


if __name__ == "__main__":
    main()
