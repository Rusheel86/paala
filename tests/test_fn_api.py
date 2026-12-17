import json

from tests.fn_env import aws, set_risk  # noqa: F401
import api
import paala_common as pc
import record


def ev(method, path, body=None, q=None):
    return {"requestContext": {"http": {"method": method}}, "rawPath": path,
            "body": json.dumps(body) if body is not None else None, "queryStringParameters": q}


def test_dashboard_404_then_200(aws):
    r = api.handler(ev("GET", "/dashboard"))
    assert r["statusCode"] == 404 and r["headers"]["Access-Control-Allow-Origin"] == "*"
    record.handler({"night": "2026-12-20"})
    r = api.handler(ev("GET", "/dashboard"))
    d = json.loads(r["body"])
    assert r["statusCode"] == 200 and d["night"] == "2026-12-20" and d["district"] == "Sri Ganganagar"
    assert set(d) >= {"generated_at", "simulated", "model_version", "totals", "pins", "history", "reliability",
                      "recent_answers"}


def test_options_and_unknown(aws):
    assert api.handler(ev("OPTIONS", "/dashboard"))["statusCode"] == 204
    assert api.handler(ev("GET", "/nope"))["statusCode"] == 404
    assert api.handler({**ev("POST", "/sim/signup"), "body": "{bad"})["statusCode"] == 400


def test_sim_round_trip(aws):
    r = api.handler(ev("POST", "/sim/signup", {"phone": "9876543210", "pincode": "335001", "crop_key": "potato"}))
    assert r["statusCode"] == 200
    assert api.handler(ev("POST", "/sim/signup", {"phone": "9876543210", "pincode": "999999", "crop": "1"}))["statusCode"] == 400
    assert api.handler(ev("POST", "/sim/signup", {"pincode": "335001", "crop": "1"}))["statusCode"] == 400
    fid = pc.farmer_id("9876543210")
    assert pc.scan_all("farmers")[0]["simulated"] is True
    n = "2026-12-20"
    pc.put_call(fid, n, "alert", "ringing", "simulator", True)
    pc.put_call(fid, n, "feedback", "ringing", "simulator", True)
    inbox = json.loads(api.handler(ev("GET", "/sim/inbox", q={"phone": "9876543210"}))["body"])["calls"]
    assert {c["message_id"] for c in inbox} == {"alert", "feedback"} and all(c["status"] == "ringing" for c in inbox)
    inbox = json.loads(api.handler(ev("GET", "/sim/inbox", q={"phone": "9876543210"}))["body"])["calls"]
    assert [c["message_id"] for c in inbox] == ["feedback"]      # alert rang once
    assert api.handler(ev("POST", "/sim/answer", {"phone": "9876543210", "answer": 7, "night": n}))["statusCode"] == 400
    assert api.handler(ev("POST", "/sim/answer", {"phone": "9876543210", "answer": 1}))["statusCode"] == 200
    inbox = json.loads(api.handler(ev("GET", "/sim/inbox", q={"phone": "9876543210"}))["body"])["calls"]
    assert inbox == []
    fb = pc.scan_all("feedback")
    assert fb[0]["answer"] == 1 and fb[0]["was_called"] and fb[0]["simulated"]


def test_sim_routes_off_in_connect_mode(aws, monkeypatch):
    monkeypatch.setenv("CALL_MODE", "connect")
    assert api.handler(ev("GET", "/sim/inbox", q={"phone": "9876543210"}))["statusCode"] == 404
