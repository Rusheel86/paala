"""Aggregate hourly data to per-night tables. Night D = 18:00 IST on D to 08:00 IST on D+1 (15 hourly stamps)."""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "data" / "cache"
POINTS = ROOT / "data" / "fixtures" / "region_points.csv"
PILOT = ROOT / "data" / "fixtures" / "pilot_points.csv"


def _night_key(df):
    t = df["time"]
    # hours 18-23 belong to date D; hours 00-08 belong to D-1; 09-17 are not night
    h = t.dt.hour
    d = t.dt.normalize()
    df = df.assign(night=np.where(h >= 18, d, d - pd.Timedelta(days=1)), hour=h)
    return df[(h >= 18) | (h <= 8)]


def winter_name(y):
    return f"{y}-{str(y + 1)[2:]}"


def _season_filter(n):
    m = n["night"].dt.month
    d = n["night"].dt.day
    ok = (m == 12) | (m == 1) | ((m == 2) & (d <= 15))
    n = n[ok].copy()
    n["winter"] = (n["night"].dt.year - (n["night"].dt.month <= 2).astype(int)).map(winter_name)
    return n


def era5_nights():
    e = _night_key(pd.read_parquet(CACHE / "era5.parquet"))
    g = e.groupby(["point_id", "night"])
    n = g.agg(era5_tmin=("temperature_2m", "min"), era5_cloud=("cloud_cover", "mean"),
              era5_wind=("wind_speed_10m", "mean"), nh=("hour", "size")).reset_index()
    n = n[n["nh"] == 15].drop(columns="nh")
    return _season_filter(n)


def hf_nights():
    h = pd.read_parquet(CACHE / "hf.parquet")
    h = _night_key(h)
    h = h.sort_values(["point_id", "night", "time"])
    h["dpd"] = h["temperature_2m"] - h["dew_point_2m"]
    g = h.groupby(["point_id", "night"])
    n = g.agg(fc_tmin=("temperature_2m", "min"), fc_cloud=("cloud_cover", "mean"),
              fc_cloud_low=("cloud_cover_low", "mean"), fc_wind=("wind_speed_10m", "mean"),
              nh=("hour", "size")).reset_index()
    idx = g["temperature_2m"].idxmin()
    n["fc_dpd_at_min"] = h.loc[idx.values, "dpd"].values
    ev = h[(h["hour"] >= 18) & (h["hour"] <= 22)].groupby(["point_id", "night"])["relative_humidity_2m"].mean()
    n = n.merge(ev.rename("fc_rh_evening").reset_index(), on=["point_id", "night"], how="left")
    n = n[n["nh"] == 15].drop(columns="nh").sort_values(["point_id", "night"])
    # previous night's forecast min (calendar previous night); NaN if that night is absent
    prev = n[["point_id", "night", "fc_tmin"]].copy()
    prev["night"] = prev["night"] + pd.Timedelta(days=1)
    n = n.merge(prev.rename(columns={"fc_tmin": "fc_tmin_prev"}), on=["point_id", "night"], how="left")
    return _season_filter(n)


def load_all():
    """One row per (point, night) with era5_* truth columns and fc_* forecast columns plus static features."""
    pts = pd.read_csv(POINTS)
    n = hf_nights().merge(era5_nights().drop(columns="winter"), on=["point_id", "night"], how="inner")
    n = n.merge(pts[["point_id", "elevation_m", "lat", "lon"]], on="point_id")
    doy = n["night"].dt.dayofyear
    n["doy_sin"] = np.sin(2 * np.pi * doy / 365.25)
    n["doy_cos"] = np.cos(2 * np.pi * doy / 365.25)
    pil = set(pd.read_csv(PILOT)["point_id"])
    n["pilot"] = n["point_id"].isin(pil)
    return n.sort_values(["point_id", "night"]).reset_index(drop=True)
