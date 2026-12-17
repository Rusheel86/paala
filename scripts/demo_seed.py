"""Seed ~300 SIMULATED farmers and ~7 nights of simulated history so the dashboard and recalibration have content.

    uv run python scripts/demo_seed.py        # writes .paala_local/state.json; then run scripts/local_run.py

Everything written is flagged simulated=true (farmers, answers, calls). Fixed seed (20261220).

How the data is made (nothing here is a real farmer or a real observation):
  * Farmers: 300 fictitious phone numbers spread over the 28 PINs (random per-PIN weights), crops mustard 40% /
    potato 20% / chickpea 15% / vegetables 25%.
  * Nights: the last 7 nights before tonight. Weather is the real live Open-Meteo forecast (past_days=8) BUT
    this December is warm (P(frost) ~ 0), so each seeded night has a SYNTHETIC COLD SNAP: temperature and dew point
    lowered by a per-night amount drawn uniformly from 4-8 C (same for all PINs). Features -> model -> P(frost).
  * Each night runs the real chain in order: recalibrate -> score -> select -> call. The next morning the real
    `morning` rule picks last night's called farmers + a seeded 10% of the rest for the feedback call.
  * Answers: 75% of asked farmers pick up. A picker says "yes, frost" with probability
    sigmoid(logit(p_model) + bias[pin]) where p_model is the model's own probability for that PIN and night
    (floored at 0.02 so a "yes" is possible) and bias is a stated LOCAL BIAS in log-odds: +2.0 for 4 PINs
    (335001, 335002, 335022, 335025: "frost pockets", the model under-warns), -1.5 for 3 PINs (335037, 335039,
    335021: the model over-warns), 0 elsewhere. Recalibration should learn shifts of the same sign.
  * Alert calls are marked answered with probability 0.8 (else "placed").
"""
import json
import math
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import aws_local  # noqa: E402

aws_local.set_env("simulator")
from moto import mock_aws  # noqa: E402

SEED, N_FARMERS, N_NIGHTS, PICKUP = 20261220, 300, 7, 0.75
BIAS = {"335001": 2.0, "335002": 2.0, "335022": 2.0, "335025": 2.0, "335037": -1.5, "335039": -1.5, "335021": -1.5}


def seed():
    import answer
    import call
    import morning
    import paala_common as pc
    import recalibrate
    import score
    import select_calls
    from local_run import STATE, get_forecast
    rng = random.Random(SEED)
    pins = [p["pincode"] for p in pc.load_pins()]
    weights = [rng.uniform(0.5, 2.0) for _ in pins]
    today = pc.now_ist().date().isoformat()
    with mock_aws():
        aws_local.create_resources()
        locs, source, today = get_forecast(today, past_days=8)
        crops = rng.choices(["1", "2", "3", "4"], weights=[40, 20, 15, 25], k=N_FARMERS)
        for i, (crop, pin) in enumerate(zip(crops, rng.choices(pins, weights, k=N_FARMERS))):
            r = answer.handler({"action": "signup", "phone": f"+91900000{i:04d}", "pincode": pin, "crop": crop,
                                "simulated": True})
            assert r["status"] == "ok"
        phone = {f["farmer_id"]: f["phone"] for f in pc.scan_all("farmers")}
        nights = [pc.night_offset(today, -k) for k in range(N_NIGHTS, 0, -1)]
        drop = {n: rng.uniform(4, 8) for n in nights}
        for n in nights:
            cold = {pin: dict(h, temperature_2m=[t - drop[n] for t in h["temperature_2m"]],
                              dew_point_2m=[t - drop[n] for t in h["dew_point_2m"]]) for pin, h in locs.items()}
            pc.s3_put_json(f"forecasts/{n}.json", {"night": n, "source": f"{source} + synthetic cold snap",
                                                   "locations": cold})
            recalibrate.handler({"night": n})
            score.handler({"night": n})
            for s in select_calls.handler({"night": n}):
                call.handler(s)
                pc.update_call(s["farmer_id"], f"{n}#alert", status="answered" if rng.random() < 0.8 else "placed")
            risk = {r["pincode"]: r["p_model"] for r in pc.scan_all("risk") if r["night"] == n}
            minute = 0
            for m in morning.handler({"night": n}):
                call.handler(m)
                if rng.random() > PICKUP:
                    continue
                p = min(max(risk[m["pincode"]], 0.02), 0.98)
                q = 1 / (1 + math.exp(-(math.log(p / (1 - p)) + BIAS.get(m["pincode"], 0.0))))
                minute += 1
                answer.handler({"action": "feedback", "phone": phone[m["farmer_id"]], "night": n, "simulated": True,
                                "answer": "1" if rng.random() < q else "2",
                                "created_at": f"{pc.night_offset(n, 1)}T08:{(minute // 2) % 60:02d}:00+05:30"})
        aws_local.dump_state(STATE)
        fb = pc.scan_all("feedback")
        calls = pc.scan_all("calls")
    print(f"seeded {N_FARMERS} simulated farmers, {len(nights)} nights ({source}), "
          f"{sum(1 for c in calls if c['sk'].endswith('#alert'))} alert calls, {len(fb)} answers "
          f"({sum(1 for f in fb if f['answer'] == 1)} yes). State: {STATE}")


if __name__ == "__main__":
    seed()
