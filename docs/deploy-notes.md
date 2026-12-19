# Paala deploy notes (AWS CDK, Python)

Everything lives in `infra/` (stack: `infra/paala_infra/stack.py`). One stack, `PaalaStack`, env-agnostic: account and
region come from your AWS profile at deploy time. Every resource gets tag `project=paala`.

**Live deployment (19 Dec 2026):** region `ap-southeast-2` (Sydney), because the student AWS project only allows that
region. Dashboard https://main.d386j5dntxgc8c.amplifyapp.com , phone simulator at `/phone`. `cdk deploy` took 101 s.
The nightly (17:30 IST) and morning (08:00 IST) schedules are enabled and `CALL_MODE=simulator`. The real nightly run on
19 Dec succeeded, placed 0 calls, and the highest P(frost) was about 0.3% (a warm December). Amazon Connect is not used
(see below).

## Prerequisites

1. AWS CLI v2 and credentials for the project's region: `aws login --region ap-southeast-2`, then
   `aws sts get-caller-identity`.
2. Node 22, Python 3 and uv. One-time setup in `infra/`:
   ```
   cd infra
   npm install
   uv venv .venv && uv pip install -r requirements.txt --python .venv/Scripts/python.exe
   ```
   (`cdk.json` runs `.venv\Scripts\python.exe`; on macOS or Linux change it to `.venv/bin/python`.)
3. Bootstrap once per account and region: `npx cdk bootstrap`.
4. Use a region where Amplify, Scheduler and Budgets work and your account's policies allow the services (here Sydney).

## Deploy

From the repository root, `uv run python tasks.py deploy` exports the model (`ml.export`), copies `model.json` into
`functions/` and runs `npx cdk deploy --all --require-approval never` in `infra/`. That creates the schedules
**disabled**. Enable them with a context flag, run from `infra/`:

```
npx cdk deploy -c schedules=on -c alert_email=you@example.com
python deploy_web.py        # builds web/ with VITE_API_URL and uploads it to Amplify (manual deployment)
```

Then load the simulated farmers and the replayed January 2026 nights, and run a night:

```
uv run python tasks.py demo-seed                     # writes .paala_local/state.json
uv run python scripts/seed_aws.py                    # copies it into the deployed tables and bucket; --reset first deletes ALL items in the four tables
bash scripts/run_night.sh nightly 2026-01-13         # replay a night through Step Functions, waits, prints the execution id
bash scripts/run_night.sh morning 2026-01-13         # the next morning's feedback calls
bash scripts/run_night.sh nightly                    # tonight, with the live forecast
```

Re-running the same night does not call anyone twice (conditional write on the Calls table).
Sign-up and answers go through the browser phone at `/phone`.

`alert_email` is used for the budget and alarm notifications only and is never stored in the repo; SNS sends a
confirmation mail you must click.

Contexts (all optional, `-c key=value`):

| Context | Default | Effect |
|---|---|---|
| `alert_email` | none | Email subscribed to the alert SNS topic and to the budget alerts |
| `schedules` | off | `on` creates the two EventBridge schedules ENABLED |
| `call_mode` | `simulator` | `connect` makes `call.handler` use Amazon Connect |
| `connect` | off | `on` adds `connect:StartOutboundVoiceContact` to the call Lambda |
| `connect_instance_id`, `connect_flow_id`, `connect_source_number` | empty | Passed as `CONNECT_INSTANCE_ID`, `CONNECT_FLOW_ID`, `CONNECT_SOURCE_NUMBER` env vars |

Stack outputs: `ApiUrl`, `AmplifyAppId`, `AmplifyDefaultDomain` (site URL is `https://main.<domain>`), `BucketName`,
`NightlyStateMachineArn`, `MorningStateMachineArn`, `SageMakerRoleArn`, `AlertTopicArn`.

## Prompts

`flows/prompts_hi.json` holds the 8 fixed Hindi prompts. Amazon Polly (Kajal, neural, hi-IN) generated all eight as MP3s
in `web/public/audio/`; the browser phone plays them. Audio lengths (summed MP3 frames): alert 17.2 s, morning question
8.0 s, thanks 5.0 s, welcome 6.3 s, crop 6.9 s, sign-up done 10.5 s, invalid PIN 5.2 s, invalid key 2.7 s.

## SageMaker

`ml/sagemaker_job.py` is written but has not run. The account's quota for ml.m5.large training is 0 and an increase
request is pending. The deployed `model.json` was trained locally with the same `ml/train.py` code. The stack creates a
SageMaker role and no endpoint.

## Destroy

```
uv run python tasks.py destroy        # npx cdk destroy --all --force, in infra/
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

## Amazon Connect (production path, not used today)

Every Connect call is denied by an organisation service control policy on this AWS account, so Connect has never placed
or received a call here. **Not built or exported:** the Connect instance, the phone number, and the contact flows (the
outbound flow that plays `prompts/<id>.mp3` and invokes `answer.handler`). **Untested:** whether an Indian number can be
claimed, whether Connect can call Indian mobiles, the telephony rate, and how the missed-call sign-up would be wired. The
code path exists: with `CALL_MODE=connect` `call.handler` calls `connect:StartOutboundVoiceContact` (IAM statement and env
vars come from `-c connect=on -c connect_instance_id=... -c connect_flow_id=... -c connect_source_number=...`). The browser
phone runs the same handlers through `deliver_call()`.

## Cost while deployed

Full derivation, rates, sources and dates: `docs/costs.md` (rates fetched 2026-12-17 and 2026-12-19; deployed in Sydney, Mumbai shown as the production estimate). Summary:

- Idle stack: nothing is always-on. Without any free tier the fixed items are one CloudWatch alarm ($0.10 per month)
  and four custom metrics ($0.30 per metric-month each), about $0.04 per day; $0 inside the CloudWatch free tier.
  Amplify Basic is $0 per month; Budgets monitoring is free; the first three CloudWatch dashboards are free.
- Simulator mode, a few hundred farmers: Step Functions, Lambda and DynamoDB add up to well under $0.01 per day at
  Sydney prices (Step Functions $0.000025 per transition, Lambda Arm $0.0000133334 per GB-second, DynamoDB $0.71 per
  million writes). This is an estimate from the unit rates, not a measured bill.
- Amazon Connect (not used today): voice service $0.038 per minute (billed per second, 10-second minimum), plus telephony.
  Outbound telephony is billed per second with a 60-second minimum per call, so every short call bills one minute. The
  **India outbound telephony rate and India number fee were not found** on AWS's pages; check them in the console or
  the AWS pricing calculator before placing calls. Earlier text in this file gave "about $0.018 plus telephony"; that
  was an unverified figure from memory and has been removed ($0.018 is the Customer Basic voice rate).
- SageMaker training, ml.m5.large: $0.144 per hour in Sydney ($0.121 in Mumbai). No job has run.
- The budget in the stack sends alerts at $10, $25 and $50 actual monthly spend (alerts only, it does not stop anything).

Pricing pages:
- https://aws.amazon.com/connect/pricing/ and https://aws.amazon.com/products/connect/customer/pricing/appendix/
- https://aws.amazon.com/lambda/pricing/ , https://aws.amazon.com/step-functions/pricing/
- https://aws.amazon.com/dynamodb/pricing/on-demand/ , https://aws.amazon.com/api-gateway/pricing/
- https://aws.amazon.com/cloudwatch/pricing/ , https://aws.amazon.com/amplify/pricing/
- https://aws.amazon.com/aws-cost-management/aws-budgets/pricing/ , https://aws.amazon.com/sagemaker/pricing/
