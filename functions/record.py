"""Summarise the run: dashboard snapshot to S3 dashboard/latest.json + CloudWatch metrics."""
import boto3

import paala_common as pc


def build_dashboard(night, now=None):
    now = now or pc.now_ist()
    pins = pc.load_pins()
    farmers, calls = pc.scan_all("farmers"), pc.scan_all("calls")
    feedback, risk = pc.scan_all("feedback"), pc.scan_all("risk")
    # window = the last HISTORY_NIGHTS nights that have any data (up to `night`); replayed nights are real past dates
    data_nights = sorted({r["night"] for r in risk} | {c["sk"].split("#")[0] for c in calls}
                         | {f["sk"].split("#")[0] for f in feedback} | {night})
    win = set(n for n in data_nights if n <= night)
    win = set(sorted(win)[-pc.HISTORY_NIGHTS:])
    in_win = lambda n: n in win  # noqa: E731
    replay_nights = sorted({r["night"] for r in risk if r.get("source") == "replay" and r["night"] in win})
    fb = [dict(f, night=f["sk"].split("#")[0]) for f in feedback if in_win(f["sk"].split("#")[0])]
    alerts = [c for c in calls if c["sk"] == f"{night}#alert" and c.get("status") != "failed"]
    failed = [c for c in calls if c["sk"] == f"{night}#alert" and c.get("status") == "failed"]
    asked = [c for c in calls if c["sk"].endswith("#feedback") and in_win(c["sk"].split("#")[0])]
    r_tonight = {r["pincode"]: r for r in risk if r["night"] == night}
    pin_of = {f["farmer_id"]: f["pincode"] for f in farmers}
    yes = lambda rows: sum(1 for f in rows if f["answer"] == 1)  # noqa: E731

    pin_rows = []
    for p in pins:
        r, pn = r_tonight.get(p["pincode"], {}), p["pincode"]
        mine = [f for f in fb if f["pincode"] == pn]
        pin_rows.append(dict(pincode=pn, lat=p["lat"], lon=p["lon"], p_model=round(r.get("p_model", 0), 4),
                             p_final=round(r.get("p_final", 0), 4), shift=round(r.get("shift", 0), 4),
                             farmers=sum(1 for f in farmers if f["pincode"] == pn),
                             called=sum(1 for c in alerts if pin_of.get(c["farmer_id"]) == pn),
                             answers_yes=yes(mine), answers_no=len(mine) - yes(mine)))

    history = []
    for n in sorted(win):
        rs = [r["p_final"] for r in risk if r["night"] == n]
        fs = [f for f in fb if f["night"] == n]
        c = sum(1 for x in calls if x["sk"] == f"{n}#alert" and x.get("status") != "failed")
        if rs or fs or c:
            rn = {r["pincode"]: r for r in risk if r["night"] == n}
            cn = {}
            for x in calls:
                if x["sk"] == f"{n}#alert" and x.get("status") != "failed":
                    cn[pin_of.get(x["farmer_id"])] = cn.get(pin_of.get(x["farmer_id"]), 0) + 1
            hp = [dict(pincode=p["pincode"], p_model=round(rn[p["pincode"]]["p_model"], 4),
                       p_final=round(rn[p["pincode"]]["p_final"], 4), shift=round(rn[p["pincode"]]["shift"], 4),
                       called=cn.get(p["pincode"], 0),
                       answers_yes=sum(1 for f in fs if f["pincode"] == p["pincode"] and f["answer"] == 1),
                       answers_no=sum(1 for f in fs if f["pincode"] == p["pincode"] and f["answer"] == 2))
                  for p in pins if p["pincode"] in rn]
            history.append(dict(night=n, pins=hp, source="replay" if n in replay_nights else "live", p_final_mean=round(sum(rs) / len(rs), 4) if rs else 0.0, called=c,
                                answered=len(fs), yes=yes(fs), no=len(fs) - yes(fs)))

    reliability = []
    for k in range(10):
        lo, hi = k / 10, (k + 1) / 10
        rows = [f for f in fb if "p_final" in f and (lo <= f["p_final"] < hi or (k == 9 and f["p_final"] == 1))]
        if rows:
            reliability.append(dict(bin=f"{lo:.1f}-{hi:.1f}",
                                    p_mean=round(sum(f["p_final"] for f in rows) / len(rows), 4),
                                    reported_yes_rate=round(yes(rows) / len(rows), 4), n=len(rows)))

    recent = sorted(fb, key=lambda f: f["created_at"], reverse=True)[:10]
    recent_answers = [dict(time=f["created_at"][11:16], pincode=f["pincode"],
                           answer="yes" if f["answer"] == 1 else "no", was_called=bool(f["was_called"]),
                           simulated=bool(f.get("simulated"))) for f in recent]
    version = next(iter(r_tonight.values()), {}).get("model_version") or pc.load_model()["version"]
    dash = dict(generated_at=now.isoformat(timespec="seconds"), night=night, district="Sri Ganganagar",
                mode="replay" if night in replay_nights else "live",
                replay_of=({"from": replay_nights[0], "to": replay_nights[-1]} if replay_nights else None),
                simulated=any(f.get("simulated") for f in farmers) or any(f.get("simulated") for f in fb),
                model_version=version,
                totals=dict(farmers=len(farmers), called_tonight=len(alerts), feedback_asked=len(asked),
                            answered=len(fb), yes=yes(fb), no=len(fb) - yes(fb)),
                pins=pin_rows, history=history, reliability=reliability, recent_answers=recent_answers)
    return dash, dict(placed=len(alerts), failed=len(failed),
                      answers=sum(1 for f in fb if f["night"] == night))


def put_metrics(m):
    try:
        boto3.client("cloudwatch", region_name=pc.region()).put_metric_data(Namespace="Paala", MetricData=[
            dict(MetricName="CallsPlaced", Value=m["placed"], Unit="Count"),
            dict(MetricName="CallsFailed", Value=m["failed"], Unit="Count"),
            dict(MetricName="FeedbackAnswers", Value=m["answers"], Unit="Count"),
            dict(MetricName="PipelineRuns", Value=1, Unit="Count")])
    except Exception as e:  # noqa: BLE001 - metrics must not block the dashboard
        print(f"put_metric_data failed: {type(e).__name__}")


def handler(event, context=None):
    night = event.get("night") if isinstance(event, dict) else None
    dash, m = build_dashboard(night or pc.current_night())
    pc.s3_put_json("dashboard/latest.json", dash)
    put_metrics(m)
    return {"night": dash["night"], **m}
