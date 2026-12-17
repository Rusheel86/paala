# Paala deploy notes (AWS CDK, Python)

Everything lives in `infra/` (stack: `infra/paala_infra/stack.py`). One stack, `PaalaStack`, env-agnostic:
account and region come from your AWS profile at deploy time. Every resource gets tag `project=paala`.

## Prerequisites

1. AWS CLI v2 and credentials: `aws login` (or `aws configure sso`), then check `aws sts get-caller-identity`.
2. Node 22 + Python 3 + uv. One-time setup in `infra/`:
   ```
   cd infra
   npm install
   uv venv .venv && uv pip install -r requirements.txt --python .venv/Scripts/python.exe
   ```
   (`cdk.json` runs `.venv\Scripts\python.exe`; on macOS/Linux change it to `.venv/bin/python`.)
3. Bootstrap once per account and region (creates the CDK asset bucket and roles):
   `npx cdk bootstrap` (or `npx cdk bootstrap aws://<account>/<region>`).
4. Pick a region where Amplify, Scheduler and Budgets work (for example `ap-south-1`); export `AWS_REGION`.
5. Before deploying, `tasks.py deploy` (backend) should have copied `ml/export/model.json` into `functions/`
   and `ml/export/` should be populated; synth works without them but the model/ prefix would be empty.

## Deploy (Saturday)

```
cd infra
npx cdk deploy -c alert_email=you@example.com          # schedules stay DISABLED, CALL_MODE=simulator
python deploy_web.py                                   # builds web/ with VITE_API_URL, uploads to Amplify
```
`alert_email` is used for the budget and alarm notifications only; it is never stored in the repo. SNS sends a
confirmation mail you must click. Without it the topic exists but has no email subscriber.

Contexts (all optional, pass with `-c key=value`):

| Context | Default | Effect |
|---|---|---|
| `alert_email` | none | Email subscribed to the alert SNS topic and to the budget alerts |
| `schedules` | off | `on` creates the two EventBridge schedules ENABLED (nightly 17:30 IST, morning 08:00 IST) |
| `call_mode` | `simulator` | `connect` makes `call.handler` use Amazon Connect |
| `connect` | off | `on` adds `connect:StartOutboundVoiceContact` to the call Lambda |
| `connect_instance_id`, `connect_flow_id`, `connect_source_number` | empty | Passed as `CONNECT_INSTANCE_ID`, `CONNECT_FLOW_ID`, `CONNECT_SOURCE_NUMBER` env vars |

Run a night by hand without enabling schedules:
`aws stepfunctions start-execution --state-machine-arn <NightlyStateMachineArn output> --input "{}"`.
Stack outputs: `ApiUrl`, `AmplifyAppId`, `AmplifyDefaultDomain` (site URL is `https://main.<domain>`), `BucketName`,
`NightlyStateMachineArn`, `MorningStateMachineArn`, `SageMakerRoleArn`, `AlertTopicArn`.

Training job: launch it from a script with `SageMakerRoleArn` and the bucket (`model/` and `forecasts/`). No endpoints
are created by this stack.

## Destroy

```
cd infra
npx cdk destroy
```
Tables, the bucket (auto-delete objects) and log groups are removed with the stack. Amplify deployments go with the
app. Budgets are removed too. If the destroy fails on a non-empty bucket, empty it and retry.

## Contract notes

- Select handler is `select_calls.handler` (per updated `docs/contracts.md`).
- Env vars set on every Lambda: `TABLE_FARMERS`, `TABLE_RISK`, `TABLE_CALLS`, `TABLE_FEEDBACK`, `BUCKET`, `CALL_MODE`,
  `METRIC_NAMESPACE` (`Paala`), `CONNECT_INSTANCE_ID`, `CONNECT_FLOW_ID`, `CONNECT_SOURCE_NUMBER`.
- Step Functions pass each step's return value to the next. Fetch/Recalibrate/Score return `{"night": ...}`, Select
  and Morning return a list, the Map passes each list item unchanged as the `call.handler` event (Morning items must
  carry `message_id="feedback"`), and Record receives the array of call results. A single failing call is caught after
  retries (4 attempts, 2s backoff x2) and recorded as `{"status": "failed"}` so one farmer cannot fail the night.
- `model/` and `prompts/` deployments use `prune=False`, so the Lambda-written `model/calibration.json` and the cached
  Polly mp3s survive a redeploy. They are removed on destroy.

## Saturday: Amazon Connect step (not in the stack)

Create by hand in the console (or a later stack): a Connect instance, a claimed/outbound phone number, and the
outbound contact flow that plays `prompts/<id>.mp3` and invokes `answer.handler` (add a Lambda integration for
`answer.handler` in the instance). Then redeploy:
```
npx cdk deploy -c alert_email=you@example.com -c connect=on -c call_mode=connect \
  -c connect_instance_id=<id> -c connect_flow_id=<id> -c connect_source_number=+91XXXXXXXXXX
```
This adds the IAM statement and env vars only. Check Indian outbound calling rules and number availability for your
account first (outbound to India from a US-claimed number may need support/trust verification).

## Cost while deployed

Full derivation, rates, sources and dates: `docs/costs.md` (rates fetched 2026-12-17, region ap-south-1). Summary:

- Idle stack: nothing is always-on. Without any free tier the fixed items are one CloudWatch alarm ($0.10 per month)
  and four custom metrics ($0.30 per metric-month each), about $0.04 per day; $0 inside the CloudWatch free tier.
  Amplify Basic is $0 per month; Budgets monitoring is free; the first three CloudWatch dashboards are free.
- Simulator mode, a few hundred farmers: Step Functions, Lambda and DynamoDB add up to well under $0.01 per day at
  Mumbai prices (Step Functions $0.0000285 per transition, Lambda Arm $0.0000133334 per GB-second, DynamoDB $0.71 per
  million writes). This is an estimate from the unit rates, not a measured bill.
- Amazon Connect (Saturday): voice service $0.038 per minute (billed per second, 10-second minimum), plus telephony.
  Outbound telephony is billed per second with a 60-second minimum per call, so every short call bills one minute. The
  **India outbound telephony rate and India number fee were not found** on AWS's pages; check them in the console or
  the AWS pricing calculator before placing calls. Earlier text in this file gave "about $0.018 plus telephony"; that
  was an unverified figure from memory and has been removed ($0.018 is the Customer Basic voice rate).
- SageMaker training, ml.m5.large in Mumbai: $0.121 per hour.
- The budget in the stack sends alerts at $10, $25 and $50 actual monthly spend (alerts only, it does not stop anything).

Pricing pages:
- https://aws.amazon.com/connect/pricing/ and https://aws.amazon.com/products/connect/customer/pricing/appendix/
- https://aws.amazon.com/lambda/pricing/ , https://aws.amazon.com/step-functions/pricing/
- https://aws.amazon.com/dynamodb/pricing/on-demand/ , https://aws.amazon.com/api-gateway/pricing/
- https://aws.amazon.com/cloudwatch/pricing/ , https://aws.amazon.com/amplify/pricing/
- https://aws.amazon.com/aws-cost-management/aws-budgets/pricing/ , https://aws.amazon.com/sagemaker/pricing/
