"""Pick farmers to call tonight: P(frost) >= crop threshold and rolling cap."""
import paala_common as pc


def alert_history():
    h = {}
    for c in pc.scan_all("calls"):
        n, kind = c["sk"].split("#")
        if kind == "alert" and c.get("status") != "failed":
            h.setdefault(c["farmer_id"], []).append(n)
    return h


def handler(event, context=None):
    night = (event or {}).get("night") or pc.current_night()
    p_final = {r["pincode"]: r["p_final"] for r in pc.scan_all("risk") if r["night"] == night}
    hist, out = alert_history(), []
    for f in sorted(pc.scan_all("farmers"), key=lambda x: x["farmer_id"]):
        p = p_final.get(f["pincode"])
        if p is not None and pc.should_call(p, f["crop"], hist.get(f["farmer_id"], []), night):
            out.append(dict(farmer_id=f["farmer_id"], phone=f["phone"], pincode=f["pincode"], crop=f["crop"],
                            message_id="alert", night=night, simulated=bool(f.get("simulated"))))
    return out
