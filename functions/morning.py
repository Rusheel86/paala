"""Feedback call list: last night's called farmers + a seeded random 10% of the uncalled."""
import random

import paala_common as pc


def handler(event, context=None):
    night = (event or {}).get("night") or pc.current_night()
    called = {c["farmer_id"] for c in pc.scan_all("calls")
              if c["sk"] == f"{night}#alert" and c.get("status") != "failed"}
    farmers = sorted(pc.scan_all("farmers"), key=lambda f: f["farmer_id"])
    uncalled = [f for f in farmers if f["farmer_id"] not in called]
    k = round(pc.FEEDBACK_SAMPLE * len(uncalled))
    picked = {f["farmer_id"] for f in random.Random(f"paala-{night}").sample(uncalled, k)}
    return [dict(farmer_id=f["farmer_id"], phone=f["phone"], pincode=f["pincode"], crop=f["crop"],
                 message_id="feedback", night=night, simulated=bool(f.get("simulated")))
            for f in farmers if f["farmer_id"] in called or f["farmer_id"] in picked]
