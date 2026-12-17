"""Rolling call cap: a point is called on night D if the rule fires and it has had fewer than
`max_calls` calls in the previous `window` nights (D-window .. D-1). Blocked fires are not calls."""
from collections import deque

import numpy as np
import pandas as pd


def apply_call_cap(dates, fire, max_calls=2, window=7):
    """dates: sortable datetimes for ONE point (any gaps allowed, e.g. between winters); fire: bool array.
    Returns bool array of actual calls, in the original order."""
    days = pd.to_datetime(pd.Series(dates)).values.astype("datetime64[D]").astype(np.int64)
    fire = np.asarray(fire, dtype=bool)
    order = np.argsort(days, kind="stable")
    calls = np.zeros(len(fire), dtype=bool)
    recent = deque()  # days of past calls still inside the window
    for i in order:
        d = days[i]
        while recent and d - recent[0] > window:
            recent.popleft()
        if fire[i] and len(recent) < max_calls:
            calls[i] = True
            recent.append(d)
    return calls


def apply_call_cap_df(df, fire, max_calls=2, window=7):
    """df has point_id and night; fire aligned to df rows. Returns bool Series of calls (same index)."""
    fire = np.asarray(fire, dtype=bool)
    out = np.zeros(len(df), dtype=bool)
    pid = df["point_id"].values
    for p in pd.unique(pid):
        idx = np.flatnonzero(pid == p)
        out[idx] = apply_call_cap(df["night"].values[idx], fire[idx], max_calls, window)
    return pd.Series(out, index=df.index)
