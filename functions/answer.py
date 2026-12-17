"""Store a sign-up (PIN + crop) or a feedback answer (1 yes / 2 no).

Called by Amazon Connect (event Details.Parameters + Details.ContactData.CustomerEndpoint.Address) or directly /
by the simulator API with {"action": "signup"|"feedback", "phone", "pincode", "crop", "answer", "night", "simulated"}.
Returns a flat dict of strings (Amazon Connect needs that); "status" is "ok" or the reason."""
import paala_common as pc


def _flat(d):
    return {k: str(v) for k, v in d.items()}


def parse(event):
    d = event.get("Details")
    if not d:
        return dict(event)
    p = dict(d.get("Parameters") or {})
    p.setdefault("phone", d.get("ContactData", {}).get("CustomerEndpoint", {}).get("Address", ""))
    return p


def signup(p):
    k = str(p.get("crop_key", p.get("crop", ""))).strip().lower()   # keypad digit or crop name
    pin, crop = str(p.get("pincode", "")).strip(), pc.CROPS.get(k, k if k in pc.CROP_THRESHOLDS else None)
    if pin not in pc.pin_map():
        return {"status": "invalid_pin"}
    if crop is None:
        return {"status": "invalid_key"}
    fid = pc.farmer_id(p["phone"])
    pc.table("farmers").put_item(Item=dict(farmer_id=fid, phone=pc.normalize_phone(p["phone"]), pincode=pin,
                                           crop=crop, created_at=pc.now_ist().isoformat(timespec="seconds"),
                                           simulated=_bool(p.get("simulated"))))
    return {"status": "ok", "farmer_id": fid, "crop": crop}


def _bool(v):
    return v is True or str(v).lower() == "true"


def feedback(p):
    ans = str(p.get("answer", "")).strip()
    if ans not in ("1", "2"):
        return {"status": "invalid_key"}
    fid = pc.farmer_id(p["phone"])
    f = pc.table("farmers").get_item(Key={"farmer_id": fid}).get("Item")
    if not f:
        return {"status": "unknown_farmer"}
    night = p.get("night") or pc.current_night()
    risk = pc.table("risk").get_item(Key={"pincode": f["pincode"], "night": night}).get("Item") or {}
    was_called = False
    c = pc.table("calls").get_item(Key={"farmer_id": fid, "sk": f"{night}#alert"}).get("Item")
    if c and c.get("status") != "failed":
        was_called = True
    item = dict(pincode=f["pincode"], sk=f"{night}#{fid}", answer=int(ans), was_called=was_called,
                simulated=bool(f.get("simulated")) or _bool(p.get("simulated")),
                created_at=p.get("created_at") or pc.now_ist().isoformat(timespec="seconds"), farmer_id=fid)
    for k in ("p_final", "p_model"):
        if k in risk:
            item[k] = risk[k]
    pc.table("feedback").put_item(Item=item)
    if pc.table("calls").get_item(Key={"farmer_id": fid, "sk": f"{night}#feedback"}).get("Item"):
        pc.update_call(fid, f"{night}#feedback", status="answered")
    return {"status": "ok", "night": night}


def handler(event, context=None):
    p = parse(event)
    action = p.get("action") or ("feedback" if "answer" in p else "signup")
    if action not in ("signup", "feedback"):
        return _flat({"status": "invalid_action"})
    return _flat(signup(p) if action == "signup" else feedback(p))
