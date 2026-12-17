from datetime import date, timedelta

from tests.fn_env import aws, add_farmer, set_risk  # noqa: F401
import call
import morning
import paala_common as pc

N = "2026-12-20"


def _many(n=120, crop="mustard"):
    return [add_farmer(f"98000{i:05d}", crop=crop) for i in range(n)]


def test_warm_night_no_random_checks(aws):
    _many()
    set_risk(N, 0.01)
    assert morning.handler({"night": N}) == []


def test_borderline_band_samples_about_ten_percent(aws):
    _many()
    set_risk(N, 0.10)                       # 0.05 <= p < 0.30 (mustard)
    out = morning.handler({"night": N})
    assert 3 <= len(out) <= 25 and {o["reason"] for o in out} == {"random_check"}
    assert {o["message_id"] for o in out} == {"feedback"}
    assert morning.handler({"night": N}) == out            # seeded by night
    set_risk(N, 0.30)                                       # at/above threshold and nobody called -> not borderline
    assert morning.handler({"night": N}) == []
    set_risk(N, 0.04)                                       # below the band
    assert morning.handler({"night": N}) == []


def test_crop_threshold_sets_band_top(aws):
    _many(120, "potato")
    set_risk(N, 0.25)                       # potato threshold 0.20 -> already alert-eligible, not a near-miss
    assert morning.handler({"night": N}) == []


def test_at_most_one_random_check_per_14_nights(aws):
    fids = _many()
    seen = {}
    start = date.fromisoformat(N)
    for k in range(30):
        n = (start + timedelta(days=k)).isoformat()
        set_risk(n, 0.10)
        for it in morning.handler({"night": n}):
            assert call.handler(it)["status"] == "placed"
            seen.setdefault(it["farmer_id"], []).append(k)
    assert seen
    for ks in seen.values():
        assert all(b - a >= pc.RANDOM_CHECK_GAP_NIGHTS for a, b in zip(ks, ks[1:]))
    assert any(len(ks) == 2 for ks in seen.values())        # allowed again after 14 nights
    items = [c for c in pc.scan_all("calls") if c["sk"].endswith("#feedback")]
    assert {c["reason"] for c in items} == {"random_check"}


def test_called_farmers_still_get_feedback_call(aws):
    fids = _many(5, "potato")
    set_risk(N, 0.5)
    for f in fids[:3]:
        pc.put_call(f, N, "alert", "placed", "simulator", False)
    pc.put_call(fids[3], N, "alert", "failed", "simulator", False)       # failed alert = not called
    out = morning.handler({"night": N})
    assert {o["farmer_id"] for o in out} == set(fids[:3])
    assert {o["reason"] for o in out} == {"after_alert"}
