"""HTTP API: GET /dashboard, and (CALL_MODE=simulator) POST /sim/signup, POST /sim/answer, GET /sim/inbox?phone=."""
import json

import answer
import paala_common as pc
import record
from boto3.dynamodb.conditions import Key

SIM = {"/sim/signup", "/sim/answer", "/sim/inbox"}


def _inbox(phone):
    fid = pc.farmer_id(phone)
    items = pc.clean(pc.table("calls").query(KeyConditionExpression=Key("farmer_id").eq(fid))["Items"])
    ring = [dict(night=c["night"], message_id=c["message_id"], status="ringing", created_at=c["created_at"])
            for c in sorted(items, key=lambda c: c["sk"]) if c["status"] == "ringing"]
    for c in ring:   # an alert is only played, never answered: it rings once, then is marked answered
        if c["message_id"] == "alert":
            pc.update_call(fid, f"{c['night']}#alert", status="answered")
    return ring


def _feedback_night(phone):
    items = pc.clean(pc.table("calls").query(KeyConditionExpression=Key("farmer_id").eq(pc.farmer_id(phone)))["Items"])
    ring = sorted(c["night"] for c in items if c["message_id"] == "feedback" and c["status"] == "ringing")
    return ring[-1] if ring else None


def handler(event, context=None):
    http = event.get("requestContext", {}).get("http", {})
    method, path = http.get("method", event.get("httpMethod", "GET")), event.get("rawPath", event.get("path", "/"))
    if method == "OPTIONS":
        return {"statusCode": 204, "headers": pc.CORS, "body": ""}
    try:
        body = json.loads(event["body"]) if event.get("body") else {}
    except ValueError:
        return pc.response(400, {"error": "bad json"})
    q = event.get("queryStringParameters") or {}

    if method == "GET" and path == "/dashboard":
        d = pc.s3_get_json("dashboard/latest.json")
        return pc.response(200, d) if d else pc.response(404, {"error": "no dashboard yet"})
    if path in SIM and pc.env("CALL_MODE", "simulator") == "simulator":
        phone = q.get("phone") if path == "/sim/inbox" else body.get("phone")
        if not phone or len([c for c in str(phone) if c.isdigit()]) < 10:
            return pc.response(400, {"error": "phone required"})
        if path == "/sim/inbox" and method == "GET":
            return pc.response(200, {"calls": _inbox(phone)})
        if method == "POST" and path == "/sim/signup":
            r = answer.signup(dict(body, simulated=True))
            return pc.response(200 if r["status"] == "ok" else 400, r)
        if method == "POST" and path == "/sim/answer":
            night = body.get("night") or _feedback_night(phone)   # default: the ringing feedback call
            r = answer.feedback(dict(body, simulated=True, **({"night": night} if night else {})))
            if r["status"] == "ok":   # show the answer on the dashboard now; the forecast shift is refitted nightly
                pc.s3_put_json("dashboard/latest.json", record.build_dashboard(pc.current_night())[0])
            return pc.response(200 if r["status"] == "ok" else 400, r)
    return pc.response(404, {"error": "not found"})
