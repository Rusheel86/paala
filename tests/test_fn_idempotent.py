from tests.fn_env import aws, add_farmer  # noqa: F401
import call
import paala_common as pc

NIGHT = "2026-12-20"


def _item(fid, phone="9876543210"):
    return dict(farmer_id=fid, phone=phone, pincode="335001", crop="potato", message_id="alert", night=NIGHT,
                simulated=True)


def test_same_farmer_twice_one_call(aws, monkeypatch):
    fid = add_farmer("9876543210", crop="potato", simulated=True)
    sent = []
    real = pc.deliver_call
    monkeypatch.setattr(pc, "deliver_call", lambda f, m, n: sent.append((f["farmer_id"], m, n)) or real(f, m, n))
    r1 = call.handler(_item(fid))
    r2 = call.handler(_item(fid))
    assert r1["status"] == "placed" and r2["status"] == "already_called"
    assert len(sent) == 1
    items = pc.scan_all("calls")
    assert len(items) == 1 and items[0]["sk"] == f"{NIGHT}#alert" and items[0]["status"] == "ringing"
    assert items[0]["mode"] == "simulator" and items[0]["simulated"] is True


def test_failed_connect_call_marks_failed(aws, monkeypatch):
    monkeypatch.setenv("CALL_MODE", "connect")
    fid = add_farmer("9876543210", crop="potato")
    monkeypatch.setattr(pc, "deliver_call", lambda f, m, n: {"status": "failed", "contact_id": None, "mode": "connect"})
    assert call.handler(_item(fid))["status"] == "failed"
    assert pc.scan_all("calls")[0]["status"] == "failed"


def test_alert_and_feedback_are_separate_items(aws):
    fid = add_farmer("9876543210")
    assert pc.put_call(fid, NIGHT, "alert", "ringing", "simulator", False)
    assert pc.put_call(fid, NIGHT, "feedback", "ringing", "simulator", False)
    assert not pc.put_call(fid, NIGHT, "alert", "ringing", "simulator", False)


def test_farmer_id_is_hash_not_phone():
    fid = pc.farmer_id("9876543210")
    assert len(fid) == 16 and "9876543210" not in fid
    assert pc.farmer_id("+91 98765 43210") == fid
