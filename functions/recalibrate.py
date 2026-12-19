"""Refit the per-PIN log-odds shift from all earlier Feedback answers (Gaussian prior sd 1, as ml/feedback.py)."""
import paala_common as pc


def handler(event, context=None):
    night = (event or {}).get("night") or pc.current_night()
    risk = {(r["pincode"], r["night"]): r for r in pc.scan_all("risk")}
    by_pin = {}
    for f in pc.scan_all("feedback"):
        n = f["sk"].split("#")[0]
        if n >= night:   # only answers from earlier nights may shape tonight's forecast
            continue
        r = risk.get((f["pincode"], n))
        p = r["p_model"] if r else f.get("p_model")
        if p is None or f["answer"] not in (1, 2):
            continue
        ps, ys = by_pin.setdefault(f["pincode"], ([], []))
        ps.append(p)
        ys.append(1.0 if f["answer"] == 1 else 0.0)
    pins = {pin: round(pc.fit_shift(ps, ys), 6) for pin, (ps, ys) in by_pin.items()}
    n_answers = sum(len(v[0]) for v in by_pin.values())
    pc.s3_put_json("model/calibration.json", {"district_shift": 0, "pins": pins, "n_answers": n_answers,
                                              "updated_at": pc.now_ist().isoformat(timespec="seconds")})
    return {"night": night, "pins_calibrated": len(pins), "n_answers": n_answers}
