"""Does local recalibration from morning "did you see frost?" answers improve Paala's frost warnings?

NOAA GSOD stations stand in for farmers: the station's observed daily minimum is the answer. Design was fixed
before results were seen (see docs/feedback-results.md). Nothing here changes the model: base probabilities are
the leave-one-winter-out probabilities from ml/evaluate.run().

Recalibration (per station s): logit(p') = logit(p) + a_s, a_s fitted by penalised logistic regression
(Gaussian prior mean 0, sd 1) on the station's answers from EARLIER winters only (expanding window).

Run: uv run python -m ml.feedback   -> docs/feedback-results.json, docs/feedback-results.md, docs/figures/feedback_*.png
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from ml.callrule import apply_call_cap
from ml.nights import load_all

ROOT = Path(__file__).resolve().parents[1]
T_MAIN = 3.0
T_SENS = (2.0, 4.0)
BASE_T = 3.0              # baseline forecast rule (same as ml/evaluate.py)
PRIOR_SD = 1.0
SAMPLE_FRAC = 0.10
N_SEEDS = 20
N_BOOT = 5000
MIN_COVER = 0.90
MIN_EARLIER = 2
P_CLIP = 1e-3
GRID = np.round(np.arange(0.005, 1.0, 0.005), 3)
SEED0 = 20260102
N_SEASON_DAYS = 77        # 1 Dec - 15 Feb
BAND_LO = 0.05            # A2: random check only for near-misses, BAND_LO <= p < call threshold
CHECK_GAP_NIGHTS = 14     # A2: at most one random check per station per 14 nights
SYSTEMS = ("baseline", "base", "A", "A2", "B", "C")


def limit_gap(frame, cand, gap=CHECK_GAP_NIGHTS):
    """Keep a candidate only if the previous kept one at the same station is >= `gap` nights earlier."""
    out = np.zeros(len(frame), bool)
    st, nt = frame["station"].values, frame["night"].values.astype("datetime64[D]").astype(np.int64)
    for s in pd.unique(st):
        last = None
        for i in np.flatnonzero(st == s):
            if cand[i] and (last is None or nt[i] - last >= gap):
                out[i] = True
                last = nt[i]
    return out


# ---------------------------------------------------------------- shift model
def _logit(p):
    p = np.clip(np.asarray(p, float), P_CLIP, 1 - P_CLIP)
    return np.log(p / (1 - p))


def _sig(x):
    return 1 / (1 + np.exp(-x))


def fit_shift(p, y, prior_sd=PRIOR_SD):
    """MAP log-odds shift a: maximise sum[y*log s(l+a) + (1-y)*log(1-s(l+a))] - a^2/(2 prior_sd^2).
    p: base probabilities, y: 0/1 answers. No answers -> 0.0."""
    p, y = np.asarray(p, float), np.asarray(y, float)
    ok = ~np.isnan(y) & ~np.isnan(p)
    if not ok.any():
        return 0.0
    l, y = _logit(p[ok]), y[ok]
    a = 0.0
    for _ in range(200):
        s = _sig(l + a)
        g = np.sum(y - s) - a / prior_sd ** 2
        h = -np.sum(s * (1 - s)) - 1 / prior_sd ** 2
        step = float(np.clip(g / h, -1.0, 1.0))   # damped Newton: the objective is concave, so this converges
        a -= step
        if abs(step) < 1e-10:
            break
    return float(a)


def apply_shift(p, a):
    return _sig(_logit(p) + a)


def walk_forward_probs(frame, avail, mode, winters):
    """Recalibrated probability for every row. frame: station, winter, p, y. avail: bool mask of usable answers.
    mode 'station': a fitted per station; 'district': one a fitted on all stations. Row in winter v uses only
    answers from winters strictly before v."""
    out = frame["p"].values.copy()
    for i, v in enumerate(winters):
        earlier = frame["winter"].isin(winters[:i]).values & avail & ~np.isnan(frame["y"].values)
        cur = (frame["winter"] == v).values
        if mode == "district":
            a = fit_shift(frame["p"].values[earlier], frame["y"].values[earlier])
            out[cur] = apply_shift(frame["p"].values[cur], a)
        else:
            for s in frame["station"].unique():
                sm = (frame["station"] == s).values
                m = earlier & sm
                a = fit_shift(frame["p"].values[m], frame["y"].values[m])
                out[cur & sm] = apply_shift(frame["p"].values[cur & sm], a)
    return out


# ---------------------------------------------------------------- calls
def calls_for(frame, fire):
    """Rolling 2-in-7 cap, per station, over the frame's nights (stations are separate sequences)."""
    out = np.zeros(len(frame), bool)
    st = frame["station"].values
    for s in pd.unique(st):
        idx = np.flatnonzero(st == s)
        out[idx] = apply_call_cap(frame["night"].values[idx], fire[idx])
    return out


def match_threshold(sub, p):
    """Lowest threshold whose capped calls on `sub` (earlier winters only) do not exceed the baseline's."""
    target = int(calls_for(sub, (sub["fc_tmin"].values <= BASE_T)).sum())
    lo, hi = 0, len(GRID) - 1
    if int(calls_for(sub, p >= GRID[hi]).sum()) > target:
        return 1.0
    while lo < hi:
        mid = (lo + hi) // 2
        if int(calls_for(sub, p >= GRID[mid]).sum()) <= target:
            hi = mid
        else:
            lo = mid + 1
    return float(GRID[lo])


# ---------------------------------------------------------------- data
def station_obs():
    """Per station: Series date -> GSOD MIN (C), read from the cached raw files (no download if cached)."""
    from data.stations import CANDIDATES, get_station
    summ = json.loads((ROOT / "data" / "cache" / "station_summary.json").read_text())
    used = [c for c in summ["candidates"] if c.get("used")]
    obs, meta = {}, {}
    for c in used:
        d = get_station(c["id"])
        obs[c["name"]] = d.dropna(subset=["tmin_c"]).drop_duplicates("date").set_index("date")["tmin_c"]
        meta[c["name"]] = dict(point_id=c["point_id"], dist_km=c["dist_km"])
    bias = {r["station"]: r["bias_c"] for r in summ["per_station"]}
    return obs, meta, bias


def build_frame(pooled, nights, folds, obs, meta, shift_days=1):
    """One row per (station, night D) in 1 Dec-15 Feb of every winter with >=90% station coverage.
    y_tmin = station MIN on date D+shift_days (GSOD UTC day)."""
    thr = {f["winter"]: f["threshold"] for f in folds}
    rows = []
    for st, m in meta.items():
        g = pooled[pooled["point_id"] == m["point_id"]].merge(
            nights[["point_id", "night", "fc_tmin", "era5_tmin"]], on=["point_id", "night"], how="left")
        g = g.sort_values("night").copy()
        g["station"] = st
        g["tmin_obs"] = obs[st].reindex(g["night"] + pd.Timedelta(days=shift_days)).values
        rows.append(g)
    f = pd.concat(rows, ignore_index=True)
    cov = f.groupby(["station", "winter"])["tmin_obs"].apply(lambda s: s.notna().sum() / N_SEASON_DAYS)
    ok = cov[cov >= MIN_COVER].reset_index()[["station", "winter"]]
    f = f.merge(ok, on=["station", "winter"])
    f["p_raw"] = f["p"]
    f["p"] = np.clip(f["p_raw"], P_CLIP, 1 - P_CLIP)
    f["thr_base"] = f["winter"].map(thr)
    f["called_base"] = False
    for st in f["station"].unique():           # Paala's actual (base) calls, as a history of who was warned
        idx = np.flatnonzero(f["station"].values == st)
        f.loc[f.index[idx], "called_base"] = apply_call_cap(
            f["night"].values[idx], f["p_raw"].values[idx] >= f["thr_base"].values[idx])
    return f.sort_values(["station", "night"]).reset_index(drop=True), cov


def alignment_check(pooled, nights, obs, meta):
    """Correlation of ERA5 night-D minimum with GSOD MIN on date D+k, k = -1, 0, 1, 2."""
    out = {}
    for k in (-1, 0, 1, 2):
        xs, ys = [], []
        for st, m in meta.items():
            g = nights[nights["point_id"] == m["point_id"]]
            y = obs[st].reindex(g["night"] + pd.Timedelta(days=k)).values
            ok = ~np.isnan(y) & g["era5_tmin"].notna().values
            xs.append(g["era5_tmin"].values[ok])
            ys.append(y[ok])
        x, y = np.concatenate(xs), np.concatenate(ys)
        out[str(k)] = dict(corr=float(np.corrcoef(x, y)[0, 1]), n=int(len(x)))
    return out


# ---------------------------------------------------------------- one scenario
def run_scenario(frame, T, seed_idx, test_mask_fn):
    """Returns per-station-winter records (test rows only) for baseline, base, A, B, C for one random seed."""
    f = frame.copy()
    f["y"] = np.where(f["tmin_obs"].isna(), np.nan, (f["tmin_obs"] <= T).astype(float))
    winters = sorted(f["winter"].unique())
    rng = np.random.default_rng(SEED0 + seed_idx)
    avail_A = f["called_base"].values | (rng.random(len(f)) < SAMPLE_FRAC)
    avail_B = np.ones(len(f), bool)
    band = ~f["called_base"].values & (f["p_raw"].values >= BAND_LO) & (f["p_raw"].values < f["thr_base"].values)
    avail_A2 = f["called_base"].values | limit_gap(f, band & (rng.random(len(f)) < SAMPLE_FRAC))
    p = {"base": f["p"].values,
         "A": walk_forward_probs(f, avail_A, "station", winters),
         "A2": walk_forward_probs(f, avail_A2, "station", winters),
         "B": walk_forward_probs(f, avail_B, "station", winters),
         "C": walk_forward_probs(f, avail_A, "district", winters)}
    test = test_mask_fn(f)
    recs = {}
    fire_base = (f["fc_tmin"].values <= BASE_T)
    calls = {"baseline": calls_for(f, fire_base)}
    for k in ("base", "A", "A2", "B", "C"):
        c = np.zeros(len(f), bool)
        for w in winters:
            cur = (f["winter"] == w).values
            if not (cur & test).any():
                continue
            earlier = f["winter"].isin([x for x in winters if x < w]).values
            thr = match_threshold(f[earlier], p[k][earlier])
            c |= calls_for(f, p[k] >= thr) & cur   # cap runs over the full station series; only winter w kept
        calls[k] = c
    y = f["y"].values
    obs_ok = ~np.isnan(y)
    for (st, w), idx in f[test & obs_ok].groupby(["station", "winter"]).groups.items():
        ix = np.asarray(f.index.get_indexer(idx))
        yy = y[ix]
        r = dict(station=st, winter=w, n=int(len(ix)), pos=int(yy.sum()))
        for k in SYSTEMS:
            c = calls[k][ix]
            pr = fire_base[ix].astype(float) if k == "baseline" else p[k][ix]
            r[k] = dict(sq=float(np.sum((pr - yy) ** 2)), caught=int((c & (yy == 1)).sum()),
                        false=int((c & (yy == 0)).sum()), calls=int(c.sum()), meanp=float(pr.mean()))
        recs[(st, w)] = r
    return recs, dict(p=p, avail_A=avail_A, f=f)


def test_rows(f):
    """Test rows: winters with at least MIN_EARLIER earlier usable winters at that station."""
    ws = sorted(f["winter"].unique())
    m = np.zeros(len(f), bool)
    for st, g in f.groupby("station"):
        sw = sorted(g["winter"].unique())
        for i, w in enumerate(sw):
            if i >= MIN_EARLIER:
                m[g.index[g["winter"] == w]] = True
    return m


def average_records(list_of_recs):
    keys = list_of_recs[0].keys()
    out = []
    for k in keys:
        r0 = list_of_recs[0][k]
        r = dict(station=r0["station"], winter=r0["winter"], n=r0["n"], pos=r0["pos"])
        for s in SYSTEMS:
            r[s] = {m: float(np.mean([x[k][s][m] for x in list_of_recs])) for m in r0[s]}
        out.append(r)
    return out


def summarise(recs):
    """Pooled metrics from station-winter records."""
    n = sum(r["n"] for r in recs)
    pos = sum(r["pos"] for r in recs)
    out = dict(station_winters=len(recs), nights=n, positives=pos,
               positives_per_station_winter=pos / len(recs), systems={})
    for s in SYSTEMS:
        caught = sum(r[s]["caught"] for r in recs)
        false = sum(r[s]["false"] for r in recs)
        out["systems"][s] = dict(
            brier=sum(r[s]["sq"] for r in recs) / n, caught=caught,
            caught_pct=100 * caught / pos if pos else float("nan"),
            false_calls_per_site_season=false / len(recs),
            calls_per_site_season=sum(r[s]["calls"] for r in recs) / len(recs),
            mean_p=sum(r[s]["meanp"] * r["n"] for r in recs) / n)
    out["base_rate"] = pos / n
    return out


def bootstrap(recs, n_boot=N_BOOT, seed=SEED0):
    rng = np.random.default_rng(seed)
    n = np.array([r["n"] for r in recs], float)
    pos = np.array([r["pos"] for r in recs], float)
    m = {s: {k: np.array([r[s][k] for r in recs], float) for k in ("sq", "caught", "false")} for s in SYSTEMS}
    idx = rng.integers(0, len(recs), (n_boot, len(recs)))
    N, P = n[idx].sum(1), pos[idx].sum(1)

    def stat(s):
        return (m[s]["sq"][idx].sum(1) / N, 100 * m[s]["caught"][idx].sum(1) / np.where(P > 0, P, np.nan),
                m[s]["false"][idx].sum(1) / len(recs))
    b = stat("base")
    res = {}
    for s in ("A", "A2", "B", "C"):
        x = stat(s)
        d = [x[i] - b[i] for i in range(3)]
        q = lambda v: [float(np.nanpercentile(v, 2.5)), float(np.nanpercentile(v, 97.5))]
        res[s] = dict(brier_diff_ci95=q(d[0]), caught_pct_diff_ci95=q(d[1]), false_per_site_diff_ci95=q(d[2]),
                      frac_brier_better=float(np.mean(d[0] < 0)))
    # per-site (A) minus district (C), the question of whether per-site adds anything
    xa, xc = stat("A"), stat("C")
    res["A_minus_C"] = dict(brier_diff_ci95=[float(np.nanpercentile(xa[0] - xc[0], q)) for q in (2.5, 97.5)],
                            caught_pct_diff_ci95=[float(np.nanpercentile(xa[1] - xc[1], q)) for q in (2.5, 97.5)],
                            frac_brier_better=float(np.mean(xa[0] - xc[0] < 0)))
    return res


def per_station(recs):
    out = {}
    for st in sorted({r["station"] for r in recs}):
        rr = [r for r in recs if r["station"] == st]
        s = summarise(rr)
        out[st] = dict(test_winters=[r["winter"] for r in rr], positives=s["positives"], nights=s["nights"],
                       brier={k: s["systems"][k]["brier"] for k in SYSTEMS},
                       caught_pct={k: s["systems"][k]["caught_pct"] for k in SYSTEMS},
                       false_per_season={k: s["systems"][k]["false_calls_per_site_season"] for k in SYSTEMS})
    return out


def run_threshold(frame, T, n_seeds=N_SEEDS):
    seeds = [run_scenario(frame, T, i, test_rows)[0] for i in range(n_seeds)]
    recs = average_records(seeds)
    res = summarise(recs)
    res["bootstrap"] = bootstrap(recs)
    res["per_station"] = per_station(recs)
    res["winters"] = sorted({r["winter"] for r in recs})
    ba = [sum(v["A"]["sq"] for v in s.values()) / sum(v["n"] for v in s.values()) for s in seeds]
    res["brier_A_across_seeds"] = dict(mean=float(np.mean(ba)), sd=float(np.std(ba)))
    return res, recs


def final_shifts(frame, T):
    """Per-station a_s fitted on all answers before the last test winter, scenario A (seed-averaged) and B."""
    f = frame.copy()
    f["y"] = np.where(f["tmin_obs"].isna(), np.nan, (f["tmin_obs"] <= T).astype(float))
    last = max(f["winter"])
    prior = (f["winter"] < last).values
    out = {}
    for st in sorted(f["station"].unique()):
        sm = (f["station"] == st).values & prior
        if not sm.any():
            continue
        aA, nA = [], []
        for i in range(N_SEEDS):
            rng = np.random.default_rng(SEED0 + i)
            av = f["called_base"].values | (rng.random(len(f)) < SAMPLE_FRAC)
            m = sm & av & ~np.isnan(f["y"].values)
            aA.append(fit_shift(f["p"].values[m], f["y"].values[m]))
            nA.append(int(m.sum()))
        mB = sm & ~np.isnan(f["y"].values)
        out[st] = dict(a_A=float(np.mean(aA)), n_answers_A=float(np.mean(nA)),
                       a_B=fit_shift(f["p"].values[mB], f["y"].values[mB]), n_answers_B=int(mB.sum()),
                       positives_B=int(f["y"].values[mB].sum()), fitted_on_winters_before=last)
    return out


# ---------------------------------------------------------------- outputs
def figures(res, shifts, figs):
    ps = res["per_station"]
    names = list(ps)
    x = np.arange(len(names))
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    w = 0.2
    for i, (k, lab, col) in enumerate((("base", "Paala base", "#7f8c8d"), ("A", "per-station shift, called + 10% answers", "#1f5f8b"),
                                       ("B", "per-station shift, all nights", "#2e8b57"), ("C", "district shift", "#d68910"))):
        ax.bar(x + (i - 1.5) * w, [ps[n]["brier"][k] for n in names], w, label=lab, color=col)
    ax.set_xticks(x)
    ax.set_xticklabels(names, rotation=30, ha="right")
    ax.set_ylabel("Brier score vs station answer (lower is better)")
    ax.legend(frameon=False, fontsize=8)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(figs / "feedback_brier.png", dpi=160)
    plt.close(fig)
    fig, ax = plt.subplots(figsize=(5.2, 4))
    for k, nk, mk, col, lab in (("a_A", "n_answers_A", "o", "#1f5f8b", "called + 10%"), ("a_B", "n_answers_B", "s", "#2e8b57", "all nights")):
        ax.scatter([v[nk] for v in shifts.values()], [v[k] for v in shifts.values()], marker=mk, color=col, label=lab)
    for st, v in shifts.items():
        ax.annotate(st, (v["n_answers_B"], v["a_B"]), fontsize=6, xytext=(3, 3), textcoords="offset points")
    ax.axhline(0, color="0.6", lw=0.8)
    ax.set_xlabel("Answers used to fit the shift")
    ax.set_ylabel("Fitted log-odds shift a_s")
    ax.legend(frameon=False, fontsize=8)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(figs / "feedback_shift.png", dpi=160)
    plt.close(fig)


def _ci(v, d=3):
    return f"[{v[0]:.{d}f}, {v[1]:.{d}f}]"


def sys_table(res):
    names = dict(baseline="Baseline (forecast min <= 3 C)", base="Paala base", A="Paala + per-station shift (A: called + 10% answers)",
                 A2="Paala + per-station shift (A2: called + 10% of near-miss nights, 0.05 <= p < threshold, max 1 per 14 nights)",
                 B="Paala + per-station shift (B: all nights, upper bound)", C="Paala + district shift (C: called + 10% answers)")
    L = ["| System | Brier | Caught % of answered-frost nights | False-alarm calls per site per season | Calls per site per season |",
         "|---|---|---|---|---|"]
    for k in SYSTEMS:
        s = res["systems"][k]
        L.append(f"| {names[k]} | {s['brier']:.4f} | {s['caught_pct']:.1f} | {s['false_calls_per_site_season']:.2f} | {s['calls_per_site_season']:.2f} |")
    return "\n".join(L)


def markdown(R):
    m = R["main"]
    L = ["# Farmer-feedback loop: does local recalibration help? (station test)", "",
         "Generated by `uv run python -m ml.feedback` from `docs/feedback-results.json`. Do not edit by hand.", "",
         "## Question and design", "",
         "Paala's feedback loop recalibrates a farmer's warnings from their own morning answers to \"did you see frost?\". "
         "Here NOAA GSOD stations stand in for farmers: the station's observed daily minimum is the answer. "
         "The design (thresholds, windows, systems) was fixed before any result was seen; the 2 C and 4 C runs are secondary sensitivity checks.", "",
         f"- Stations: {len(R['stations'])} (the GSOD stations used in `data/stations.py`), each matched to its nearest grid point: "
         + ", ".join(f"{k} ({v['point_id']}, {v['dist_km']} km)" for k, v in R['stations'].items()) + ".",
         f"- Usable station-winters need at least {int(MIN_COVER*100)}% of the {N_SEASON_DAYS} nights of 1 Dec to 15 Feb with a station reading. "
         "Usable winters per station: " + "; ".join(f"{k}: {len(v)}" for k, v in R['usable_winters'].items()) + ". 2025-26 is excluded (station data end 2025-08).",
         f"- Test winters at a station: those with at least {MIN_EARLIER} earlier usable winters. Test winters present: {', '.join(m['winters'])}. "
         f"{m['station_winters']} station-winters, {m['nights']} nights.",
         f"- Answer for night D: station MIN <= {T_MAIN:g} C (sensitivity 2 and 4 C).",
         "- Base probabilities: Paala trained leave-one-winter-out via `ml.evaluate.run()` (never trained on the test winter), at the station's grid point. "
         f"Probabilities are clipped to [{P_CLIP}, {1-P_CLIP}] before any logit; the base row is scored on the clipped values too.",
         "- Recalibration: logit(p') = logit(p) + a_s, a_s the MAP of a logistic regression with Gaussian prior (mean 0, sd 1), fitted only on the "
         "station's answers from winters before the test winter (expanding window). With no answers a_s = 0.",
         f"- Availability (A): answers exist on nights the station point was called by Paala's base call rule (train-matched threshold, 2-in-7 cap) plus a random {int(SAMPLE_FRAC*100)}% of other nights; "
         f"{N_SEEDS} seeds, results averaged. (B): answers on every night (upper bound). (C): one shared a fitted on all stations' earlier answers, with the availability of (A).",
         "- Call rule for every system: threshold chosen on earlier winters only (all stations' earlier station-winters), as the lowest value whose capped calls do not exceed the baseline's calls on those winters; 2-in-7 cap per station. "
         "Caught % = answered-frost nights (station MIN <= threshold) on which a call was made.",
         "- Uncertainty: bootstrap over station-winters, "
         f"{N_BOOT} resamples, for the difference (recalibrated minus base).", "",
         "## Date alignment of the station answer", "",
         "GSOD days are UTC days (IST 05:30 on date X to 05:30 on X+1). Night D runs 18:00 IST D to 08:00 IST D+1, and in Dec-Feb the minimum falls near sunrise "
         "(about 06:00-07:00 IST on D+1), which is after 00:00 UTC of D+1. So the minimum of night D belongs to GSOD date D+1, and the answer uses the GSOD MIN of D+1. "
         "Check: correlation between the ERA5 night-D minimum and GSOD MIN on date D+k over all station nights:", "",
         "| k | correlation | n |", "|---|---|---|"]
    for k, v in R["alignment"].items():
        L.append(f"| {k} | {v['corr']:.3f} | {v['n']} |")
    L += ["", f"Best alignment: k = {R['alignment_best']}.", "",
          "## Results (threshold 3 C, test winters only)", "",
          f"Answered-frost nights (positives): {m['positives']} over {m['station_winters']} station-winters, i.e. "
          f"{m['positives_per_station_winter']:.1f} per station-winter (base rate {100*m['base_rate']:.1f}% of nights). "
          "Per-station positives are listed in the table below.", "",
          sys_table(m), "",
          f"Mean predicted probability on these nights: base {m['systems']['base']['mean_p']:.3f}, A {m['systems']['A']['mean_p']:.3f}, "
          f"B {m['systems']['B']['mean_p']:.3f}, C {m['systems']['C']['mean_p']:.3f}; observed frequency {m['base_rate']:.3f}. "
          f"Scenario A Brier across the {N_SEEDS} seeds: mean {m['brier_A_across_seeds']['mean']:.4f}, sd {m['brier_A_across_seeds']['sd']:.4f}.", "",
          "Bootstrap 95% intervals for the difference (recalibrated minus base). Negative Brier difference means recalibration is better; "
          "positive caught % difference means more answered-frost nights caught.", "",
          "| Comparison | Brier difference | Caught % difference (points) | False calls per site per season difference | Share of resamples with lower Brier |",
          "|---|---|---|---|---|"]
    for k, lab in (("A", "A (per-station, called + 10%) - base"), ("A2", "A2 (per-station, called + near-miss checks) - base"), ("B", "B (per-station, all nights) - base"), ("C", "C (district) - base"), ("A_minus_C", "A - C (does per-site add to a district shift?)")):
        b = m["bootstrap"][k]
        fp = _ci(b["false_per_site_diff_ci95"], 2) if "false_per_site_diff_ci95" in b else "n/a"
        L.append(f"| {lab} | {_ci(b['brier_diff_ci95'], 4)} | {_ci(b['caught_pct_diff_ci95'], 1)} | {fp} | {b['frac_brier_better']:.2f} |")
    L += ["", "### Per station (test winters pooled)", "",
          "| Station | Test winters | Positives | Nights | Brier base | Brier A | Brier B | Brier C | Caught % base | Caught % A | Caught % C |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for st, v in m["per_station"].items():
        L.append(f"| {st} | {len(v['test_winters'])} | {v['positives']} | {v['nights']} | {v['brier']['base']:.4f} | {v['brier']['A']:.4f} | {v['brier']['B']:.4f} | "
                 f"{v['brier']['C']:.4f} | {v['caught_pct']['base']:.1f} | {v['caught_pct']['A']:.1f} | {v['caught_pct']['C']:.1f} |")
    L += ["", "### Fitted shifts", "",
          f"a_s fitted on all answers from winters before {R['shifts_fit_before']} (the last test winter). Mean ERA5 minus station minimum (all winter days, from `data/stations.py`) for context; "
          "ERA5 running warm means stations see more cold nights than the ERA5-based label, so a positive shift (raising the frost probability) is expected; the sites with the largest warm bias (Churu, Hisar, Amritsar) get the largest shifts.", "",
          "| Station | a_s (A) | answers (A, mean) | a_s (B) | answers (B) | positives (B) | mean ERA5 - station (deg C) |", "|---|---|---|---|---|---|---|"]
    for st, v in R["shifts"].items():
        L.append(f"| {st} | {v['a_A']:.2f} | {v['n_answers_A']:.0f} | {v['a_B']:.2f} | {v['n_answers_B']} | {v['positives_B']} | {R['era5_bias_c'].get(st, float('nan')):.2f} |")
    L += ["", "## Sensitivity to the answer threshold", "",
          "| Threshold | Positives | Brier base | Brier A | Brier B | Brier C | Brier diff A-base (95%) | Caught % base | Caught % A | Caught % C |", "|---|---|---|---|---|---|---|---|---|---|"]
    for t, s in R["sensitivity"].items():
        sy = s["systems"]
        L.append(f"| {t} C | {s['positives']} | {sy['base']['brier']:.4f} | {sy['A']['brier']:.4f} | {sy['B']['brier']:.4f} | {sy['C']['brier']:.4f} | "
                 f"{_ci(s['bootstrap']['A']['brier_diff_ci95'], 4)} | {sy['base']['caught_pct']:.1f} | {sy['A']['caught_pct']:.1f} | {sy['C']['caught_pct']:.1f} |")
    L += ["", "## Reading", ""] + R["reading"] + [
          "", "## Figures", "",
          "- `docs/figures/feedback_brier.png`: per-station Brier score, base against the three recalibrations.",
          "- `docs/figures/feedback_shift.png`: fitted shift a_s against the number of answers used.", "",
          "## Limitations", "",
          f"- {len(R['stations'])} stations is a small sample; most test station-winters have few frost-night answers, and the bootstrap resamples station-winters that share winters, so intervals are optimistic about between-winter variation.",
          "- Stations are not farmers' fields: a station answers for one site, the grid point is a 0.25-0.5 degree cell, and a real farmer's answer is a noisy human report.",
          "- A station minimum is screen-level (about 1.5-2 m) air temperature, not ground or canopy temperature, and may differ from what a farmer calls frost.",
          "- The answer threshold (3 C, with 2 and 4 C as sensitivity) is an assumption, not an agronomic damage threshold.",
          "- The base model was trained on an ERA5-based label (4 C, clear and calm), not on station answers, so part of any gain from a shift is correcting that label mismatch (a global bias), not learning anything local. Compare A with C for the local part.",
          "- The call history that creates answers in (A) uses the base model's calls; in a deployed loop the recalibrated model would decide who is warned, which changes later answers.",
          "- Station data end 2025-08, so the 2025-26 winter is not in this test.",
          "- Test winters per station are 2019-20 or later, a period with few frost winters; results may not transfer to colder winters."]
    return "\n".join(L) + "\n"


def reading(R):
    m = R["main"]
    b = m["bootstrap"]
    sy = m["systems"]

    def sig(ci):
        return "excludes zero" if ci[0] > 0 or ci[1] < 0 else "includes zero"
    out = []
    for k, lab in (("A", "per-station shift with random-10% answers (A)"), ("A2", "per-station shift with the deployed policy: called + near-miss checks (A2)"), ("B", "per-station shift with all answers (B)"), ("C", "district shift (C)")):
        d = sy[k]["brier"] - sy["base"]["brier"]
        out.append(f"- {lab}: Brier {sy['base']['brier']:.4f} -> {sy[k]['brier']:.4f} ({d:+.4f}; 95% interval {_ci(b[k]['brier_diff_ci95'], 4)}, {sig(b[k]['brier_diff_ci95'])}); "
                   f"caught % {sy['base']['caught_pct']:.1f} -> {sy[k]['caught_pct']:.1f} (interval {_ci(b[k]['caught_pct_diff_ci95'], 1)}, {sig(b[k]['caught_pct_diff_ci95'])}); "
                   f"false calls per site per season {sy['base']['false_calls_per_site_season']:.2f} -> {sy[k]['false_calls_per_site_season']:.2f}.")
    ac = b["A_minus_C"]
    out.append(f"- Per-site (A) against a single district shift (C): Brier difference {_ci(ac['brier_diff_ci95'], 4)} ({sig(ac['brier_diff_ci95'])}), "
               f"caught % difference {_ci(ac['caught_pct_diff_ci95'], 1)}.")
    gain = sy["base"]["brier"] - sy["A"]["brier"]
    helps_prob = b["A"]["brier_diff_ci95"][1] < 0
    local = ac["brier_diff_ci95"][1] < 0
    caught_ok = sy["A"]["caught_pct"] >= sy["baseline"]["caught_pct"]
    out.append("- Verdict, stated from the numbers above: " + (
        "recalibration improves the Brier score of the base model against station answers" if helps_prob else
        "recalibration does not clearly improve the Brier score against station answers")
        + "; " + ("per-site shifts beat a single district shift" if local else
                  "per-site shifts are not shown to beat a single district shift")
        + ". The call-rule metrics (caught % and false calls) are compared with the baseline above; "
        + ("A catches at least as many answered-frost nights as the forecast baseline." if caught_ok else
           "A catches fewer answered-frost nights than the forecast baseline.")
        + " See the limitations: this is a test with stations, 8 sites, and a base model not trained on station answers.")
    return out


def main():
    from ml.evaluate import run
    df, winters, folds, pooled = run()
    nights = df
    obs, meta, bias = station_obs()
    al = alignment_check(pooled, nights, obs, meta)
    best = max(al, key=lambda k: al[k]["corr"])
    frame, cov = build_frame(pooled, nights, folds, obs, meta, shift_days=1)
    usable = {st: sorted(frame.loc[frame["station"] == st, "winter"].unique()) for st in meta}
    main_res, recs = run_threshold(frame, T_MAIN)
    sens = {f"{t:g}": run_threshold(frame, t)[0] for t in T_SENS}
    sens[f"{T_MAIN:g}"] = main_res
    sens = {k: sens[k] for k in sorted(sens)}
    shifts = final_shifts(frame, T_MAIN)
    R = dict(design=dict(t_main=T_MAIN, t_sens=list(T_SENS), prior_sd=PRIOR_SD, sample_frac=SAMPLE_FRAC, n_seeds=N_SEEDS,
                         n_boot=N_BOOT, min_cover=MIN_COVER, min_earlier_winters=MIN_EARLIER, p_clip=P_CLIP, baseline_c=BASE_T),
             stations=meta, usable_winters=usable, alignment=al, alignment_best=int(best), main=main_res, sensitivity=sens,
             shifts=shifts, shifts_fit_before=max(frame["winter"]), era5_bias_c=bias,
             coverage={f"{s}|{w}": float(v) for (s, w), v in cov.items()})
    R["reading"] = reading(R)
    docs = ROOT / "docs"
    figs = docs / "figures"
    figs.mkdir(parents=True, exist_ok=True)
    figures(main_res, shifts, figs)
    (docs / "feedback-results.json").write_text(json.dumps(R, indent=1))
    (docs / "feedback-results.md").write_text(markdown(R), encoding="utf-8")
    print(sys_table(main_res))
    print(json.dumps(main_res["bootstrap"], indent=1))
    print("positives", main_res["positives"], "station-winters", main_res["station_winters"])


if __name__ == "__main__":
    main()
