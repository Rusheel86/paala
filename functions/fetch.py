"""Fetch tonight's Open-Meteo forecast for every pilot PIN centroid (one multi-location request)."""
import json
import time
import urllib.parse
import urllib.request

import paala_common as pc

URL = "https://api.open-meteo.com/v1/forecast"


def fetch_forecast(pins=None, retries=3, past_days=1):
    pins = pins or pc.load_pins()
    q = urllib.parse.urlencode({
        "latitude": ",".join(str(p["lat"]) for p in pins), "longitude": ",".join(str(p["lon"]) for p in pins),
        "hourly": ",".join(pc.HOURLY_VARS), "timezone": "Asia/Kolkata", "past_days": past_days, "forecast_days": 3})
    err = None
    for i in range(retries):
        try:
            req = urllib.request.Request(f"{URL}?{q}", headers={"User-Agent": "paala-hackathon/1.0"})
            with urllib.request.urlopen(req, timeout=60) as r:
                data = json.loads(r.read())
            data = data if isinstance(data, list) else [data]
            if len(data) != len(pins):
                raise ValueError(f"expected {len(pins)} locations, got {len(data)}")
            return {p["pincode"]: d["hourly"] for p, d in zip(pins, data)}
        except Exception as e:  # noqa: BLE001
            err = e
            time.sleep(2 * (i + 1))
    raise RuntimeError(f"Open-Meteo fetch failed: {err}")


def handler(event, context=None):
    night = (event or {}).get("night") or pc.current_night()
    old = pc.s3_get_json(f"forecasts/{night}.json")
    if old and old.get("source") == "replay":   # a replayed past night keeps its archived forecast
        return {"night": night, "pins": len(old["locations"]), "source": "replay"}
    locs = fetch_forecast()
    pc.s3_put_json(f"forecasts/{night}.json", {"night": night, "source": "live",
                                               "fetched_at": pc.now_ist().isoformat(timespec="seconds"),
                                               "locations": locs})
    return {"night": night, "pins": len(locs), "source": "live"}
