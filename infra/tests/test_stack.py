import aws_cdk as cdk
import pytest
from aws_cdk import assertions

from paala_infra.stack import PaalaStack


def build(context=None) -> assertions.Template:
    app = cdk.App(context=context or {})
    stack = PaalaStack(app, "PaalaStack")
    cdk.Tags.of(app).add("project", "paala")
    return assertions.Template.from_stack(stack)


@pytest.fixture(scope="module")
def t():
    return build()


KEYS = {
    "Farmers": [("farmer_id", "HASH")],
    "Risk": [("pincode", "HASH"), ("night", "RANGE")],
    "Calls": [("farmer_id", "HASH"), ("sk", "RANGE")],
    "Feedback": [("pincode", "HASH"), ("sk", "RANGE")],
}


@pytest.mark.parametrize("logical", list(KEYS))
def test_table_keys(t, logical):
    tables = {k: v for k, v in t.find_resources("AWS::DynamoDB::Table").items() if k.startswith(logical)}
    assert len(tables) == 1
    props = next(iter(tables.values()))["Properties"]
    assert [(k["AttributeName"], k["KeyType"]) for k in props["KeySchema"]] == KEYS[logical]
    assert props["BillingMode"] == "PAY_PER_REQUEST"


def test_farmers_gsi(t):
    t.has_resource_properties("AWS::DynamoDB::Table", {
        "GlobalSecondaryIndexes": [assertions.Match.object_like({
            "IndexName": "by_pincode", "KeySchema": [{"AttributeName": "pincode", "KeyType": "HASH"}]})]})


def test_schedules_disabled_by_default(t):
    s = t.find_resources("AWS::Scheduler::Schedule")
    assert len(s) == 2
    assert all(v["Properties"]["State"] == "DISABLED" for v in s.values())
    assert all(v["Properties"]["ScheduleExpressionTimezone"] == "Asia/Kolkata" for v in s.values())
    exprs = {v["Properties"]["ScheduleExpression"] for v in s.values()}
    assert exprs == {"cron(30 17 * * ? *)", "cron(0 8 * * ? *)"}


def test_schedules_on():
    s = build({"schedules": "on"}).find_resources("AWS::Scheduler::Schedule")
    assert all(v["Properties"]["State"] == "ENABLED" for v in s.values())


def test_budget_thresholds(t):
    b = next(iter(t.find_resources("AWS::Budgets::Budget").values()))["Properties"]
    th = sorted(n["Notification"]["Threshold"] for n in b["NotificationsWithSubscribers"])
    assert th == [10, 25, 50]
    assert all(n["Notification"]["NotificationType"] == "ACTUAL" for n in b["NotificationsWithSubscribers"])


def test_lambda_defaults(t):
    fns = [v["Properties"] for v in t.find_resources("AWS::Lambda::Function").values()
           if v["Properties"].get("Handler", "").endswith(".handler") and "." in v["Properties"]["Handler"]
           and v["Properties"]["Handler"].split(".")[0] in
           {"fetch", "recalibrate", "score", "select_calls", "call", "record", "morning", "answer", "api"}]
    assert len(fns) == 9
    for f in fns:
        assert f["Runtime"] == "python3.12" and f["Architectures"] == ["arm64"] and f["MemorySize"] == 256
        assert f["Environment"]["Variables"]["CALL_MODE"] == "simulator"


def test_connect_off_by_default_and_on_adds_statement(t):
    assert "connect:StartOutboundVoiceContact" not in str(t.to_json())
    on = build({"connect": "on", "connect_instance_id": "abc"})
    assert "connect:StartOutboundVoiceContact" in str(on.to_json())


def test_api_routes(t):
    keys = {v["Properties"]["RouteKey"] for v in t.find_resources("AWS::ApiGatewayV2::Route").values()}
    assert keys == {"GET /dashboard", "POST /sim/signup", "POST /sim/answer", "GET /sim/inbox"}


def test_bucket_locked_down(t):
    t.has_resource_properties("AWS::S3::Bucket", {"PublicAccessBlockConfiguration": {
        "BlockPublicAcls": True, "BlockPublicPolicy": True, "IgnorePublicAcls": True, "RestrictPublicBuckets": True}})
    t.has_resource_properties("Custom::S3AutoDeleteObjects", {})


def _tags(props):
    tags = props.get("Tags")
    if isinstance(tags, dict):
        return tags
    return {x["Key"]: x["Value"] for x in tags or []}


def test_all_taggable_resources_tagged(t):
    for typ in ("AWS::DynamoDB::Table", "AWS::S3::Bucket", "AWS::Lambda::Function", "AWS::StepFunctions::StateMachine",
                "AWS::SNS::Topic", "AWS::Amplify::App", "AWS::IAM::Role", "AWS::ApiGatewayV2::Api"):
        res = t.find_resources(typ)
        assert res, typ
        for lid, r in res.items():
            if lid.startswith("Custom"):  # CDK-internal custom-resource provider functions are untaggable
                continue
            assert _tags(r["Properties"]).get("project") == "paala", (typ, lid)


def test_nothing_always_on(t):
    for typ in ("AWS::EC2::NatGateway", "AWS::EC2::Instance", "AWS::RDS::DBInstance", "AWS::RDS::DBCluster",
                "AWS::SageMaker::Endpoint", "AWS::SageMaker::EndpointConfig", "AWS::EC2::VPC"):
        assert not t.find_resources(typ), typ


def test_state_machines_and_alarm(t):
    assert len(t.find_resources("AWS::StepFunctions::StateMachine")) == 2
    t.has_resource_properties("AWS::CloudWatch::Alarm", {"MetricName": "ExecutionsFailed", "Threshold": 1})
    t.has_output("ApiUrl", {})
    t.has_output("BucketName", {})
