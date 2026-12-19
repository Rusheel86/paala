"""Copy the demo-seed state (.paala_local/state.json, see scripts/demo_seed.py) into the deployed AWS tables and bucket.

    uv run python tasks.py demo-seed
    uv run python scripts/seed_aws.py  # needs AWS credentials and a deployed PaalaStack
                                                        # --reset first deletes ALL items in the four Paala tables

Uploads the simulated farmers, calls and answers (simulated=true), the replayed nights' risk items, and each replayed
night's REAL archived forecast to forecasts/<night>.json, so a replay can be rerun through Step Functions.
"""
import json
import os
import sys
from pathlib import Path

import boto3

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "functions"))


def main(stack="PaalaStack", reset=False):
    cfn = boto3.client("cloudformation")
    for r in cfn.describe_stack_resources(StackName=stack)["StackResources"]:
        if r["ResourceType"] == "AWS::DynamoDB::Table":
            name = next(t for t in ("Farmers", "Risk", "Calls", "Feedback") if r["LogicalResourceId"].startswith(t))
            os.environ[f"TABLE_{name.upper()}"] = r["PhysicalResourceId"]
        elif r["ResourceType"] == "AWS::S3::Bucket":
            os.environ["BUCKET"] = r["PhysicalResourceId"]
    import paala_common as pc
    state = json.loads((ROOT / ".paala_local" / "state.json").read_text())
    replay = sorted({r["night"] for r in state["Risk"] if r.get("source") == "replay"})
    pc.s3_put_json("model/model_replay.json", json.loads((ROOT / ".paala_local" / "model_replay.json").read_text()))
    for t, items in state.items():
        if reset:
            tbl = pc.table(t.lower())
            names = [k["AttributeName"] for k in tbl.key_schema]
            with tbl.batch_writer() as b:
                for it in pc.scan_all(t.lower()):
                    b.delete_item(Key={k: it[k] for k in names})
        items = [i for i in items if t == "Farmers" or (i.get("night") or i["sk"].split("#")[0]) in replay]
        with pc.table(t.lower()).batch_writer() as b:
            for it in items:
                b.put_item(Item=pc.dec(it))
        print(t, len(items))
    for n, f in json.loads((ROOT / ".paala_local" / "replay_forecasts.json").read_text()).items():
        pc.s3_put_json(f"forecasts/{n}.json", f)
        print("forecast", n)


if __name__ == "__main__":
    main(reset="--reset" in sys.argv)
