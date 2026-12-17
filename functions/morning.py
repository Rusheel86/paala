"""Feedback call list for last night (night = the one in progress, i.e. yesterday at 08:00 IST).

  * every farmer called (alert) that night gets the feedback call (reason "after_alert");
  * random check (reason "random_check"): only uncalled farmers whose PIN's P(frost) was a near-miss,
    BORDERLINE_P_MIN <= p_final < their crop threshold; each is picked with probability RANDOM_CHECK_SAMPLE
    (seeded by night and farmer) and only if they had no random check in the previous RANDOM_CHECK_GAP_NIGHTS - 1
    nights. On warm nights nobody gets a random check."""
import random

import paala_common as pc


def handler(event, context=None):
    night = (event or {}).get("night") or pc.current_night()
    calls = pc.scan_all("calls")
    called = {c["farmer_id"] for c in calls if c["sk"] == f"{night}#alert" and c.get("status") != "failed"}
    recent_check = {c["farmer_id"] for c in calls if c["sk"].endswith("#feedback") and c.get("reason") == "random_check"
                    and 1 <= (pc.date.fromisoformat(night) - pc.date.fromisoformat(c["sk"][:10])).days
                    < pc.RANDOM_CHECK_GAP_NIGHTS}
    p_final = {r["pincode"]: r["p_final"] for r in pc.scan_all("risk") if r["night"] == night}
    out = []
    for f in sorted(pc.scan_all("farmers"), key=lambda x: x["farmer_id"]):
        fid, p = f["farmer_id"], p_final.get(f["pincode"])
        if fid in called:
            reason = "after_alert"
        elif (p is not None and pc.BORDERLINE_P_MIN <= p < pc.CROP_THRESHOLDS.get(f["crop"], 0)
              and fid not in recent_check
              and random.Random(f"paala-{night}-{fid}").random() < pc.RANDOM_CHECK_SAMPLE):
            reason = "random_check"
        else:
            continue
        out.append(dict(farmer_id=fid, phone=f["phone"], pincode=f["pincode"], crop=f["crop"],
                        message_id="feedback", reason=reason, night=night, simulated=bool(f.get("simulated"))))
    return out
