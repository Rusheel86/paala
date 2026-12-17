import numpy as np
import pandas as pd

from ml.callrule import apply_call_cap, apply_call_cap_df

D = pd.date_range("2025-12-01", periods=12)


def test_cap_blocks_third_call_in_seven_nights():
    fire = np.ones(12, dtype=bool)
    calls = apply_call_cap(D, fire)
    assert calls[:2].all() and not calls[2:7].any()


def test_window_slides_exactly_seven_nights():
    calls = apply_call_cap(D, np.ones(12, dtype=bool))
    # night 7: previous 7 nights are 0..6, calls on 0 and 1 are both inside (7-0=7, 7-1=6) -> blocked
    assert not calls[7]
    # night 8: night 0 is 8 nights back (outside), night 1 inside -> only 1 call -> allowed
    assert calls[8]
    # night 9: calls on 1 (8 back, outside) and 8 inside -> 1 call -> allowed
    assert calls[9]
    # night 10: calls on 8 and 9 inside -> blocked
    assert not calls[10]


def test_no_fire_no_call_and_blocked_fire_is_not_counted():
    fire = np.zeros(12, dtype=bool)
    fire[[0, 1, 2, 8]] = True
    calls = apply_call_cap(D, fire)
    assert calls.tolist() == [True, True, False] + [False] * 5 + [True] + [False] * 3


def test_per_point_independent():
    df = pd.DataFrame({"point_id": ["a"] * 3 + ["b"] * 3, "night": list(D[:3]) * 2})
    out = apply_call_cap_df(df, np.ones(6, dtype=bool))
    assert out.tolist() == [True, True, False, True, True, False]


def test_gap_between_winters():
    dates = pd.to_datetime(["2025-02-14", "2025-02-15", "2025-12-01", "2025-12-02", "2025-12-03"])
    calls = apply_call_cap(dates, np.ones(5, dtype=bool))
    assert calls.tolist() == [True, True, True, True, False]
