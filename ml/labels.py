"""Frost-risk night label (a documented PROXY, not observed ground frost).

Why a proxy: gridded 2 m air temperature (ERA5, 0.25 deg) and screen-level station readings almost never reach
0 deg C in this region, but ground/crop-canopy temperature on a clear, calm night is lower than 2 m air temperature.
Evidence used in choosing the defaults (see docs/results.md for the numbers):
  * The standard meteorological definition of ground frost is a grass-minimum temperature below 0 deg C
    (UK Met Office, https://weather.metoffice.gov.uk/learn-about/weather/types-of-weather/frost-and-ice/frost),
    and the grass minimum is lower than the screen (1.25-2 m) minimum, most on clear calm nights.
  * For Hisar, grass minimum temperature correlates with minimum temperature and with humidity/vapour pressure
    (Satyawan, Niwas and Khichar, 2008, Annals of Arid Zone 47(2); doi:10.56093/aaz.v47i2.64849). That paper, as far
    as could be read, gives no numeric screen-to-grass offset.
  * No Indian source giving a numeric screen-minimum threshold for ground frost was found, so t_thresh is an
    ASSUMPTION, chosen with the measured ERA5-vs-station bias (data/stations.py) and the sensitivity table
    (ml/sensitivity.py). It is not an agronomic damage threshold.

Definition: night D runs 18:00 IST on D to 08:00 IST on D+1.
    frost_risk_night = ERA5 night-min 2 m temperature <= t_thresh
                       AND mean night cloud cover <= cloud_max
                       AND mean night 10 m wind <= wind_max
Missing (NaN) inputs give False.
"""
import numpy as np
import pandas as pd

T_THRESH = 4.0     # deg C, ASSUMPTION (see above and docs/results.md)
CLOUD_MAX = 30.0   # percent, clear-sky condition (assumption)
WIND_MAX = 10.0    # km/h at 10 m, calm condition (assumption)


def frost_risk_night(tmin_c, night_cloud_pct, night_wind_kmh,
                     t_thresh=T_THRESH, cloud_max=CLOUD_MAX, wind_max=WIND_MAX):
    """Boolean frost-risk label; works on scalars or array-likes. Thresholds are inclusive (<=).
    Pass cloud_max=None and wind_max=None to drop the clear/calm condition. NaN input -> False."""
    t = np.asarray(tmin_c, dtype=float)
    c = np.asarray(night_cloud_pct, dtype=float)
    w = np.asarray(night_wind_kmh, dtype=float)
    with np.errstate(invalid="ignore"):
        ok = t <= t_thresh
        if cloud_max is not None:
            ok = ok & (c <= cloud_max)
        if wind_max is not None:
            ok = ok & (w <= wind_max)
    ok = np.where(np.isnan(t), False, ok)
    if cloud_max is not None:
        ok = np.where(np.isnan(c), False, ok)
    if wind_max is not None:
        ok = np.where(np.isnan(w), False, ok)
    return bool(ok) if ok.ndim == 0 else np.asarray(ok, dtype=bool)
