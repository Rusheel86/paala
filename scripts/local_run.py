"""Run Paala's nightly chain in-process against moto (fake AWS) with the REAL live Open-Meteo forecast.

    uv run python scripts/local_run.py [--night YYYY-MM-DD] [--fresh]

State (farmers, risk, calls, feedback) persists in .paala_local/state.json between runs (demo_seed.py writes it).
Chain: recalibrate -> fetch -> score -> select -> call each -> record. If Open-Meteo is unreachable the cached
fixture tests/fixtures/forecast_fixture.json is used instead and the run is labelled FALLBACK (the night is then
the fixture's night). Writes web/public/data/dashboard.json.
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import aws_local  # noqa: E402  (also puts functions/ on sys.path)

aws_local.set_env("simulator")
from moto import mock_aws  # noqa: E402

STATE = ROOT / ".paala_local" / "state.json"
FIXTURE = ROOT / "tests" / "fixtures" / "forecast_fixture.json"
DASH = ROOT / "web" / "public" / "data" / "dashboard.json"


def get_forecast(night, past_days=1):
    """Returns (locations, source_label, night). Live Open-Meteo, else the cached fixture (labelled)."""
    import fetch
    try:
        return fetch.fetch_forecast(past_days=past_days, retries=2), "live", night
    except Exception as e:  # noqa: BLE001
        fx = json.loads(FIXTURE.read_text())
        print(f"!! FALLBACK: live Open-Meteo failed ({type(e).__name__}); using cached fixture from {fx['fetched_at']}")
        return fx["locations"], "fixture (offline fallback)", fx["night"]


def run(night=None, fresh=False):
    import answer  # noqa: F401
    import call
    import paala_common as pc
    import recalibrate
    import record
    import score
    import select_calls
    night = night or pc.now_ist().date().isoformat()
    with mock_aws():
        aws_local.create_resources()
        if not fresh:
            aws_local.load_state(STATE)
        locs, source, night = get_forecast(night)
        recalibrate.handler({"night": night})
        pc.s3_put_json(f"forecasts/{night}.json", {"night": night, "source": source, "locations": locs})
        sc = score.handler({"night": night})
        sel = select_calls.handler({"night": night})
        res = [call.handler(s)["status"] for s in sel]
        rec = record.handler({"night": night})
        dash = pc.s3_get_json("dashboard/latest.json")
        DASH.parent.mkdir(parents=True, exist_ok=True)
        DASH.write_text(json.dumps(dash, indent=1))
        aws_local.dump_state(STATE)
    ps = [p["p_final"] for p in dash["pins"]]
    print(f"forecast source: {source.upper()}  night: {night}  scored PINs: {sc['scored']}/28")
    print(f"P(frost) across PINs: min {min(ps):.3f}  max {max(ps):.3f}  mean {sum(ps) / len(ps):.3f}")
    print(f"farmers {dash['totals']['farmers']}  selected {len(sel)}  calls {res.count('placed')} placed, "
          f"{res.count('already_called')} already called  simulated={dash['simulated']}")
    print(f"wrote {DASH}")
    return dash, source


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--night")
    ap.add_argument("--fresh", action="store_true", help="ignore saved state")
    a = ap.parse_args()
    sys.path.insert(0, str(ROOT / "functions"))
    run(a.night, a.fresh)
