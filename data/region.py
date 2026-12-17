"""Build the NW India frost-belt grid points.

Region: all India Post offices in Punjab, Haryana, Chandigarh and the Rajasthan districts
GANGANAGAR, HANUMANGARH, BIKANER, CHURU, JHUNJHUNU, SIKAR. Offices with coordinates outside a
per-state bounding box are dropped. Offices are binned to a 0.5 degree grid (cell = floor(coord/0.5));
a cell with at least one office becomes one point, located at the mean of its valid office coordinates
(so the point lies on populated land). Elevation comes from the Open-Meteo elevation API.
The 28 Sri Ganganagar PIN centroids are mapped to the nearest point (pilot).

Run: uv run python data/region.py
"""
import math
from pathlib import Path

import numpy as np
import pandas as pd
import requests

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw" / "pincode_directory.csv"
OUT = HERE / "fixtures" / "region_points.csv"
PILOT_IN = HERE / "fixtures" / "pincodes_sri_ganganagar.csv"
PILOT_OUT = HERE / "fixtures" / "pilot_points.csv"
STEP = 0.5
RJ_DISTRICTS = ["GANGANAGAR", "HANUMANGARH", "BIKANER", "CHURU", "JHUNJHUNU", "SIKAR"]
# (lat_min, lat_max, lon_min, lon_max): generous per-state boxes used only to drop bad coordinates.
BBOX = {
    "PUNJAB": (29.4, 32.6, 73.8, 77.0),
    "HARYANA": (27.6, 31.0, 74.4, 77.7),
    "CHANDIGARH": (30.6, 30.85, 76.6, 76.9),
    "RAJASTHAN": (26.8, 30.3, 71.6, 76.2),
}


def load_offices(path=RAW):
    d = pd.read_csv(path, dtype=str, low_memory=False)
    d["StateName"] = d["StateName"].str.strip().str.upper()
    d["District"] = d["District"].str.strip().str.upper()
    keep = d["StateName"].isin(["PUNJAB", "HARYANA", "CHANDIGARH"]) | (
        (d["StateName"] == "RAJASTHAN") & d["District"].isin(RJ_DISTRICTS))
    d = d[keep].copy()
    d["lat"] = pd.to_numeric(d["Latitude"], errors="coerce")
    d["lon"] = pd.to_numeric(d["Longitude"], errors="coerce")
    n_all = len(d)

    def ok(r):
        b = BBOX[r.StateName]
        return b[0] <= r.lat <= b[1] and b[2] <= r.lon <= b[3]

    d = d.dropna(subset=["lat", "lon"])
    d = d[d.apply(ok, axis=1)]
    return d, n_all


def build_points(d, step=STEP):
    d = d.copy()
    d["ci"] = np.floor(d["lat"] / step).astype(int)
    d["cj"] = np.floor(d["lon"] / step).astype(int)
    g = d.groupby(["ci", "cj"]).agg(lat=("lat", "mean"), lon=("lon", "mean"),
                                    n_offices=("lat", "size")).reset_index()
    g["lat"] = g["lat"].round(4)
    g["lon"] = g["lon"].round(4)
    g = g.sort_values(["ci", "cj"]).reset_index(drop=True)
    g.insert(0, "point_id", [f"P{i:03d}" for i in range(len(g))])
    return g[["point_id", "lat", "lon", "n_offices"]]


def elevations(lat, lon):
    out = []
    for i in range(0, len(lat), 100):
        la = ",".join(f"{x:.4f}" for x in lat[i:i + 100])
        lo = ",".join(f"{x:.4f}" for x in lon[i:i + 100])
        r = requests.get("https://api.open-meteo.com/v1/elevation",
                         params={"latitude": la, "longitude": lo}, timeout=60)
        r.raise_for_status()
        out += r.json()["elevation"]
    return out


def nearest(pts, lat, lon):
    d = (pts["lat"] - lat) ** 2 + ((pts["lon"] - lon) * math.cos(math.radians(lat))) ** 2
    return pts.loc[d.idxmin(), "point_id"]


def main():
    d, n_all = load_offices()
    print(f"offices in region states/districts: {n_all}; valid coords: {len(d)}")
    pts = build_points(d)
    pts["elevation_m"] = elevations(pts["lat"].tolist(), pts["lon"].tolist())
    pts.to_csv(OUT, index=False)
    print(f"{len(pts)} grid points -> {OUT}")
    pil = pd.read_csv(PILOT_IN)
    pil["point_id"] = [nearest(pts, r.lat, r.lon) for r in pil.itertuples()]
    pil[["pincode", "lat", "lon", "point_id"]].to_csv(PILOT_OUT, index=False)
    print(f"pilot: {len(pil)} PINs -> {pil['point_id'].nunique()} distinct points -> {PILOT_OUT}")


if __name__ == "__main__":
    main()
