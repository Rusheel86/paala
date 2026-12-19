"""Paala: one small, nothing-always-on serverless stack (see docs/deploy-notes.md)."""
from pathlib import Path

from aws_cdk import (
    CfnOutput,
    Duration,
    RemovalPolicy,
    Stack,
    aws_amplify as amplify,
    aws_apigatewayv2 as apigw,
    aws_apigatewayv2_integrations as apigw_int,
    aws_budgets as budgets,
    aws_cloudwatch as cw,
    aws_cloudwatch_actions as cw_actions,
    aws_dynamodb as ddb,
    aws_iam as iam,
    aws_lambda as _lambda,
    aws_logs as logs,
    aws_s3 as s3,
    aws_s3_deployment as s3deploy,
    aws_scheduler as scheduler,
    aws_sns as sns,
    aws_sns_subscriptions as subs,
    aws_stepfunctions as sfn,
    aws_stepfunctions_tasks as tasks,
)
from constructs import Construct

ROOT = Path(__file__).resolve().parent.parent.parent  # repo root
PLACEHOLDER = Path(__file__).resolve().parent.parent / "_placeholder"
NAMESPACE = "Paala"

HANDLERS = {  # logical name -> (handler string, timeout seconds)
    "Fetch": ("fetch.handler", 120),
    "Recalibrate": ("recalibrate.handler", 60),
    "Score": ("score.handler", 60),
    "Select": ("select_calls.handler", 60),
    "Call": ("call.handler", 30),
    "Record": ("record.handler", 60),
    "Morning": ("morning.handler", 60),
    "Answer": ("answer.handler", 15),
    "Api": ("api.handler", 15),
}


def _ctx(scope: Construct, key: str, default: str = "") -> str:
    v = scope.node.try_get_context(key)
    return default if v is None else str(v)


class PaalaStack(Stack):
    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        call_mode = _ctx(self, "call_mode", "simulator")
        schedules_on = _ctx(self, "schedules") == "on"
        connect_on = _ctx(self, "connect") == "on"
        alert_email = _ctx(self, "alert_email")

        # ---------------- DynamoDB (on-demand, destroyed with the stack) ----------------
        def table(name: str, pk: str, sk: str | None = None) -> ddb.Table:
            return ddb.Table(
                self, name,
                partition_key=ddb.Attribute(name=pk, type=ddb.AttributeType.STRING),
                sort_key=ddb.Attribute(name=sk, type=ddb.AttributeType.STRING) if sk else None,
                billing_mode=ddb.BillingMode.PAY_PER_REQUEST,
                removal_policy=RemovalPolicy.DESTROY,
            )

        farmers = table("Farmers", "farmer_id")
        farmers.add_global_secondary_index(
            index_name="by_pincode",
            partition_key=ddb.Attribute(name="pincode", type=ddb.AttributeType.STRING),
            projection_type=ddb.ProjectionType.ALL,
        )
        risk = table("Risk", "pincode", "night")
        calls = table("Calls", "farmer_id", "sk")
        feedback = table("Feedback", "pincode", "sk")
        all_tables = [farmers, risk, calls, feedback]

        # ---------------- S3 ----------------
        bucket = s3.Bucket(
            self, "DataBucket",
            block_public_access=s3.BlockPublicAccess.BLOCK_ALL,
            encryption=s3.BucketEncryption.S3_MANAGED,
            enforce_ssl=True,
            removal_policy=RemovalPolicy.DESTROY,
            auto_delete_objects=True,
        )
        export_dir = ROOT / "ml" / "export"
        s3deploy.BucketDeployment(  # prune=False: Lambdas write model/calibration.json at run time
            self, "DeployModel",
            sources=[s3deploy.Source.asset(str(export_dir if export_dir.is_dir() else PLACEHOLDER))],
            destination_bucket=bucket, destination_key_prefix="model", prune=False,
        )
        flows_dir = ROOT / "flows"
        s3deploy.BucketDeployment(  # prune=False: Polly mp3 cache lives in prompts/ too
            self, "DeployPrompts",
            sources=[s3deploy.Source.asset(
                str(flows_dir if flows_dir.is_dir() else PLACEHOLDER),
                exclude=["*", "!prompts_hi.json"] if flows_dir.is_dir() else [])],
            destination_bucket=bucket, destination_key_prefix="prompts", prune=False,
        )

        # ---------------- Lambda (one asset, one function per handler) ----------------
        env = {
            "TABLE_FARMERS": farmers.table_name,
            "TABLE_RISK": risk.table_name,
            "TABLE_CALLS": calls.table_name,
            "TABLE_FEEDBACK": feedback.table_name,
            "BUCKET": bucket.bucket_name,
            "METRIC_NAMESPACE": NAMESPACE,
            "CALL_MODE": call_mode,
            "CONNECT_INSTANCE_ID": _ctx(self, "connect_instance_id"),
            "CONNECT_FLOW_ID": _ctx(self, "connect_flow_id"),
            "CONNECT_SOURCE_NUMBER": _ctx(self, "connect_source_number"),
        }
        code = _lambda.Code.from_asset(
            str(ROOT / "functions"),
            exclude=["__pycache__", "*.pyc", "tests", ".pytest_cache", "*.md"],
        )
        fn: dict[str, _lambda.Function] = {}
        for name, (handler, timeout) in HANDLERS.items():
            f = _lambda.Function(
                self, f"{name}Fn",
                runtime=_lambda.Runtime.PYTHON_3_12,
                architecture=_lambda.Architecture.ARM_64,
                memory_size=256,
                timeout=Duration.seconds(timeout),
                handler=handler,
                code=code,
                environment=env,
                log_group=logs.LogGroup(self, f"{name}Logs", retention=logs.RetentionDays.ONE_WEEK,
                                        removal_policy=RemovalPolicy.DESTROY),
            )
            for t in all_tables:
                t.grant_read_write_data(f)
            bucket.grant_read_write(f)
            fn[name] = f
        fn["Record"].add_to_role_policy(iam.PolicyStatement(
            actions=["cloudwatch:PutMetricData"], resources=["*"],
            conditions={"StringEquals": {"cloudwatch:namespace": NAMESPACE}},
        ))
        if connect_on:  # Saturday: -c connect=on
            iid = _ctx(self, "connect_instance_id")
            fn["Call"].add_to_role_policy(iam.PolicyStatement(
                actions=["connect:StartOutboundVoiceContact"],
                resources=[f"arn:{self.partition}:connect:{self.region}:{self.account}:instance/{iid}/contact/*"
                           if iid else "*"],
            ))

        # ---------------- Step Functions ----------------
        def invoke(name: str, state_id: str) -> tasks.LambdaInvoke:
            return tasks.LambdaInvoke(self, state_id, lambda_function=fn[name], payload_response_only=True)

        def call_map(state_id: str) -> sfn.Map:  # call.handler takes one flat item as its event
            m = sfn.Map(self, state_id, items_path="$", max_concurrency=5)
            call = invoke("Call", f"{state_id}Call")
            call.add_retry(
                errors=["Lambda.ServiceException", "Lambda.AWSLambdaException",
                        "Lambda.SdkClientException", "Lambda.TooManyRequestsException", "States.TaskFailed"],
                interval=Duration.seconds(2), backoff_rate=2.0, max_attempts=4, jitter_strategy=sfn.JitterType.FULL,
            )
            call.add_catch(  # one farmer's failure must not kill the whole night
                sfn.Pass(self, f"{state_id}CallFailed", parameters={"status": "failed"}),
                errors=["States.ALL"],
            )
            m.item_processor(call)
            return m

        nightly_def = (
            invoke("Recalibrate", "Recalibrate")
            .next(invoke("Fetch", "Fetch"))
            .next(invoke("Score", "Score"))
            .next(invoke("Select", "Select"))
            .next(call_map("CallEach"))
            .next(invoke("Record", "Record"))
        )
        morning_def = (
            invoke("Morning", "Morning")
            .next(call_map("FeedbackEach"))  # morning.handler sets message_id="feedback" on each item
            .next(invoke("Record", "MorningRecord"))
        )
        nightly = sfn.StateMachine(
            self, "NightlyMachine", definition_body=sfn.DefinitionBody.from_chainable(nightly_def),
            timeout=Duration.minutes(30), removal_policy=RemovalPolicy.DESTROY,
        )
        morning = sfn.StateMachine(
            self, "MorningMachine", definition_body=sfn.DefinitionBody.from_chainable(morning_def),
            timeout=Duration.minutes(30), removal_policy=RemovalPolicy.DESTROY,
        )

        # ---------------- EventBridge Scheduler (DISABLED unless -c schedules=on) ----------------
        sched_role = iam.Role(self, "SchedulerRole", assumed_by=iam.ServicePrincipal("scheduler.amazonaws.com"))
        for sm in (nightly, morning):
            sm.grant_start_execution(sched_role)
        state = "ENABLED" if schedules_on else "DISABLED"
        for sid, sm, cron in (("NightlySchedule", nightly, "cron(30 17 * * ? *)"),
                              ("MorningSchedule", morning, "cron(0 8 * * ? *)")):
            scheduler.CfnSchedule(
                self, sid, state=state, schedule_expression=cron,
                schedule_expression_timezone="Asia/Kolkata",
                flexible_time_window=scheduler.CfnSchedule.FlexibleTimeWindowProperty(mode="OFF"),
                target=scheduler.CfnSchedule.TargetProperty(
                    arn=sm.state_machine_arn, role_arn=sched_role.role_arn,
                    input='{"source":"scheduler"}',
                ),
            )

        # ---------------- API Gateway HTTP API ----------------
        api = apigw.HttpApi(
            self, "HttpApi",
            cors_preflight=apigw.CorsPreflightOptions(
                allow_origins=["*"],
                allow_methods=[apigw.CorsHttpMethod.GET, apigw.CorsHttpMethod.POST, apigw.CorsHttpMethod.OPTIONS],
                allow_headers=["content-type"],
            ),
        )
        # public demo API: a low throttle keeps a stray script from running up the bill
        api.default_stage.node.default_child.default_route_settings = apigw.CfnStage.RouteSettingsProperty(
            throttling_rate_limit=20, throttling_burst_limit=40)
        integ = apigw_int.HttpLambdaIntegration("ApiInteg", fn["Api"])
        for path, method in (("/dashboard", apigw.HttpMethod.GET), ("/sim/signup", apigw.HttpMethod.POST),
                             ("/sim/answer", apigw.HttpMethod.POST), ("/sim/inbox", apigw.HttpMethod.GET)):
            api.add_routes(path=path, methods=[method], integration=integ)

        # ---------------- Amplify Hosting (manual deployments) ----------------
        app = amplify.CfnApp(
            self, "WebApp", name="paala-web", platform="WEB",
            custom_rules=[amplify.CfnApp.CustomRuleProperty(source="/phone", target="/index.html", status="200")],
        )
        amplify.CfnBranch(self, "WebBranch", app_id=app.attr_app_id, branch_name="main",
                          stage="PRODUCTION", enable_auto_build=False)

        # ---------------- Alerts: SNS, CloudWatch, Budgets ----------------
        topic = sns.Topic(self, "AlertTopic", display_name="Paala alerts")
        if alert_email:
            topic.add_subscription(subs.EmailSubscription(alert_email))
        topic.add_to_resource_policy(iam.PolicyStatement(
            principals=[iam.ServicePrincipal("budgets.amazonaws.com")],
            actions=["sns:Publish"], resources=[topic.topic_arn],
        ))
        alarm = cw.Alarm(
            self, "NightlyFailedAlarm",
            metric=nightly.metric_failed(period=Duration.minutes(5), statistic="Sum"),
            threshold=1, evaluation_periods=1,
            comparison_operator=cw.ComparisonOperator.GREATER_THAN_OR_EQUAL_TO_THRESHOLD,
            treat_missing_data=cw.TreatMissingData.NOT_BREACHING,
            alarm_description="Paala nightly state machine failed",
        )
        alarm.add_alarm_action(cw_actions.SnsAction(topic))

        def pm(name: str) -> cw.Metric:
            return cw.Metric(namespace=NAMESPACE, metric_name=name, statistic="Sum", period=Duration.hours(1))

        dash = cw.Dashboard(self, "Dashboard", dashboard_name="Paala", default_interval=Duration.days(3))
        dash.add_widgets(
            cw.GraphWidget(title="Calls", left=[pm("CallsPlaced"), pm("CallsFailed")], width=12),
            cw.GraphWidget(title="Feedback and pipeline runs", left=[pm("FeedbackAnswers"), pm("PipelineRuns")], width=12),
            cw.GraphWidget(
                title="State machine executions",
                left=[nightly.metric_succeeded(label="nightly ok"), nightly.metric_failed(label="nightly failed"),
                      morning.metric_succeeded(label="morning ok"), morning.metric_failed(label="morning failed")],
                width=24,
            ),
        )

        budgets.CfnBudget(
            self, "MonthlyBudget",
            budget=budgets.CfnBudget.BudgetDataProperty(
                budget_name="paala-monthly", budget_type="COST", time_unit="MONTHLY",
                budget_limit=budgets.CfnBudget.SpendProperty(amount=50, unit="USD"),
            ),
            notifications_with_subscribers=[
                budgets.CfnBudget.NotificationWithSubscribersProperty(
                    notification=budgets.CfnBudget.NotificationProperty(
                        notification_type="ACTUAL", comparison_operator="GREATER_THAN",
                        threshold=amount, threshold_type="ABSOLUTE_VALUE"),
                    subscribers=[budgets.CfnBudget.SubscriberProperty(subscription_type="SNS", address=topic.topic_arn)]
                    + ([budgets.CfnBudget.SubscriberProperty(subscription_type="EMAIL", address=alert_email)]
                       if alert_email else []),
                )
                for amount in (10, 25, 50)
            ],
        )

        # ---------------- SageMaker execution role only (no endpoints) ----------------
        sm_role = iam.Role(self, "SageMakerRole", assumed_by=iam.ServicePrincipal("sagemaker.amazonaws.com"))
        bucket.grant_read_write(sm_role)
        sm_role.add_to_policy(iam.PolicyStatement(
            actions=["ecr:GetAuthorizationToken", "ecr:BatchGetImage", "ecr:GetDownloadUrlForLayer",
                     "ecr:BatchCheckLayerAvailability", "logs:CreateLogGroup", "logs:CreateLogStream",
                     "logs:PutLogEvents", "logs:DescribeLogStreams", "cloudwatch:PutMetricData"],
            resources=["*"],
        ))

        # ---------------- Outputs ----------------
        CfnOutput(self, "ApiUrl", value=api.api_endpoint)
        CfnOutput(self, "AmplifyAppId", value=app.attr_app_id)
        CfnOutput(self, "AmplifyDefaultDomain", value=app.attr_default_domain)
        CfnOutput(self, "AmplifyBranch", value="main")
        CfnOutput(self, "BucketName", value=bucket.bucket_name)
        CfnOutput(self, "NightlyStateMachineArn", value=nightly.state_machine_arn)
        CfnOutput(self, "MorningStateMachineArn", value=morning.state_machine_arn)
        CfnOutput(self, "SageMakerRoleArn", value=sm_role.role_arn)
        CfnOutput(self, "AlertTopicArn", value=topic.topic_arn)
