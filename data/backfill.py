"""Download Open-Meteo hourly data for every grid point and winter; resumable.

For each winter Y-(Y+1) the window is 30 Nov Y .. 16 Feb Y+1 (nights 1 Dec .. 15 Feb, plus the
night before 1 Dec for the 'previous night' feature). Two sources:
  hf   Historical Forecast API  -> forecast-side features (stand-in for the evening forecast)
  era5 Archive API, models=era5 -> truth for the label
Each response is cached at data/raw/openmeteo/<api>/<winter>_<batch>.json; cached files are skipped.
Tidy parquet is written to data/cache/{hf,era5}.parquet. Throttling: HTTP 429 -> sleep and retry;
a daily-limit message stops the run (rerun later to resume).

Run: uv run python data/backfill.py [--winters 2017 2018 ...] [--batch 46]
"""
import argparse
import json
import sys
import time
from pathlib import Path

import pandas as pd
import requests

HERE = Path(__file__).resolve().parent
RAWDIR = HERE / "raw" / "openmeteo"
CACHE = HERE / "cache"
POINTS = HERE / "fixtures" / "region_points.csv"
FIRST_YEAR, LAST_YEAR = 2017, 2025  # winter start years -> 2017-18 .. 2025-26
APIS = {
    "hf": ("https://historical-forecast-api.open-meteo.com/v1/forecast", None,
           ["temperature_2m", "dew_point_2m", "relative_humidity_2m", "cloud_cover",
            "cloud_cover_low", "wind_speed_10m"]),
    "era5": ("https://archive-api.open-meteo.com/v1/archive", "era5",
             ["temperature_2m", "cloud_cover", "wind_speed_10m"]),
}


def winter_name(y):
    return f"{y}-{str(y + 1)[2:]}"


def window(y):
    return f"{y}-11-30", f"{y + 1}-02-16"


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def fetch(api, y, lats, lons, path):
    url, model, hourly = APIS[api]
    start, end = window(y)
    params = {"latitude": ",".join(f"{x:.4f}" for x in lats),
              "longitude": ",".join(f"{x:.4f}" for x in lons),
              "start_date": start, "end_date": end, "hourly": ",".join(hourly),
              "timezone": "Asia/Kolkata"}
    if model:
        params["models"] = model
    waits = [60, 180, 600, 900, 900, 900, 900, 900]
    for attempt in range(len(waits) + 1):
        r = requests.get(url, params=params, timeout=300)
        if r.status_code == 200:
            js = r.json()
            js = js if isinstance(js, list) else [js]
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps({"url": r.url if len(r.url) < 400 else url + "?" + start + ".." + end
                                        + " (multi-location; full list in fixtures/region_points.csv)",
                                        "params": {k: v for k, v in params.items()
                                                   if k not in ("latitude", "longitude")},
                                        "downloaded": time.strftime("%Y-%m-%d"), "data": js}))
            return True
        reason = ""
        try:
            reason = r.json().get("reason", "")
        except Exception:
            reason = r.text[:200]
        log(f"HTTP {r.status_code}: {reason}")
        if r.status_code == 429:
            if "daily" in reason.lower():
                log("daily limit hit: stopping; rerun later to resume")
                return False
            if attempt < len(waits):
                log(f"sleeping {waits[attempt]} s then retrying")
                time.sleep(waits[attempt])
                continue
        return False
    return False


def build_parquet(api, years, pts):
    _, _, hourly = APIS[api]
    frames = []
    for y in years:
        for f in sorted((RAWDIR / api).glob(f"{winter_name(y)}_*.json")):
            b = int(f.stem.split("_")[1])
            js = json.loads(f.read_text())["data"]
            ids = pts["point_id"].tolist()[b * BATCH:(b + 1) * BATCH]
            assert len(ids) == len(js), (f, len(ids), len(js))
            for pid, o in zip(ids, js):
                h = o["hourly"]
                df = pd.DataFrame({k: h[k] for k in ["time"] + hourly})
                df.insert(0, "point_id", pid)
                df.insert(1, "winter", winter_name(y))
                frames.append(df)
    if not frames:
        return None
    df = pd.concat(frames, ignore_index=True)
    df["time"] = pd.to_datetime(df["time"])
    out = CACHE / f"{api}.parquet"
    CACHE.mkdir(exist_ok=True)
    df.to_parquet(out, index=False)
    return out, len(df)


BATCH = 46


def main():
    global BATCH
    ap = argparse.ArgumentParser()
    ap.add_argument("--winters", type=int, nargs="*", default=list(range(FIRST_YEAR, LAST_YEAR + 1)),
                    help="winter start years")
    ap.add_argument("--batch", type=int, default=46)
    a = ap.parse_args()
    BATCH = a.batch
    pts = pd.read_csv(POINTS)
    nb = -(-len(pts) // BATCH)
    ok = True
    for y in a.winters:
        for api in ("hf", "era5"):
            for b in range(nb):
                path = RAWDIR / api / f"{winter_name(y)}_{b}.json"
                if path.exists():
                    continue
                sub = pts.iloc[b * BATCH:(b + 1) * BATCH]
                log(f"fetching {api} {winter_name(y)} batch {b} ({len(sub)} points)")
                if not fetch(api, y, sub["lat"].tolist(), sub["lon"].tolist(), path):
                    ok = False
                    break
                time.sleep(2)
            if not ok:
                break
        if not ok:
            break
    for api in APIS:
        r = build_parquet(api, a.winters, pts)
        log(f"parquet {api}: {r}")
    if not ok:
        log("INCOMPLETE: some files not downloaded")
        sys.exit(2)
    log("done")


if __name__ == "__main__":
    main()
