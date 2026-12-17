from tests.fn_env import aws, add_farmer, set_risk  # noqa: F401
import paala_common as pc
import select_calls

NIGHT = "2026-12-20"


def test_thresholds_in_contract():
    assert pc.CROP_THRESHOLDS == {"potato": 0.20, "vegetables": 0.20, "mustard": 0.30, "chickpea": 0.30}
    assert pc.CROPS == {"1": "mustard", "2": "potato", "3": "chickpea", "4": "vegetables"}


def _selected(p):
    set_risk(NIGHT, p)
    return {c["crop"] for c in select_calls.handler({"night": NIGHT})}


def test_selection_by_crop_threshold(aws):
    for i, crop in enumerate(["mustard", "potato", "chickpea", "vegetables"]):
        add_farmer(f"98765432{i:02d}", crop=crop)
    assert _selected(0.19) == set()
    assert _selected(0.20) == {"potato", "vegetables"}
    assert _selected(0.25) == {"potato", "vegetables"}
    assert _selected(0.30) == {"mustard", "potato", "chickpea", "vegetables"}


def test_other_pin_not_called(aws):
    add_farmer("9876543210", pincode="335002", crop="potato")
    assert _selected(0.9) == set()   # risk only for 335001


def test_rolling_cap_blocks_third_call_then_allows():
    n = "2026-12-20"
    prev = ["2026-12-19", "2026-12-18"]
    assert not pc.cap_allows(prev, n)
    assert pc.cap_allows(["2026-12-19"], n)
    # two calls on D and D+1: blocked through D+7, allowed on D+8
    assert not pc.cap_allows(["2026-12-10", "2026-12-11"], "2026-12-17")
    assert pc.cap_allows(["2026-12-10", "2026-12-11"], "2026-12-18")
    assert pc.cap_allows(["2026-12-10", "2026-12-11"], "2026-12-10")   # nothing earlier


def test_cap_in_select(aws):
    fid = add_farmer("9876543210", crop="potato")
    pc.put_call(fid, "2026-12-18", "alert", "placed", "simulator", True)
    pc.put_call(fid, "2026-12-19", "alert", "placed", "simulator", True)
    assert _selected(0.9) == set()
    # a failed call does not count; feedback calls do not count
    fid2 = add_farmer("9876543211", crop="potato")
    pc.put_call(fid2, "2026-12-18", "alert", "failed", "connect", False)
    pc.put_call(fid2, "2026-12-19", "feedback", "placed", "connect", False)
    pc.put_call(fid2, "2026-12-17", "alert", "placed", "connect", False)
    assert [c["farmer_id"] for c in select_calls.handler({"night": NIGHT})] == [fid2]
