import numpy as np
import pandas as pd

from ml.feedback import apply_shift, fit_shift, walk_forward_probs


def test_shift_zero_without_answers():
    assert fit_shift(np.array([0.1, 0.2]), np.array([np.nan, np.nan])) == 0.0
    assert fit_shift(np.array([]), np.array([])) == 0.0


def test_shift_sign_follows_answers():
    p = np.full(40, 0.2)
    up = fit_shift(p, np.r_[np.ones(20), np.zeros(20)])     # frost 50% of the time, model says 20%
    down = fit_shift(p, np.r_[np.ones(1), np.zeros(39)])    # frost 2.5%, model says 20%
    assert up > 0 and down < 0
    assert apply_shift(p, up)[0] > 0.2 > apply_shift(p, down)[0]


def test_prior_shrinks_with_few_answers():
    p = np.full(3, 0.1)
    few = fit_shift(p, np.ones(3))
    many = fit_shift(np.full(300, 0.1), np.ones(300))
    assert 0 < few < many


def _frame(seed=0):
    rng = np.random.default_rng(seed)
    rows = []
    for w in ("2018-19", "2019-20", "2020-21"):
        for s in ("a", "b"):
            n = 30
            rows.append(pd.DataFrame(dict(station=s, winter=w, p=rng.uniform(0.05, 0.4, n),
                                          y=(rng.random(n) < 0.3).astype(float))))
    return pd.concat(rows, ignore_index=True)


def test_no_test_winter_answers_used():
    f = _frame()
    ws = ["2018-19", "2019-20", "2020-21"]
    avail = np.ones(len(f), bool)
    base = walk_forward_probs(f, avail, "station", ws)
    g = f.copy()
    g.loc[g["winter"] == "2020-21", "y"] = 1 - g.loc[g["winter"] == "2020-21", "y"]   # flip test-winter answers
    flipped = walk_forward_probs(g, avail, "station", ws)
    assert np.allclose(base, flipped)               # nothing changes: test-winter answers never used
    d = walk_forward_probs(g, avail, "district", ws)
    assert np.allclose(walk_forward_probs(f, avail, "district", ws), d)


def test_earlier_answers_do_change_later_winter_and_first_winter_is_base():
    f = _frame()
    ws = ["2018-19", "2019-20", "2020-21"]
    avail = np.ones(len(f), bool)
    out = walk_forward_probs(f, avail, "station", ws)
    first = (f["winter"] == "2018-19").values
    assert np.allclose(out[first], f["p"].values[first])      # no earlier answers -> a = 0
    g = f.copy()
    g.loc[g["winter"] == "2018-19", "y"] = 1.0
    assert not np.allclose(walk_forward_probs(g, avail, "station", ws)[(f["winter"] == "2019-20").values],
                           out[(f["winter"] == "2019-20").values])


def test_unavailable_answers_ignored():
    f = _frame()
    ws = ["2018-19", "2019-20", "2020-21"]
    none = np.zeros(len(f), bool)
    assert np.allclose(walk_forward_probs(f, none, "station", ws), f["p"].values)


def test_fit_matches_grid_search_with_many_positives():
    p = np.full(300, 0.001)
    y = np.r_[np.ones(100), np.zeros(200)]
    a = fit_shift(p, y)
    grid = np.linspace(-12, 12, 4801)
    l = np.log(0.001 / 0.999)
    s = 1 / (1 + np.exp(-(l + grid[:, None])))
    obj = (y * np.log(s) + (1 - y) * np.log(1 - s)).sum(1) - grid ** 2 / 2
    assert abs(a - grid[obj.argmax()]) < 0.01
