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

## Cost while deployed (estimates)

Nothing is always-on and everything is pay-per-use, so an idle stack costs close to zero. Estimates for a pilot of a
few hundred farmers, one nightly and one morning run:

| Item | Basis | Rough per day |
|---|---|---|
| Lambda, DynamoDB on-demand, S3, API Gateway HTTP, Step Functions Standard, Scheduler | tens of thousands of requests or state transitions at most; fractions of a cent per 1,000 | < $0.05 |
| CloudWatch dashboard | first 3 dashboards free, then $3/month each | $0 (one dashboard) |
| CloudWatch custom metrics + 1 alarm | about $0.30 per custom metric per month beyond free tier, $0.10 per alarm per month | ~$0.05 |
| Amplify Hosting (manual deploy) | storage and data transfer have small free tier | < $0.05 |
| Budgets | first 2 budgets free | $0 |
| SNS email | first 1,000 email notifications free | $0 |
| Amazon Connect calls (Saturday only) | per-minute voice usage plus telephony per minute, roughly $0.018 + telephony charge per minute; ~40 calls x 1 min | ~$1 to $5 (largest item; check telephony rate to India) |
| SageMaker training job (if run) | billed per instance second, e.g. ml.m5.large about $0.12/hour | < $0.50 per run |

Total estimate: about $0.20 per day in simulator mode; a few dollars on a day with real Connect calls. These are
estimates from public pricing and the pricing may have changed; confirm on the pages below before relying on them:
- Lambda: https://aws.amazon.com/lambda/pricing/
- DynamoDB: https://aws.amazon.com/dynamodb/pricing/on-demand/
- Step Functions: https://aws.amazon.com/step-functions/pricing/
- API Gateway: https://aws.amazon.com/api-gateway/pricing/
- CloudWatch: https://aws.amazon.com/cloudwatch/pricing/
- Amplify: https://aws.amazon.com/amplify/pricing/
- Budgets: https://aws.amazon.com/aws-cost-management/aws-budgets/pricing/
- Connect: https://aws.amazon.com/connect/pricing/
- SageMaker: https://aws.amazon.com/sagemaker/pricing/

The budget sends alerts at $10, $25 and $50 actual monthly spend (alerts only, it does not stop anything).
