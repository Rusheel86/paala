"""Label sensitivity: positive-night rate and positives per winter for t_thresh in {2,3,4,5} C, with and without
the clear/calm condition, from ERA5 night values at all region points and at the pilot points.

Run: uv run python -m ml.sensitivity     -> docs/sensitivity.json
"""
import json
from pathlib import Path

import pandas as pd

from ml.labels import CLOUD_MAX, WIND_MAX, frost_risk_night
from ml.nights import era5_nights, PILOT

ROOT = Path(__file__).resolve().parents[1]


def table(n):
    rows = []
    for clear in (False, True):
        for t in (2, 3, 4, 5):
            y = frost_risk_night(n["era5_tmin"], n["era5_cloud"], n["era5_wind"], t_thresh=t,
                                 cloud_max=CLOUD_MAX if clear else None, wind_max=WIND_MAX if clear else None)
            g = pd.Series(y, index=n.index).groupby(n["winter"]).sum()
            rows.append(dict(t_thresh=t, clear_calm=clear, rate_pct=100 * float(y.mean()), positives=int(y.sum()),
                             per_winter={k: int(v) for k, v in g.items()}))
    return rows


def main():
    n = era5_nights()
    pil = set(pd.read_csv(PILOT)["point_id"])
    out = dict(cloud_max=CLOUD_MAX, wind_max=WIND_MAX, n_nights_region=len(n),
               n_points=int(n["point_id"].nunique()), region=table(n),
               pilot=table(n[n["point_id"].isin(pil)]), n_nights_pilot=int(n["point_id"].isin(pil).sum()),
               era5_tmin_quantiles=n["era5_tmin"].quantile([0, .001, .01, .05, .25, .5]).round(2).to_dict())
    (ROOT / "docs" / "sensitivity.json").write_text(json.dumps(out, indent=1))
    for r in out["region"]:
        print(r["t_thresh"], r["clear_calm"], round(r["rate_pct"], 2), r["per_winter"])


if __name__ == "__main__":
    main()
