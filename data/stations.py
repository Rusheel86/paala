"""NOAA GSOD station check of the gridded (ERA5) minimum temperature.

Downloads GSOD yearly station files
  https://www.ncei.noaa.gov/data/global-summary-of-the-day/access/<YEAR>/<STATIONID>.csv
for candidate stations in the region, converts MIN (deg F, 9999.9 = missing) to deg C and compares it with
the ERA5 minimum 2 m temperature at the nearest grid point. GSOD days are UTC days, so ERA5 is aggregated over
the same window (hourly values from 06:00 IST of the date to 05:00 IST of the next day) for a like-for-like
comparison. Station selection: >=85% of days 1 Dec - 15 Feb present in the winters that have data, and the
nearest grid point within 60 km.

Run: uv run python data/stations.py      (needs data/cache/era5.parquet from data/backfill.py)
Output: data/cache/station_summary.json, data/cache/station_daily.parquet
"""
import json
import math
import time
from pathlib import Path

import numpy as np
import pandas as pd
import requests

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw" / "noaa" / "gsod"
CACHE = HERE / "cache"
POINTS = HERE / "fixtures" / "region_points.csv"
BASE = "https://www.ncei.noaa.gov/data/global-summary-of-the-day/access"
# (station id = USAF + WBAN from isd-history.csv, name, lat, lon)
CANDIDATES = {
    "42123099999": "Ganganagar", "42071099999": "Amritsar", "42099099999": "Ludhiana",
    "42101099999": "Patiala", "42103099999": "Ambala", "42105099999": "Chandigarh (IAFB)",
    "42131099999": "Hisar", "42137099999": "Karnal", "42165099999": "Bikaner",
    "42170099999": "Churu", "42174099999": "Pilani", "42176099999": "Rohtak", "42249099999": "Sikar",
}
YEARS = range(2017, 2027)
MIN_COVER = 0.85
MAX_KM = 60.0
THRESH = (0, 2, 4)


def km(la1, lo1, la2, lo2):
    p = math.pi / 180
    a = math.sin((la2 - la1) * p / 2) ** 2 + math.cos(la1 * p) * math.cos(la2 * p) * math.sin((lo2 - lo1) * p / 2) ** 2
    return 12742 * math.asin(math.sqrt(a))


def get_station(sid):
    frames = []
    for y in YEARS:
        f = RAW / str(y) / f"{sid}.csv"
        if not f.exists():
            r = requests.get(f"{BASE}/{y}/{sid}.csv", timeout=60)
            if r.status_code == 404:
                f.parent.mkdir(parents=True, exist_ok=True)
                f.write_text("")  # remember the miss
                continue
            r.raise_for_status()
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes(r.content)
            time.sleep(0.2)
        if f.stat().st_size == 0:
            continue
        frames.append(pd.read_csv(f, usecols=["DATE", "LATITUDE", "LONGITUDE", "MIN"]))
    if not frames:
        return None
    d = pd.concat(frames)
    d["date"] = pd.to_datetime(d["DATE"])
    d["tmin_c"] = np.where(d["MIN"] >= 9999, np.nan, (d["MIN"] - 32) * 5 / 9)
    return d[["date", "LATITUDE", "LONGITUDE", "tmin_c"]]


def winter_of(date):
    return date.year - (1 if date.month <= 2 else 0)


def main():
    pts = pd.read_csv(POINTS)
    era = pd.read_parquet(CACHE / "era5.parquet", columns=["point_id", "time", "temperature_2m"])
    # ERA5 minimum over the UTC day of date X: IST 06:00 X .. IST 05:00 X+1 (hourly stamps)
    era["date"] = (era["time"] - pd.Timedelta(hours=6)).dt.normalize()
    eday = era.groupby(["point_id", "date"])["temperature_2m"].agg(["min", "count"]).reset_index()
    eday = eday[eday["count"] == 24].rename(columns={"min": "era5_min"})
    out, daily, rows_cov = [], [], []
    for sid, name in CANDIDATES.items():
        d = get_station(sid)
        if d is None:
            rows_cov.append(dict(id=sid, name=name, used=False, reason="no GSOD data"))
            continue
        la, lo = float(d["LATITUDE"].dropna().iloc[-1]), float(d["LONGITUDE"].dropna().iloc[-1])
        dist = [km(la, lo, r.lat, r.lon) for r in pts.itertuples()]
        j = int(np.argmin(dist))
        pid, dkm = pts.loc[j, "point_id"], dist[j]
        d = d[(d["date"].dt.month.isin([12, 1, 2])) & ~((d["date"].dt.month == 2) & (d["date"].dt.day > 15))]
        d = d[d["date"] >= "2017-12-01"].copy()
        d["winter"] = d["date"].map(winter_of)
        wins = sorted(d["winter"].unique())
        cover = {}
        for w in range(2017, 2026):
            n_exp = (pd.Timestamp(w + 1, 2, 15) - pd.Timestamp(w, 12, 1)).days + 1
            cover[w] = float(d[(d["winter"] == w)]["tmin_c"].notna().sum() / n_exp)
        have = [w for w in range(2017, 2026) if cover[w] > 0]
        cov = float(np.mean([cover[w] for w in have])) if have else 0.0
        used = cov >= MIN_COVER and dkm <= MAX_KM
        rows_cov.append(dict(id=sid, name=name, lat=la, lon=lo, point_id=pid, dist_km=round(dkm, 1),
                             coverage=round(cov, 3), winters_with_data=[f"{w}-{str(w+1)[2:]}" for w in have],
                             used=used, reason="" if used else
                             ("coverage < 85%" if cov < MIN_COVER else "nearest grid point > 60 km")))
        if not used:
            continue
        m = d.merge(eday[eday["point_id"] == pid][["date", "era5_min"]], on="date", how="left")
        m["station"] = name
        m["point_id"] = pid
        daily.append(m)
    dd = pd.concat(daily, ignore_index=True)
    dd["winter_name"] = dd["winter"].map(lambda w: f"{w}-{str(w+1)[2:]}")
    dd.to_parquet(CACHE / "station_daily.parquet", index=False)
    both = dd.dropna(subset=["tmin_c", "era5_min"])
    per_station = []
    for st, g in both.groupby("station"):
        diff = g["era5_min"] - g["tmin_c"]
        per_station.append(dict(station=st, n_days=int(len(g)), bias_c=float(diff.mean()),
                                rmse_c=float(np.sqrt((diff ** 2).mean())),
                                corr=float(np.corrcoef(g["era5_min"], g["tmin_c"])[0, 1]),
                                bias_when_station_le_4=float(diff[g["tmin_c"] <= 4].mean()),
                                n_station_le_4=int((g["tmin_c"] <= 4).sum())))
    diff = both["era5_min"] - both["tmin_c"]
    pooled = dict(n_days=int(len(both)), bias_c=float(diff.mean()), rmse_c=float(np.sqrt((diff ** 2).mean())),
                  corr=float(np.corrcoef(both["era5_min"], both["tmin_c"])[0, 1]),
                  bias_when_station_le_4=float(diff[both["tmin_c"] <= 4].mean()),
                  n_station_le_4=int((both["tmin_c"] <= 4).sum()))
    counts = []
    for (st, w), g in dd.groupby(["station", "winter_name"]):
        r = dict(station=st, winter=w, days_obs=int(g["tmin_c"].notna().sum()))
        for t in THRESH:
            r[f"station_le_{t}"] = int((g["tmin_c"] <= t).sum())
            r[f"era5_le_{t}"] = int((g.dropna(subset=["tmin_c", "era5_min"])["era5_min"] <= t).sum())
        counts.append(r)
    summ = dict(downloaded=time.strftime("%Y-%m-%d"), base_url=BASE, candidates=rows_cov,
                per_station=per_station, pooled=pooled, counts=counts)
    (CACHE / "station_summary.json").write_text(json.dumps(summ, indent=1))
    print(json.dumps({"pooled": pooled}, indent=1))
    for r in rows_cov:
        print(r)
    print(pd.DataFrame(per_station).round(2).to_string())


if __name__ == "__main__":
    main()
