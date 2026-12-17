#!/usr/bin/env python3
"""Build a PIN-code -> lat/lon table for one district from the India Post directory.

Usage:  python data/pincodes.py --district "Sri Ganganagar"

Source (GitHub mirror of the data.gov.in "All India Pincode directory ... Latitude and
longitude" resource): https://github.com/dropdevrahul/pincodes-india  (pincode.csv).
Raw file is cached at data/raw/pincode_directory.csv (gitignored) and treated as data only.

Method: keep rows of the district/state, drop coordinates outside the district bbox,
PIN centroid = mean of valid post-office coords. If <70% of PINs have a valid centroid
(or any PIN has none), fallback = mean of valid PIN centroids in the same taluk (column
absent in this mirror) else the district centroid, snapped to a 0.1 degree grid cell centre.
"""
import argparse, csv, re, sys, urllib.request
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw" / "pincode_directory.csv"
URL = "https://raw.githubusercontent.com/dropdevrahul/pincodes-india/master/pincode.csv"
OUT = HERE / "fixtures" / "pincodes_sri_ganganagar.csv"
# Bbox per Wikipedia (28.4-30.6N, 72.2-75.3E); east edge cut to 74.5 because Hanumangarh
# (east of ~74.5E) was split off in 1994.
BBOX = dict(lat=(28.4, 30.6), lon=(72.2, 74.5))
MIN_VALID = 0.70
GRID = 0.1


def norm(s):
    s = re.sub(r"[^a-z]", "", (s or "").lower())
    return re.sub(r"^(sri|shri)", "", s)


def grid_points(bbox=BBOX, step=GRID):
    """0.1 degree grid cell centres over the bbox."""
    (a, b), (c, d) = bbox["lat"], bbox["lon"]
    return [(round(a + step * (i + .5), 4), round(c + step * (j + .5), 4))
            for i in range(int((b - a) / step)) for j in range(int((d - c) / step))]


def snap(lat, lon, step=GRID):
    return (round((int(lat / step) + .5) * step, 4), round((int(lon / step) + .5) * step, 4))


def valid(lat, lon):
    return BBOX["lat"][0] <= lat <= BBOX["lat"][1] and BBOX["lon"][0] <= lon <= BBOX["lon"][1]


def fnum(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--district", default="Sri Ganganagar")
    ap.add_argument("--state", default="Rajasthan")
    ap.add_argument("--raw", default=str(RAW))
    ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args()
    raw = Path(a.raw)
    if not raw.exists():
        raw.parent.mkdir(parents=True, exist_ok=True)
        print("downloading", URL)
        urllib.request.urlretrieve(URL, raw)
    want = norm(a.district)
    rows = []
    with open(raw, encoding="utf-8", errors="replace", newline="") as f:
        for r in csv.DictReader(f):
            r = {k.lower(): v for k, v in r.items()}
            dist = r.get("district") or r.get("districtname")
            if norm(r.get("statename")) == norm(a.state) and norm(dist) == want:
                rows.append(r)
    pins = defaultdict(list)
    for r in rows:
        pins[r["pincode"].strip()].append(r)
    cent, nofc, taluk_of = {}, {}, {}
    for p, rs in pins.items():
        pts = [(fnum(r.get("latitude")), fnum(r.get("longitude"))) for r in rs]
        pts = [t for t in pts if None not in t and valid(*t)]
        nofc[p] = len(rs)
        taluk_of[p] = next((r.get("taluk", "") for r in rs if r.get("taluk")), "")
        if pts:
            cent[p] = (sum(t[0] for t in pts) / len(pts), sum(t[1] for t in pts) / len(pts))
    n, nv = len(pins), len(cent)
    print(f"{a.district}: {len(rows)} offices, {n} PINs, {nv} with valid coords ({nv/max(n,1):.0%})")
    if not n:
        sys.exit("no rows matched; check --district/--state")
    dcent = (sum(c[0] for c in cent.values()) / nv, sum(c[1] for c in cent.values()) / nv) if nv else (
        sum(BBOX['lat']) / 2, sum(BBOX['lon']) / 2)
    use_fb = nv / n < MIN_VALID
    out = []
    for p in sorted(pins):
        if p in cent and not use_fb:
            lat, lon = cent[p]; src = "centroid"
        else:
            same = [cent[q] for q in cent if taluk_of[q] and taluk_of[q] == taluk_of[p]]
            base = (sum(c[0] for c in same) / len(same), sum(c[1] for c in same) / len(same)) if same else dcent
            lat, lon = snap(*base) if use_fb or p not in cent else (lat, lon); src = "fallback"
        out.append([p, f"{lat:.5f}", f"{lon:.5f}", nofc[p], src, taluk_of[p]])
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    with open(a.out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["pincode", "lat", "lon", "n_offices", "coord_source", "taluk"])
        w.writerows(out)
    print(f"wrote {a.out} ({len(out)} rows, fallback_used={use_fb or nv < n})")


if __name__ == "__main__":
    main()
