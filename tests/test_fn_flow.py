"""Sign-up -> nightly chain -> feedback answer -> recalibrate moves the PIN shift the right way."""
import json

from tests.fn_env import aws, add_farmer, set_risk, mk_hourly  # noqa: F401
import answer
import call
import fetch
import morning
import paala_common as pc
import recalibrate
import record
import score
import select_calls

N1, N2 = "2026-12-20", "2026-12-21"


def put_forecast(night, tmin):
    pins = pc.load_pins()
    pc.s3_put_json(f"forecasts/{night}.json", {"night": night, "source": "test",
                                               "locations": {p["pincode"]: mk_hourly(night, tmin=tmin, tmin_prev=tmin)
                                                             for p in pins}})


def test_signup_validation(aws):
    ok = answer.handler({"action": "signup", "phone": "+919876543210", "pincode": "335001", "crop": "2"})
    assert ok["status"] == "ok" and ok["crop"] == "potato"
    assert answer.handler({"action": "signup", "phone": "9876543210", "pincode": "110001", "crop": "1"})["status"] == "invalid_pin"
    assert answer.handler({"action": "signup", "phone": "9876543210", "pincode": "335001", "crop": "5"})["status"] == "invalid_key"
    f = pc.scan_all("farmers")
    assert len(f) == 1 and f[0]["pincode"] == "335001" and f[0]["crop"] == "potato"


def test_connect_event_shape(aws):
    ev = {"Details": {"ContactData": {"CustomerEndpoint": {"Address": "+919876543210"}},
                      "Parameters": {"action": "signup", "pincode": "335002", "crop": "4"}}}
    r = answer.handler(ev)
    assert r["status"] == "ok" and all(isinstance(v, str) for v in r.values())
    fb = answer.handler({"Details": {"ContactData": {"CustomerEndpoint": {"Address": "+919876543210"}},
                                     "Parameters": {"action": "feedback", "answer": "3", "night": N1}}})
    assert fb["status"] == "invalid_key"


def test_nightly_chain_and_feedback_loop(aws):
    fids = [add_farmer(f"98765432{i:02d}", crop="potato", simulated=True) for i in range(5)]
    put_forecast(N1, tmin=1.0)
    out = score.handler({"night": N1})
    assert out["scored"] == 28 and not out["skipped"]
    risk = pc.table("risk").get_item(Key={"pincode": "335001", "night": N1})["Item"]
    assert float(risk["p_final"]) >= 0.2          # cold clear night
    sel = select_calls.handler({"night": N1})
    assert len(sel) == 5
    assert [call.handler(s)["status"] for s in sel] == ["placed"] * 5
    assert [call.handler(s)["status"] for s in sel] == ["already_called"] * 5
    d = record.handler({"night": N1})
    assert d["placed"] == 5
    dash = pc.s3_get_json("dashboard/latest.json")
    assert dash["totals"]["called_tonight"] == 5 and dash["simulated"] is True and len(dash["pins"]) == 28
    assert "phone" not in json.dumps(dash)
    h = dash["history"][-1]
    assert h["night"] == N1 and len(h["pins"]) == 28 and sum(p["called"] for p in h["pins"]) == 5
    assert set(h["pins"][0]) == {"pincode", "p_model", "p_final", "shift", "called", "answers_yes", "answers_no"}

    # morning: all 5 were called -> all 5 get the feedback call
    m = morning.handler({"night": N1})
    assert len(m) == 5 and {x["message_id"] for x in m} == {"feedback"}
    assert [call.handler(x)["status"] for x in m] == ["placed"] * 5

    # everyone says "no frost" although P was high -> negative shift
    for i in range(5):
        assert answer.handler({"action": "feedback", "phone": f"98765432{i:02d}", "answer": "2", "night": N1})["status"] == "ok"
    fbs = pc.scan_all("feedback")
    assert len(fbs) == 5 and all(f["was_called"] and f["answer"] == 2 for f in fbs)
    recalibrate.handler({"night": N2})
    cal = pc.s3_get_json("model/calibration.json")
    assert cal["pins"]["335001"] < -0.3

    put_forecast(N2, tmin=1.0)
    score.handler({"night": N2})
    r2 = pc.table("risk").get_item(Key={"pincode": "335001", "night": N2})["Item"]
    assert float(r2["p_final"]) < float(r2["p_model"])
    assert float(r2["shift"]) == cal["pins"]["335001"]
    # an untouched PIN keeps shift 0
    r_other = pc.table("risk").get_item(Key={"pincode": "335002", "night": N2})["Item"]
    assert float(r_other["shift"]) == 0


def test_yes_answers_push_shift_up(aws):
    add_farmer("9876543210", simulated=True)
    for n in ("2026-12-10", "2026-12-11", "2026-12-12"):
        set_risk(n, 0.15)
        answer.handler({"action": "feedback", "phone": "9876543210", "answer": "1", "night": n})
    recalibrate.handler({})
    assert pc.s3_get_json("model/calibration.json")["pins"]["335001"] > 0.3


def test_fetch_uses_one_multilocation_request(aws, monkeypatch):
    calls = []
    pins = pc.load_pins()

    class R:
        def __enter__(self): return self
        def __exit__(self, *a): pass
        def read(self): return json.dumps([{"hourly": mk_hourly(N1)} for _ in pins]).encode()

    def fake(req, timeout=0):
        calls.append(req.full_url)
        return R()
    monkeypatch.setattr(fetch.urllib.request, "urlopen", fake)
    assert fetch.handler({"night": N1})["pins"] == 28
    assert len(calls) == 1 and "past_days=1" in calls[0] and "Asia%2FKolkata" in calls[0]
    assert calls[0].startswith("https://api.open-meteo.com/v1/forecast")
    assert set(pc.s3_get_json(f"forecasts/{N1}.json")["locations"]) == {p["pincode"] for p in pins}


def test_current_night():
    from datetime import datetime
    assert pc.current_night(datetime(2026, 12, 20, 17, 30, tzinfo=pc.IST)) == "2026-12-20"
    assert pc.current_night(datetime(2026, 12, 21, 8, 0, tzinfo=pc.IST)) == "2026-12-20"
