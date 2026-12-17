# Paala internal contracts

Shared by `functions/`, `infra/` and `web/`. Change this file first if a contract has to change.

## Lambda layout

- One code asset: the `functions/` folder. Pure Python 3.12, standard library plus `boto3` (in the Lambda
  runtime). No numpy, no sklearn, no `requests` (use `urllib.request`).
- Shared code in `functions/paala_common.py`. Each handler is `functions/<name>.py` with `handler(event, context)`.

| Handler | Job | Triggered by |
|---|---|---|
| `fetch.handler` | Fetch tonight's Open-Meteo forecast (+ `past_days=1`) for every pilot PIN centroid; write raw JSON to S3 `forecasts/<night>.json` | Step Functions (nightly) |
| `recalibrate.handler` | Refit per-PIN log-odds shift from all `Feedback` answers so far (Gaussian prior, mean 0, sd 1, same maths as `ml/feedback.py`); write S3 `model/calibration.json` | Step Functions (nightly, before score) |
| `score.handler` | Build features (must match `ml/features.py`), apply `model/model.json` (scaler + logistic + isotonic) and the PIN shift; write `Risk` items | Step Functions |
| `select_calls.handler` (was `select`; that name collides with the stdlib module already imported by boto3) | Pick farmers to call: P(frost) >= crop threshold AND rolling cap (< 2 alert calls in previous 7 nights). Returns list of `{farmer_id, phone, pincode, crop, message_id}` | Step Functions |
| `call.handler` | One farmer: conditional write to `Calls`, then `deliver_call()` | Step Functions Map (MaxConcurrency 5, retries) |
| `record.handler` | Summarise the run, write dashboard snapshot to S3 `dashboard/latest.json`, put CloudWatch metrics | Step Functions (last step) |
| `morning.handler` | Feedback call list for last night: every farmer called (alert) that night (`reason=after_alert`) PLUS a random check (`reason=random_check`) only for uncalled farmers whose PIN had a near-miss, `BORDERLINE_P_MIN` (0.05) <= P(frost) < their crop threshold: 10% sampled (seeded by night and farmer), at most one random check per farmer per 14 nights (`RANDOM_CHECK_GAP_NIGHTS`). Warm nights: no random checks. Returns the list for the Map | Step Functions (morning) |
| `answer.handler` | Store a sign-up (PIN + crop) or a feedback answer (1/2). Invoked by Amazon Connect contact flows and by the simulator API | Connect / API Gateway |
| `api.handler` | Read-only dashboard API `GET /dashboard`; simulator routes `POST /sim/signup`, `POST /sim/answer`, `GET /sim/inbox?phone=` | API Gateway (HTTP API) |

Nightly state machine: `Recalibrate -> Fetch -> Score -> Select -> Map(Call) -> Record`.
Morning state machine: `Morning -> Map(Call with message_id=feedback) -> Record`.
EventBridge Scheduler (timezone `Asia/Kolkata`): nightly `cron(30 17 * * ? *)`, morning `cron(0 8 * * ? *)`.

## deliver_call

```python
def deliver_call(farmer: dict, message_id: str, night: str) -> dict:
    """Returns {"status": "placed"|"failed", "contact_id": str|None, "mode": "connect"|"simulator"}."""
```

`CALL_MODE` env var: `connect` uses `connect:StartOutboundVoiceContact` (instance, flow and source number from
env). `simulator` writes the call to the `Calls` item with `status="ringing"`; the browser phone picks it up
from `GET /sim/inbox`. Everything else is identical in both modes.

## DynamoDB tables (on-demand, `project=paala` tag)

| Table | Key | Attributes |
|---|---|---|
| `Farmers` | `farmer_id` (S) | `phone`, `pincode`, `crop` (mustard/potato/chickpea/vegetables), `created_at`, `simulated` (bool). GSI `by_pincode` |
| `Risk` | `pincode` (S), `night` (S, YYYY-MM-DD) | `p_model`, `p_final`, `shift`, `features` (map), `model_version` |
| `Calls` | `farmer_id` (S), `sk` (S, `<night>#alert` or `<night>#feedback`) | `status` (ringing/placed/answered/failed), `contact_id`, `mode`, `created_at`, `simulated` |
| `Feedback` | `pincode` (S), `sk` (S, `<night>#<farmer_id>`) | `answer` (1 yes frost / 2 no), `was_called` (bool), `p_final`, `simulated` (bool), `created_at` |

One alert per farmer per night: `Calls` put with `ConditionExpression=attribute_not_exists(sk)`; a
`ConditionalCheckFailedException` means "already called", which is success, not an error.

`farmer_id` = first 16 hex chars of sha256(phone). Phone numbers are never written to logs or the dashboard.

## Crop thresholds (plain words)

Light evening irrigation costs a farmer little; losing a frost-hit crop costs a lot. Crops that are more
sensitive and higher-value get called at a lower probability.

| Crop | Keypad | Call if P(frost) >= |
|---|---|---|
| Potato | 2 | 0.20 |
| Vegetables | 4 | 0.20 |
| Mustard | 1 | 0.30 |
| Chickpea | 3 | 0.30 |

Call budget: the 2-alerts-in-7-nights cap applies to alert calls only. Feedback calls (after an alert) and random
checks (near-misses only, 0.05 <= p < crop threshold, 10% sampled, max 1 per 14 nights) are logged in `Calls` as
`<night>#feedback` with `reason` `after_alert|random_check` and do not count against the cap. Constants in
`functions/paala_common.py`: `BORDERLINE_P_MIN`, `RANDOM_CHECK_SAMPLE`, `RANDOM_CHECK_GAP_NIGHTS`.
Expected volume per farmer per season: `docs/call-volume.json`.

From the backtest (`docs/results.md`, pooled leave-one-winter-out): p >= 0.2 caught 39.5% of frost-risk nights
with 0.65 false calls per farmer per season; p >= 0.3 caught 19.1% with 0.35. Config lives in
`functions/paala_common.py` (`CROP_THRESHOLDS`) only.

## Dashboard JSON (`GET /dashboard` and S3 `dashboard/latest.json`; local: `web/public/data/dashboard.json`)

```json
{
  "generated_at": "2026-12-18T17:42:10+05:30",
  "night": "2026-12-18",
  "district": "Sri Ganganagar",
  "simulated": true,
  "model_version": "lr-iso-2017-2025",
  "totals": {"farmers": 312, "called_tonight": 41, "feedback_asked": 55, "answered": 37, "yes": 22, "no": 15},
  "pins": [
    {"pincode": "335001", "lat": 29.8756, "lon": 73.8224, "p_model": 0.21, "p_final": 0.34, "shift": 0.66,
     "farmers": 18, "called": 6, "answers_yes": 3, "answers_no": 1}
  ],
  "history": [
    {"night": "2026-12-17", "p_final_mean": 0.12, "called": 8, "answered": 6, "yes": 1, "no": 5}
  ],
  "reliability": [
    {"bin": "0.0-0.1", "p_mean": 0.04, "reported_yes_rate": 0.06, "n": 120}
  ],
  "recent_answers": [
    {"time": "08:04", "pincode": "335001", "answer": "yes", "was_called": true, "simulated": true}
  ]
}
```

`simulated: true` whenever any farmer or answer in the snapshot came from `demo-seed`; the UI must show a
visible "Simulated data" badge then.

## Hindi prompts

Fixed, reviewed text in `flows/prompts_hi.json`. Never generated by an LLM at run time. Polly voice: Hindi
neural (`Kajal`, `LanguageCode=hi-IN`); audio cached in S3 `prompts/<id>.mp3`.

## Simulator API (CALL_MODE=simulator only; other modes return 404 for /sim/*)

- `POST /sim/signup {phone, pincode, crop_key}` -> 200 `{status:"ok"}` or 400 `{status:"invalid_pin"|"invalid_key"}`.
  `crop_key` is the crop name (`mustard|potato|chickpea|vegetables`) or the keypad digit `1-4`.
- `POST /sim/answer {phone, answer: 1|2}` -> feedback for the night of the ringing feedback call (optional `night`);
  marks that call `answered`. 400 `invalid_key` for other answers.
- `GET /sim/inbox?phone=` -> `{"calls":[{"night","message_id":"alert"|"feedback","status":"ringing","created_at"}]}`.
  An `alert` entry is marked `answered` when it is fetched (it rings once); `feedback` stays until answered.
- Everything created through /sim is stored with `simulated=true`.
- Step Functions: `select_calls` and `morning` items go straight to `call.handler` (`message_id` `alert` / `feedback`,
  plus `night`, `simulated`). `record.handler` accepts either `{night}` or the Map's result array (night then =
  the night in progress: now minus 12 h, IST).

## Replay fields (dashboard)

`mode`: `"live"` (the dashboard night is a live forecast) or `"replay"`. `replay_of`: `{"from","to"}` dates of
real past nights replayed by `demo-seed` that are inside the history window, else `null`. Each `history` entry has
`source`: `"replay"` (real past forecast + real ERA5 label, simulated farmers/answers) or `"live"`. History is the
last 14 nights that have any data, not 14 calendar days.

Each `history[]` entry also has `pins`: `[{pincode, p_model, p_final, shift, called, answers_yes, answers_no}]` for
that night (the shift in force that night; `called` = alert calls to farmers in that PIN; answers = feedback for
that night). lat/lon are only in the top-level `pins`.
