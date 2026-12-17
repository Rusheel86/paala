"""One farmer: conditional write to Calls, then deliver_call(). A repeat for the same night is a no-op."""
import paala_common as pc


def handler(event, context=None):
    fid, kind, night = event["farmer_id"], event.get("message_id", "alert"), event["night"]
    mode = pc.env("CALL_MODE", "simulator")
    first = pc.put_call(fid, night, kind, "ringing" if mode == "simulator" else "placed", mode,
                        event.get("simulated", False), reason=event.get("reason"))
    if not first:
        return {"farmer_id": fid, "status": "already_called", "night": night, "message_id": kind}
    r = pc.deliver_call(event, kind, night)
    sk = f"{night}#{kind}"
    if r["status"] == "failed":
        pc.update_call(fid, sk, status="failed")
    else:
        pc.update_call(fid, sk, contact_id=r["contact_id"])
    return {"farmer_id": fid, "status": r["status"], "night": night, "message_id": kind, "mode": r["mode"]}
