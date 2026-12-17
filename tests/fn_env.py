"""Shared fixtures for the functions tests: moto tables + bucket, CALL_MODE=simulator, functions/ on sys.path."""
import sys
from pathlib import Path

import pytest
from moto import mock_aws

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT / "functions", ROOT / "scripts"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import aws_local  # noqa: E402


@pytest.fixture
def aws():
    aws_local.set_env("simulator")
    with mock_aws():
        aws_local.create_resources()
        yield


def mk_hourly(night, tmin=2.0, cloud=0, wind=3.0, tmin_prev=None):
    """A synthetic Open-Meteo hourly dict for `night` and the night before (clear, calm, cold by default)."""
    from datetime import date, timedelta
    d = date.fromisoformat(night)
    t, cols = [], {k: [] for k in ("temperature_2m", "dew_point_2m", "relative_humidity_2m", "cloud_cover",
                                   "cloud_cover_low", "wind_speed_10m")}
    start = d - timedelta(days=1)
    for i in range(24 * 3):
        ts = f"{(start + timedelta(days=i // 24)).isoformat()}T{i % 24:02d}:00"
        day = (start + timedelta(days=i // 24)) == d - timedelta(days=1)
        low = (tmin_prev if (tmin_prev is not None and day) else tmin)
        h = i % 24
        t.append(ts)
        cols["temperature_2m"].append(low + (8 if 10 <= h <= 16 else 3 if h >= 18 else 1))
        cols["temperature_2m"][-1] = low if h == 5 else cols["temperature_2m"][-1]
        cols["dew_point_2m"].append(low - 2)
        cols["relative_humidity_2m"].append(70)
        cols["cloud_cover"].append(cloud)
        cols["cloud_cover_low"].append(cloud // 2)
        cols["wind_speed_10m"].append(wind)
    return {"time": t, **cols}


def add_farmer(phone, pincode="335001", crop="mustard", simulated=False):
    import answer
    r = answer.handler({"action": "signup", "phone": phone, "pincode": pincode,
                        "crop": {"mustard": "1", "potato": "2", "chickpea": "3", "vegetables": "4"}[crop],
                        "simulated": simulated})
    assert r["status"] == "ok", r
    return r["farmer_id"]


def set_risk(night, p_model, pincode="335001", shift=0.0, p_final=None):
    import paala_common as pc
    pc.table("risk").put_item(Item=pc.dec(dict(pincode=pincode, night=night, p_model=p_model,
                                               p_final=p_model if p_final is None else p_final, shift=shift,
                                               features={}, model_version="test")))
