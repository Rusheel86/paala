# functions/ STATUS (backend)

Done: paala_common.py, handlers fetch/recalibrate/score/select_calls/call/record/morning/answer/api, pins.json
(from scripts/make_pins.py), ml/export.py + ml/export/{model.json,calibration.json} (model trained on all 9
winters, version lr-iso-2017-2025; sklearn copy in ml/export/_final), ml/sagemaker_{job,entry}.py, scripts/
{local_run,demo_seed,make_audio,aws_local,make_pins}.py, tasks.py, Makefile, tests/test_fn_*.py (+tests/fn_env.py).

Contract changes: handler `select_calls.handler` (stdlib `select` clash); /sim API per docs/contracts.md.
Model load: S3 model/model.json else bundled functions/model.json (tasks.py deploy copies it). Calibration: S3
model/calibration.json. Local state persists in .paala_local/state.json (gitignored). Fixture forecast:
tests/fixtures/forecast_fixture.json (cached live, used only if offline).

Not run (need AWS): make_audio.py, ml/sagemaker_job.py, deploy/destroy. Tonight (live, 2026-12-17) is warm: P(frost) 0-0.005.
Resume: `uv run pytest -q`; `uv run python tasks.py demo-seed` (~2.5 min) then `tasks.py local`.

## Demo seed = replay of real nights (updated)
demo_seed replays the 8 consecutive nights of winter 2025-26 with most ERA5 frost-risk positives at the pilot
points (2026-01-06..13, 13 positives): REAL cached Historical Forecast -> same features/model (the 8-winter
ml/artifacts model, which never saw 2025-26) -> real P(frost). Farmers and answers are SIMULATED: 300 fake farmers;
75% pick up; answer = ERA5 label at the PIN's grid point, 10% flipped, plus 4 frost-pocket PINs (335001, 335002,
335022, 335025) saying yes with prob 0.30 when the label is no. Tonight stays on the live forecast. Dashboard has
mode/replay_of and history[].source (docs/contracts.md); history = last 14 nights with data.

## Call policy (updated)
Morning: feedback call for every called farmer (reason after_alert) + random check (reason random_check) only for
uncalled farmers at near-miss PINs (BORDERLINE_P_MIN 0.05 <= p < crop threshold), 10% seeded sample, max 1 per 14
nights. Warm nights: none. See docs/contracts.md, tests/test_fn_morning.py, ml/call_volume.py (docs/call-volume.json),
ml/feedback.py variant A2. The demo-seed description of "10% of the rest" above is superseded by this rule.
