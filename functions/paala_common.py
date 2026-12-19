"""Shared code for the Paala Lambda handlers. Pure Python 3.12 + boto3 (no numpy / sklearn / requests)."""
import hashlib
import json
import math
import os
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

import boto3
from botocore.exceptions import ClientError

HERE = Path(__file__).resolve().parent
IST = timezone(timedelta(hours=5, minutes=30))

# ---------------------------------------------------------------- config
CROPS = {"1": "mustard", "2": "potato", "3": "chickpea", "4": "vegetables"}   # keypad -> crop
CROP_THRESHOLDS = {"mustard": 0.30, "potato": 0.20, "chickpea": 0.30, "vegetables": 0.20}
CAP_MAX_CALLS, CAP_WINDOW = 2, 7        # call if < 2 alert calls in the previous 7 nights
P_CLIP = 1e-3                           # same clip as ml/feedback.py
PRIOR_SD = 1.0
RANDOM_CHECK_SAMPLE = 0.10              # share of eligible uncalled farmers asked for a random check
BORDERLINE_P_MIN = 0.05                 # random check only if BORDERLINE_P_MIN <= P(frost last night) < crop threshold
RANDOM_CHECK_GAP_NIGHTS = 14            # at most one random check per farmer per 14 nights
HISTORY_NIGHTS = 14

FEATURES = ["fc_tmin", "fc_dpd_at_min", "fc_cloud", "fc_cloud_low", "fc_wind", "fc_rh_evening",
            "fc_tmin_prev", "doy_sin", "doy_cos", "elevation_m"]
HOURLY_VARS = ["temperature_2m", "dew_point_2m", "relative_humidity_2m", "cloud_cover", "cloud_cover_low",
               "wind_speed_10m"]

CORS = {"Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "content-type",
        "Access-Control-Allow-Methods": "GET,POST,OPTIONS"}


def env(name, default=None):
    return os.environ.get(name, default)


def table_name(key):
    return env("TABLE_" + key.upper(), key.capitalize())


def bucket():
    return env("BUCKET", "paala-data")


# ---------------------------------------------------------------- time
def now_ist():
    return datetime.now(IST)


def current_night(now=None):
    """The night in progress: 17:30 IST run -> today; 08:00 IST morning run -> yesterday."""
    now = now or now_ist()
    return (now - timedelta(hours=12)).date().isoformat()


def night_offset(night, days):
    return (date.fromisoformat(night) + timedelta(days=days)).isoformat()


# ---------------------------------------------------------------- pins
def load_pins():
    return json.loads((HERE / "pins.json").read_text())


def pin_map():
    return {p["pincode"]: p for p in load_pins()}


# ---------------------------------------------------------------- features (mirrors ml/features.py + ml/nights.py)
def _num(v):
    return v is not None and not (isinstance(v, float) and math.isnan(v))


def night_features(hourly, night, elevation_m):
    """hourly: Open-Meteo hourly dict (time as local 'YYYY-MM-DDTHH:MM', variables as lists).
    Night D = 18:00 on D .. 08:00 on D+1 (15 hourly stamps). Returns dict of FEATURES or None if the night
    is incomplete. fc_tmin_prev (previous night's forecast minimum) falls back to fc_tmin if that night is absent."""
    idx = {t: i for i, t in enumerate(hourly["time"])}

    def stamps(n):
        d1 = night_offset(n, 1)
        return ([f"{n}T{h:02d}:00" for h in range(18, 24)] + [f"{d1}T{h:02d}:00" for h in range(0, 9)])

    def rows(n):
        ts = stamps(n)
        if any(t not in idx for t in ts):
            return None
        return [idx[t] for t in ts]

    ix = rows(night)
    if ix is None:
        return None
    col = {k: [hourly[k][i] for i in ix] for k in HOURLY_VARS}
    if any(not _num(v) for k in HOURLY_VARS for v in col[k]):
        return None
    temp = col["temperature_2m"]
    imin = temp.index(min(temp))       # first hour of the minimum (pandas idxmin)
    ev = col["relative_humidity_2m"][:5]   # 18:00-22:00
    f = dict(fc_tmin=min(temp),
             fc_dpd_at_min=temp[imin] - col["dew_point_2m"][imin],
             fc_cloud=sum(col["cloud_cover"]) / 15,
             fc_cloud_low=sum(col["cloud_cover_low"]) / 15,
             fc_wind=sum(col["wind_speed_10m"]) / 15,
             fc_rh_evening=sum(ev) / 5)
    pix = rows(night_offset(night, -1))
    pt = [hourly["temperature_2m"][i] for i in pix] if pix else []
    f["fc_tmin_prev"] = min(pt) if pt and all(_num(v) for v in pt) else f["fc_tmin"]
    doy = date.fromisoformat(night).timetuple().tm_yday
    f["doy_sin"] = math.sin(2 * math.pi * doy / 365.25)
    f["doy_cos"] = math.cos(2 * math.pi * doy / 365.25)
    f["elevation_m"] = float(elevation_m)
    return f


def candidate_nights(hourly):
    """Every date D in the response that has an 18:00 stamp (for parity tests / backfills)."""
    return sorted({t[:10] for t in hourly["time"] if t[11:13] == "18"})


# ---------------------------------------------------------------- model
def sigmoid(x):
    return 1 / (1 + math.exp(-x)) if x >= 0 else math.exp(x) / (1 + math.exp(x))


def logit(p):
    p = min(max(p, P_CLIP), 1 - P_CLIP)
    return math.log(p / (1 - p))


def interp(x, xs, ys):
    """np.interp with clipping at both ends (sklearn isotonic, out_of_bounds='clip')."""
    if x <= xs[0]:
        return ys[0]
    if x >= xs[-1]:
        return ys[-1]
    lo, hi = 0, len(xs) - 1
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if xs[mid] <= x:
            lo = mid
        else:
            hi = mid
    return ys[lo] + (ys[hi] - ys[lo]) * (x - xs[lo]) / (xs[hi] - xs[lo])


def predict(model, feats):
    """Scaler -> logistic -> isotonic. Returns calibrated P(frost) before any PIN shift."""
    z = model["intercept"]
    for name, m, s, c in zip(model["features"], model["mean"], model["scale"], model["coef"]):
        z += c * (feats[name] - m) / s
    return interp(sigmoid(z), model["iso_x"], model["iso_y"])


def apply_shift(p, shift):
    if not shift:
        return p
    return sigmoid(logit(p) + shift)


def fit_shift(ps, ys, prior_sd=PRIOR_SD):
    """MAP log-odds shift, same maths as ml/feedback.fit_shift (damped Newton, Gaussian prior mean 0)."""
    pairs = [(logit(p), y) for p, y in zip(ps, ys) if _num(p) and _num(y)]
    if not pairs:
        return 0.0
    a = 0.0
    for _ in range(200):
        g = h = 0.0
        for l, y in pairs:
            s = sigmoid(l + a)
            g += y - s
            h -= s * (1 - s)
        g -= a / prior_sd ** 2
        h -= 1 / prior_sd ** 2
        step = max(-1.0, min(1.0, g / h))
        a -= step
        if abs(step) < 1e-10:
            break
    return a


# ---------------------------------------------------------------- call rule
def cap_allows(alert_nights, night, max_calls=CAP_MAX_CALLS, window=CAP_WINDOW):
    """alert_nights: nights (YYYY-MM-DD) with an alert call to this farmer. Allowed if fewer than max_calls of
    them fall in the previous `window` nights (night-window .. night-1), as in ml/callrule.py."""
    d = date.fromisoformat(night)
    n = sum(1 for x in alert_nights if 1 <= (d - date.fromisoformat(x)).days <= window)
    return n < max_calls


def should_call(p_final, crop, alert_nights, night):
    thr = CROP_THRESHOLDS.get(crop)
    return thr is not None and p_final >= thr and cap_allows(alert_nights, night)


# ---------------------------------------------------------------- ids
def normalize_phone(phone):
    s = "".join(c for c in str(phone) if c.isdigit() or c == "+")
    digits = s.lstrip("+")
    if len(digits) == 10:
        return "+91" + digits
    return "+" + digits


def farmer_id(phone):
    return hashlib.sha256(normalize_phone(phone).encode()).hexdigest()[:16]


# ---------------------------------------------------------------- AWS helpers
def region():
    return env("AWS_REGION") or env("AWS_DEFAULT_REGION") or "ap-southeast-2"


def table(key):
    return boto3.resource("dynamodb", region_name=region()).Table(table_name(key))


def s3():
    return boto3.client("s3", region_name=region())


def clean(o):
    """DynamoDB Decimals -> int/float."""
    if isinstance(o, Decimal):
        return int(o) if o == o.to_integral_value() else float(o)
    if isinstance(o, dict):
        return {k: clean(v) for k, v in o.items()}
    if isinstance(o, list):
        return [clean(v) for v in o]
    return o


def dec(o):
    """floats -> Decimal for DynamoDB."""
    if isinstance(o, float):
        return Decimal(repr(round(o, 10)))
    if isinstance(o, dict):
        return {k: dec(v) for k, v in o.items()}
    if isinstance(o, list):
        return [dec(v) for v in o]
    return o


def scan_all(key, **kw):
    t, out = table(key), []
    r = t.scan(**kw)
    out += r["Items"]
    while "LastEvaluatedKey" in r:
        r = t.scan(ExclusiveStartKey=r["LastEvaluatedKey"], **kw)
        out += r["Items"]
    return clean(out)


def s3_get_json(key, default=None):
    try:
        return json.loads(s3().get_object(Bucket=bucket(), Key=key)["Body"].read())
    except ClientError as e:
        if e.response["Error"]["Code"] in ("NoSuchKey", "404"):
            return default
        raise


def s3_put_json(key, obj):
    s3().put_object(Bucket=bucket(), Key=key, Body=json.dumps(obj).encode(), ContentType="application/json")


def load_model():
    m = s3_get_json("model/model.json")
    if m is None:
        m = json.loads((HERE / "model.json").read_text())
    return m


def load_calibration():
    return s3_get_json("model/calibration.json", {"district_shift": 0, "pins": {}})


def pin_shift(cal, pincode):
    return float(cal.get("district_shift", 0)) + float(cal.get("pins", {}).get(pincode, 0))


# ---------------------------------------------------------------- calls
def put_call(farmer_id_, night, kind, status, mode, simulated, message_id=None, reason=None):
    """Idempotent: returns True if written, False if this farmer already has a call of this kind for the night."""
    item = dict(farmer_id=farmer_id_, sk=f"{night}#{kind}", status=status, mode=mode, simulated=bool(simulated),
                message_id=message_id or kind, night=night, reason=reason or kind, created_at=now_ist().isoformat(timespec="seconds"))
    try:
        table("calls").put_item(Item=item, ConditionExpression="attribute_not_exists(sk)")
        return True
    except ClientError as e:
        if e.response["Error"]["Code"] == "ConditionalCheckFailedException":
            return False
        raise


def update_call(farmer_id_, sk, **fields):
    names = {f"#{k}": k for k in fields}
    vals = {f":{k}": v for k, v in fields.items()}
    expr = "SET " + ", ".join(f"#{k} = :{k}" for k in fields)
    table("calls").update_item(Key={"farmer_id": farmer_id_, "sk": sk}, UpdateExpression=expr,
                               ExpressionAttributeNames=names, ExpressionAttributeValues=vals,
                               ConditionExpression="attribute_exists(sk)")


def deliver_call(farmer, message_id, night):
    """Returns {"status": "placed"|"failed", "contact_id": str|None, "mode": "connect"|"simulator"}.
    simulator: the Calls item (written by put_call with status "ringing") is what the browser phone polls.
    connect: Amazon Connect StartOutboundVoiceContact (instance, flow, source number from env)."""
    mode = env("CALL_MODE", "simulator")
    if mode == "simulator":
        return {"status": "placed", "contact_id": f"sim-{night}-{message_id}-{farmer['farmer_id'][:6]}",
                "mode": "simulator"}
    try:
        r = boto3.client("connect", region_name=region()).start_outbound_voice_contact(
            DestinationPhoneNumber=normalize_phone(farmer["phone"]),
            ContactFlowId=env("CONNECT_FLOW_ID"), InstanceId=env("CONNECT_INSTANCE_ID"),
            SourcePhoneNumber=env("CONNECT_SOURCE_NUMBER"),
            ClientToken=hashlib.sha256(f"{farmer['farmer_id']}{night}{message_id}".encode()).hexdigest()[:32],
            Attributes={"message_id": message_id, "night": night, "pincode": str(farmer.get("pincode", "")),
                        "crop": str(farmer.get("crop", ""))})
        return {"status": "placed", "contact_id": r["ContactId"], "mode": "connect"}
    except Exception as e:  # noqa: BLE001 - a failed call must not crash the whole Map
        print(f"deliver_call failed: {type(e).__name__}")
        return {"status": "failed", "contact_id": None, "mode": "connect"}


# ---------------------------------------------------------------- http
def response(status, body):
    return {"statusCode": status, "headers": {"Content-Type": "application/json", **CORS},
            "body": json.dumps(body)}
