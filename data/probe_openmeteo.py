"""Probe Open-Meteo APIs for Sri Ganganagar (29.9N, 73.9E). Check only, no modelling.
Usage: python data/probe_openmeteo.py  (prints results; URLs printed as used)."""
import json, time, urllib.request, urllib.parse, urllib.error

LAT, LON = 29.9, 73.9
HF = "https://historical-forecast-api.open-meteo.com/v1/forecast"
AR = "https://archive-api.open-meteo.com/v1/archive"
EL = "https://api.open-meteo.com/v1/elevation"

def get(base, **p):
    url = base + "?" + urllib.parse.urlencode(p, safe=",")
    for i in range(6):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                return url, json.load(r)
        except urllib.error.HTTPError as e:
            body = e.read().decode()[:300]
            if e.code == 429:
                time.sleep(20 * (i + 1)); continue
            return url, {"error": True, "status": e.code, "reason": body}
        except (TimeoutError, urllib.error.URLError):
            time.sleep(5)
    return url, {"error": True, "reason": "429 persistent"}

def cov(d, key):
    """(n_total, n_nonnull, first_nonnull_time, last_nonnull_time)"""
    t = d["time"]; v = d[key]
    ix = [i for i, x in enumerate(v) if x is not None]
    return len(v), len(ix), (t[ix[0]] if ix else None), (t[ix[-1]] if ix else None)

def probe(base, label, start, end, hourly=None, daily=None, **extra):
    p = dict(latitude=LAT, longitude=LON, start_date=start, end_date=end, timezone="Asia/Kolkata", **extra)
    if hourly: p["hourly"] = ",".join(hourly)
    if daily: p["daily"] = ",".join(daily)
    url, j = get(base, **p)
    print(f"\n## {label}\nURL: {url}")
    if j.get("error"):
        print("  ERROR:", j.get("status"), j.get("reason")); return j
    for blk, names in (("hourly", hourly), ("daily", daily)):
        for n in names or []:
            if n in j.get(blk, {}):
                print(f"  {blk}.{n}: total={cov(j[blk], n)[0]} nonnull={cov(j[blk], n)[1]} first={cov(j[blk], n)[2]} last={cov(j[blk], n)[3]}")
            else:
                print(f"  {blk}.{n}: ABSENT")
    return j

HH = ["temperature_2m","dew_point_2m","relative_humidity_2m","cloud_cover","cloud_cover_low","wind_speed_10m",
      "surface_temperature","soil_temperature_0cm","soil_temperature_0_to_7cm","shortwave_radiation","et0_fao_evapotranspiration",
      "surface_pressure","precipitation","visibility","skin_temperature","soil_moisture_0_to_1cm","temperature_80m",
      "wind_gusts_10m","vapour_pressure_deficit","terrestrial_radiation" ]
DD = ["temperature_2m_min","temperature_2m_max","et0_fao_evapotranspiration","shortwave_radiation_sum"]


def quiet_cov(base, label, start, end, hourly=None, daily=None, **extra):
    """Compact: one line per variable."""
    p = dict(latitude=LAT, longitude=LON, start_date=start, end_date=end, timezone="Asia/Kolkata", **extra)
    if hourly: p["hourly"] = ",".join(hourly)
    if daily: p["daily"] = ",".join(daily)
    url, j = get(base, **p)
    print(f"\n## {label}\nURL: {url}")
    if j.get("error"):
        print("  ERROR:", j.get("status"), j.get("reason")); return j
    for blk, names in (("hourly", hourly), ("daily", daily)):
        for n in names or []:
            if n not in j.get(blk, {}): print(f"  {blk}.{n}: ABSENT"); continue
            tot, nn, a, b = cov(j[blk], n)
            print(f"  {blk}.{n}: {nn}/{tot} nonnull, first={a} last={b}")
    return j

KEY = ["temperature_2m","dew_point_2m","cloud_cover","cloud_cover_low","wind_speed_10m","surface_temperature","skin_temperature",
       "soil_temperature_0cm","soil_temperature_0_to_7cm","shortwave_radiation","et0_fao_evapotranspiration","relative_humidity_2m"]
WINTERS = [(y, f"{y}-11-01", f"{y+1}-02-28") for y in range(2021, 2026)]

def night_counts(times, vals, d0, d1):
    """Per night (18:00 D -> 08:00 D+1, IST) min of vals; returns list of (date, min). Nights with any null skipped & counted."""
    by = {}
    for t, v in zip(times, vals):
        date, hh = t[:10], int(t[11:13])
        if hh >= 18: key = date
        elif hh <= 8:
            from datetime import date as D, timedelta
            key = str(D.fromisoformat(date) - timedelta(days=1))
        else: continue
        by.setdefault(key, []).append(v)
    out, skipped = [], 0
    for k in sorted(by):
        if not (d0 <= k <= d1): continue
        if any(x is None for x in by[k]) or len(by[k]) < 15: skipped += 1; continue
        out.append((k, min(by[k])))
    return out, skipped

def cnt(xs, thr): return sum(1 for _, m in xs if m <= thr)

def section45():
    print("\n### 4. Multi-location HF request (3 points)")
    url, j = get(HF, latitude="29.9,28.0,30.5", longitude="73.9,73.0,74.5", start_date="2023-12-01", end_date="2023-12-02",
                 hourly="temperature_2m", timezone="Asia/Kolkata")
    print("URL:", url, "| type:", type(j).__name__, "| n:", len(j) if isinstance(j, list) else "n/a")
    if isinstance(j, list): print("  lats/lons:", [(x["latitude"], x["longitude"], x.get("elevation")) for x in j], "n hours each:", [len(x["hourly"]["time"]) for x in j])
    print("\n### 4b. Archive multi-location (era5, 3 points)")
    url, j = get(AR, latitude="29.9,28.0,30.5", longitude="73.9,73.0,74.5", start_date="2023-12-01", end_date="2023-12-02",
                 hourly="temperature_2m", models="era5", timezone="Asia/Kolkata")
    print("URL:", url, "| n:", len(j) if isinstance(j, list) else j)
    print("\n### 4c. 429 body sample / over-limit test skipped; docs page grep")
    try:
        with urllib.request.urlopen("https://open-meteo.com/en/pricing", timeout=30) as r:
            txt = r.read().decode("utf8", "ignore")
        import re
        for m in re.finditer(r"[^.<>]{0,80}(per minute|per hour|per day|non-commercial)[^.<>]{0,80}", txt): print("  doc:", m.group(0).strip()[:200])
    except Exception as e: print("  pricing page fetch failed:", e)

    print("\n### 5. Frost-night counts (nights 18:00-08:00 IST; nights fully present only)")
    for y in range(2021, 2026):
        d0, d1 = f"{y}-11-01", f"{y+1}-02-28"
        e = "2026-03-01" if y+1 == 2026 else f"{y+1}-03-01"
        e = f"{y+1}-02-29" if False else f"{y+1}-03-01"
        e1 = "2024-02-29" if y == 2023 else d1
        print(f"\n-- winter {y}-{y+1}  nights {d0}..{d1}")
        url, a = get(AR, latitude=LAT, longitude=LON, start_date=d0, end_date=e, models="era5", timezone="Asia/Kolkata",
                     hourly="temperature_2m,soil_temperature_0_to_7cm", daily="temperature_2m_min")
        print("ERA5 URL:", url)
        if not a.get("error"):
            dm = [(t, v) for t, v in zip(a["daily"]["time"], a["daily"]["temperature_2m_min"]) if d0 <= t <= d1 and v is not None]
            print(f"  ERA5 daily tmin days={len(dm)}: <=2C: {cnt(dm,2)}, <=0C: {cnt(dm,0)}, overall min {min(v for _,v in dm):.1f}")
            n2, sk = night_counts(a["hourly"]["time"], a["hourly"]["temperature_2m"], d0, d1)
            print(f"  ERA5 night hourly t2m: nights={len(n2)} (skipped {sk}) <=2: {cnt(n2,2)} <=0: {cnt(n2,0)}")
            n3, sk = night_counts(a["hourly"]["time"], a["hourly"]["soil_temperature_0_to_7cm"], d0, d1)
            print(f"  ERA5 night soil_0_7cm: nights={len(n3)} <=2: {cnt(n3,2)} <=0: {cnt(n3,0)} min {min(m for _,m in n3):.1f}")
        else: print("  ERA5 ERROR", a)
        url, f = get(HF, latitude=LAT, longitude=LON, start_date=d0, end_date=e, timezone="Asia/Kolkata",
                     hourly="temperature_2m,surface_temperature,soil_temperature_0cm", daily="temperature_2m_min")
        print("FORECAST URL:", url)
        if not f.get("error"):
            dm = [(t, v) for t, v in zip(f["daily"]["time"], f["daily"]["temperature_2m_min"]) if d0 <= t <= d1 and v is not None]
            print(f"  HF daily tmin days={len(dm)}: <=2C: {cnt(dm,2)}, <=0C: {cnt(dm,0)}, overall min {min(v for _,v in dm):.1f}")
            for var in ["temperature_2m","surface_temperature","soil_temperature_0cm"]:
                nn, sk = night_counts(f["hourly"]["time"], f["hourly"][var], d0, d1)
                if nn: print(f"  HF night {var}: nights={len(nn)} (skipped {sk}) <=2: {cnt(nn,2)} <=0: {cnt(nn,0)} min {min(m for _,m in nn):.1f}")
                else: print(f"  HF night {var}: no complete nights")
        else: print("  HF ERROR", f)



def section123():
    print("### 3. Elevation, multi-coordinate")
    print(get(EL, latitude="29.9,28.0,30.5", longitude="73.9,73.0,74.5"))
    print("\n### 1a. HF earliest data, one request per year, key variables")
    for y in range(2016, 2027):
        quiet_cov(HF, f"HF year {y}", f"{y}-01-01", f"{y}-12-31" if y < 2026 else "2026-12-16",
                  hourly=["temperature_2m","dew_point_2m","cloud_cover_low","surface_temperature","soil_temperature_0cm","soil_temperature_0_to_7cm"])
    print("\n### 1b. HF per winter Nov-Feb (default models)")
    for y, a, b in WINTERS:
        e = min(b, "2026-12-16")
        quiet_cov(HF, f"HF winter {y}-{y+1}", a, e, hourly=KEY, daily=["temperature_2m_min"])
    print("\n### 1c. HF with explicit models")
    for m in ["best_match","ecmwf_ifs025","gfs_seamless","icon_seamless"]:
        quiet_cov(HF, f"HF winter 2023-24 models={m}", "2023-11-01","2024-02-29", hourly=["temperature_2m","surface_temperature","soil_temperature_0cm","dew_point_2m","cloud_cover_low"], models=m)
    print("\n### 2. Archive (reanalysis)")
    for m in ["era5","era5_land","era5_seamless","ecmwf_ifs"]:
        quiet_cov(AR, f"Archive models={m} winter 2023-24", "2023-11-01","2024-02-29", hourly=KEY, daily=["temperature_2m_min"], models=m)
    for m in ["era5","era5_land"]:
        quiet_cov(AR, f"Archive models={m} recent tail", "2026-10-01","2026-12-16", hourly=["temperature_2m","soil_temperature_0_to_7cm","dew_point_2m","cloud_cover"], daily=["temperature_2m_min"], models=m)
        quiet_cov(AR, f"Archive models={m} full start", "1940-01-01","1940-01-10", hourly=["temperature_2m"], models=m)


if __name__ == "__main__":
    import sys
    if "--sec123" in sys.argv: section123()
    if "--sec45" in sys.argv or len(sys.argv) == 1: section45()
