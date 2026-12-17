"""Create the Paala tables + bucket inside moto (local dev and tests). Not used on real AWS (CDK does that)."""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "functions"))

TABLES = {  # name -> (hash key, range key)
    "Farmers": ("farmer_id", None), "Risk": ("pincode", "night"),
    "Calls": ("farmer_id", "sk"), "Feedback": ("pincode", "sk")}


def set_env(mode="simulator"):
    for k, v in dict(AWS_ACCESS_KEY_ID="test", AWS_SECRET_ACCESS_KEY="test", AWS_DEFAULT_REGION="ap-south-1",
                     AWS_REGION="ap-south-1", BUCKET="paala-test", CALL_MODE=mode).items():
        os.environ[k] = v
    for k in ("TABLE_FARMERS", "TABLE_RISK", "TABLE_CALLS", "TABLE_FEEDBACK"):
        os.environ.pop(k, None)


def create_resources():
    """Call inside moto's mock_aws(). Creates tables, bucket, uploads ml/export/model.json."""
    import boto3
    ddb = boto3.client("dynamodb", region_name="ap-south-1")
    for name, (h, r) in TABLES.items():
        keys = [(h, "HASH")] + ([(r, "RANGE")] if r else [])
        ddb.create_table(TableName=name, BillingMode="PAY_PER_REQUEST",
                         AttributeDefinitions=[{"AttributeName": k, "AttributeType": "S"} for k, _ in keys],
                         KeySchema=[{"AttributeName": k, "KeyType": t} for k, t in keys])
    s3 = boto3.client("s3", region_name="ap-south-1")
    s3.create_bucket(Bucket="paala-test", CreateBucketConfiguration={"LocationConstraint": "ap-south-1"})
    for f in ("model", "calibration"):
        s3.put_object(Bucket="paala-test", Key=f"model/{f}.json", Body=(ROOT / "ml/export" / f"{f}.json").read_bytes())


def dump_state(path):
    """Write all table items to a JSON file (moto is in-memory; this is how demo-seed hands over to local)."""
    import json
    import paala_common as pc
    state = {t: pc.scan_all(t.lower()) for t in TABLES}
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(state))


def load_state(path):
    import json
    import paala_common as pc
    path = Path(path)
    if not path.exists():
        return False
    for t, items in json.loads(path.read_text()).items():
        with pc.table(t.lower()).batch_writer() as b:
            for it in items:
                b.put_item(Item=pc.dec(it))
    return True
