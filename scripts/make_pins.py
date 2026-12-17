"""Generate functions/pins.json (pilot PIN list) from the fixture CSVs. Re-run if the fixtures change."""
import json
from pathlib import Path

import pandas as pd

R = Path(__file__).resolve().parents[1]
p = pd.read_csv(R / "data/fixtures/pincodes_sri_ganganagar.csv", dtype={"pincode": str})
pp = pd.read_csv(R / "data/fixtures/pilot_points.csv", dtype={"pincode": str})[["pincode", "point_id"]]
r = pd.read_csv(R / "data/fixtures/region_points.csv")[["point_id", "elevation_m"]]
p = p.merge(pp, on="pincode").merge(r, on="point_id")
out = [dict(pincode=x.pincode, lat=round(x.lat, 5), lon=round(x.lon, 5), point_id=x.point_id,
            elevation_m=float(x.elevation_m)) for x in p.itertuples()]
(R / "functions" / "pins.json").write_text(json.dumps(out, indent=0))
print(len(out), "pins")
