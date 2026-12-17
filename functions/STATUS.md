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
