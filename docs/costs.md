# Paala costs

Fetched 2026-12-17. Prices are USD. Every rate below has a source; where a rate could not be found it says so and
the calculation keeps it as a named variable instead of a guess. Nothing here was measured on a deployed stack
(no real Connect calls had been placed when this was written).

## 1. Rates used

Two kinds of source:

- Pricing pages fetched with a web fetch tool (page text, so tables that load by script were sometimes missing).
- The AWS Price List files for Asia Pacific (Mumbai), `ap-south-1`:
  `https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/<ServiceCode>/current/ap-south-1/index.json`.
  These are AWS's own machine-readable price lists. The publication date of each file is given.

| Service | Rate used (ap-south-1 unless stated) | Source (fetched 2026-12-17) |
|---|---|---|
| Amazon Connect, voice service | **$0.038 per voice minute** (Connect Customer), billed per second with a 10-second minimum. "Customer Basic" lists $0.018 per minute. The Mumbai price list shows `end-customer-mins` at $0.018 and an "AI voice minutes" line at $0.038. This document uses $0.038 and shows $0.018 as the low case. | https://aws.amazon.com/connect/pricing/ ; https://aws.amazon.com/products/connect/customer/pricing/appendix/ (notes on billing increments); price list `AmazonConnect`, published 2026-12-16 |
| Amazon Connect, telephony | **Not found.** The pricing page says "standard telephony rates apply" and points to a Global Telephony section whose country tables did not come through in the fetch, and the Price List files carry no telephony lines. No India outbound per-minute rate and no India number (DID or toll-free) monthly fee could be read. Billing rule found in the appendix: outbound calls are charged per second with a **60-second minimum per interaction**. | https://aws.amazon.com/products/connect/customer/pricing/appendix/ |
| Amazon Connect, other | Outbound campaigns voice is $0.045 per minute (Customer), $0.025 plus $0.005 per call attempt (Basic). Not used: Paala starts calls with `StartOutboundVoiceContact` from a Lambda, not with Outbound Campaigns. | same appendix page |
| Amazon Polly | Neural **$16 per million characters**; standard $4 per million. Free tier: 1 million neural characters per month for the first 12 months. | https://aws.amazon.com/polly/pricing/ ; price list `AmazonPolly`, published 2026-10-22 |
| AWS Lambda | Requests **$0.20 per million**. Arm duration **$0.0000133334 per GB-second** (first tier). Free tier 1 million requests and 400,000 GB-s per month. | https://aws.amazon.com/lambda/pricing/ (free tier, US request price); price list `AWSLambda`, published 2026-12-10 |
| AWS Step Functions (Standard) | **$0.0000285 per state transition**. Free tier 4,000 transitions per month. (US East is $0.000025.) | price list `AmazonStates`, published 2026-12-10; https://aws.amazon.com/step-functions/pricing/ (free tier) |
| DynamoDB on-demand | **$0.71 per million write request units, $0.1425 per million read request units**; storage $0.285 per GB-month after the first 25 GB-months free. | price list `AmazonDynamoDB`, published 2026-12-10; https://aws.amazon.com/dynamodb/pricing/on-demand/ (page did not list Mumbai) |
| API Gateway HTTP API | **$1.05 per million requests** (first 300 million). Free tier 1 million calls per month for 12 months. | price list `AmazonApiGateway`, published 2026-12-10; https://aws.amazon.com/api-gateway/pricing/ |
| Amazon S3 Standard | **$0.025 per GB-month** (first 50 TB); $0.005 per 1,000 PUT/COPY/POST/LIST; $0.004 per 10,000 GET. | price list `AmazonS3`, published 2026-12-14 |
| EventBridge Scheduler | **$1.00 per million invocations**, 14 million free per month. (The page gives this in a worked example, not as a standalone rate; no Mumbai price file was found.) | https://aws.amazon.com/eventbridge/pricing/ |
| Amplify Hosting | Basic plan **$0 per month** with a 100 GB allowance and "up to 25 apps". The Mumbai price list also has pay-as-you-go lines: storage $0.023 per GB, data out $0.15 per GB, build $0.01 per minute. | https://aws.amazon.com/amplify/pricing/ ; price list `AWSAmplify`, published 2026-09-11 |
| CloudWatch | Custom metric **$0.30 per metric-month** (first 10,000); standard alarm **$0.10 per alarm-month**; log ingestion **$0.67 per GB** (Standard class, Mumbai). Free tier: 10 metrics, 10 alarms, 3 dashboards, 5 GB of logs. **Dashboard price beyond the 3 free: not found.** | price list `AmazonCloudWatch`, published 2026-12-11; https://aws.amazon.com/cloudwatch/pricing/ |
| SageMaker training | **ml.m5.large $0.121 per hour** in Mumbai. | price list `AmazonSageMaker`, published 2026-12-16 |
| Budgets | Monitoring and notifications free; first 2 action-enabled budgets free. Paala's budget has no action. | https://aws.amazon.com/aws-cost-management/aws-budgets/pricing/ |
| SNS email | **Not found** (the pricing page text did not list email). | https://aws.amazon.com/sns/pricing/ |

## 2. Cost per farmer per season (1 December to 15 February, 77 nights)

### Assumptions

| Item | Value | Source |
|---|---|---|
| Alert calls per farmer per season | 1.49 (call at P >= 0.2) or 0.75 (P >= 0.3). These are the Sri Ganganagar pilot-point figures, "calls per farmer per season". Crops use 0.20 (potato, vegetables) or 0.30 (mustard, chickpea), so a real mix lies between the two. | `docs/results.md`, section 6, pilot table, 9 winters leave-one-winter-out |
| Feedback call after each alert | 1 per alert call (everyone called gets asked next morning) | `docs/contracts.md`, `functions/morning.py` |
| Random feedback sample | 10% of the farmers *not* called that night, every night: 0.10 x (77 - alerts) = 7.55 calls (A = 1.49) or 7.63 (A = 0.75) per farmer per season | `functions/morning.py` (`FEEDBACK_SAMPLE`, per-night sample of the uncalled) |
| Sign-up call | 1 per farmer, 45 seconds | task brief |
| Alert call length | 20 seconds | task brief. The Hindi alert prompt repeats itself, so the real audio may be longer; measure it once the Polly audio exists. TODO(verify) |
| Feedback call length | 10 seconds | task brief. TODO(verify) against the real prompt audio |
| Every placed call is answered and billed | yes (upper bound; unanswered calls may not bill, not checked) | assumption |
| Voice service billing | per second, 10-second minimum: 20 s, 10 s and 45 s are billed as they are | Connect appendix |
| Telephony billing | per second, **60-second minimum per outbound interaction**: every call here (all under 60 s) bills one full minute | Connect appendix |
| Sign-up direction | treated as one call billed at the same 60-second minimum; the inbound rate is also unknown | assumption. TODO(verify) how the missed-call sign-up is implemented in Connect |

### Result

Per farmer per season:

| | A = 1.49 (P >= 0.2) | A = 0.75 (P >= 0.3) |
|---|---|---|
| Alert calls | 1.49 | 0.75 |
| Feedback calls after alerts | 1.49 | 0.75 |
| Random-sample feedback calls | 7.55 | 7.63 |
| Sign-up call | 1 | 1 |
| **Total calls** | **11.53** | **10.13** |
| Voice-service seconds (20 s, 10 s, 45 s) | 165 s = 2.75 min | 144 s = 2.40 min |
| Telephony minutes billed (60 s minimum each) | 11.53 | 10.13 |
| **Connect voice service at $0.038/min** | **$0.105** | **$0.091** |
| Connect voice service at $0.018/min (Basic) | $0.050 | $0.043 |
| Telephony | 11.53 min x T | 10.13 min x T |

**T, the India outbound telephony rate per minute, could not be found, so the total is stated as a formula:**

- Cost per farmer per season = $0.105 + 11.53 x T (A = 1.49), or $0.091 + 10.13 x T (A = 0.75), plus about $0.001 of infrastructure (section 3).
- Each $0.01 per minute of T adds $0.115 (A = 1.49) or $0.101 (A = 0.75).
- For reference only, not a quote: if T were $0.02, $0.04 or $0.08 per minute the total would be $0.34, $0.57 or $1.03 (A = 1.49) and $0.29, $0.50 or $0.90 (A = 0.75).

Observations from the arithmetic:

- Calls are the cost. Roughly 78% of all calls are the random 10% feedback sample, not the frost alerts. With the sample switched off the pilot would make 3.98 calls (A = 1.49) or 2.5 calls (A = 0.75) per farmer, and voice-service cost would be $0.057 or $0.043. The sample is what keeps answers coming from villages that were not warned, so it is a design choice that sets the price; a lower fraction (for example 3%) is a one-line config change (`FEEDBACK_SAMPLE`).
- The 60-second telephony minimum means shortening the prompts below a minute does not reduce the telephony part.
- Pickup is not modelled. The simulated demo assumes 75% pick up (`scripts/demo_seed.py`); a real figure is unknown.
- These alert counts come from 8 grid points and 9 winters of reanalysis-based labels (see the limitations in `docs/results.md`), not from field data.

## 3. Infrastructure

### Fixed, per day while deployed

Nothing is always-on. A stack that is deployed but idle costs:

| Item | Without any free tier | Basis |
|---|---|---|
| 1 CloudWatch alarm | $0.10 per month = $0.003 per day | alarm rate above; one alarm in `infra/paala_infra/stack.py` |
| 4 custom metrics (CallsPlaced, CallsFailed, FeedbackAnswers, PipelineRuns) | $1.20 per month = $0.04 per day | $0.30 per metric-month; `functions/record.py` |
| 1 CloudWatch dashboard | $0 (3 free) | CloudWatch page |
| DynamoDB, S3, Lambda, Step Functions, Scheduler, API Gateway, Amplify Basic, Budgets | about $0 when idle | pay-per-use; Amplify Basic $0 |
| **Total** | **about $0.04 per day (about $1.30 per month)**, and $0 inside the CloudWatch free tier (10 metrics, 10 alarms) | |

Not included because no rate was found: the Amazon Connect phone number monthly fee for an India number, SNS email,
CloudWatch dashboards beyond three.

### Variable, per 1,000 farmers per season

Estimate from unit rates and stated guesses, not a measurement: 2 Step Functions transitions per Map item plus 7 per
run, two runs a day; 1.5 s average Lambda duration at 256 MB on Arm; 3 DynamoDB writes per call item.

| Item | A = 1.49 | Basis |
|---|---|---|
| Call items per 1,000 farmers per season | 10,531 | (1.49 + 9.04) x 1,000 |
| Step Functions | $0.63 | 22,140 transitions x $0.0000285 |
| Lambda | $0.06 | 10,531 + 1,078 invocations |
| DynamoDB writes | $0.02 | 3 x 10,531 x $0.71 per million |
| Polly | $0.012 once | 766 characters in `flows/prompts_hi.json` x $16 per million, if every prompt is synthesised once (before free tier) |
| **Total, excluding Connect** | **about $0.7 per 1,000 farmers, $0.0007 per farmer** | |

### SageMaker training

$0.121 per hour for one ml.m5.large. A job's length has not been measured here; a 10-minute job would cost about $0.02
(arithmetic). No endpoint is created, so there is no hosting charge.

## 4. Scaling

Connect voice service uses $0.038 per minute; the telephony part is shown as the unknown multiplier. Infrastructure uses
the estimate above (0.0007 dollars per farmer), plus the fixed cost.

| Farmers | Calls per season (A = 1.49) | Connect voice service | Telephony | Infrastructure (est.) |
|---|---|---|---|---|
| 300 (demo seed size) | 3,459 | $31 | 3,459 min x T | $0.2 |
| 1,000 | 11,531 | $105 | 11,531 min x T | $0.7 |
| 100,000 | 1,153,100 | $10,463 | 1,153,100 min x T | $70 |

The 100,000 line is multiplication by the unit rates. It is not a statement that the current code runs at that size:
`morning.handler` and `select_calls.handler` read whole tables with a scan, and Step Functions has limits on state
payload size and Map concurrency that the current design (`MaxConcurrency 5`, the list passed in the state) would hit
well before 100,000 farmers. TODO(verify): the exact Step Functions limits. A larger deployment needs a queue and
per-farmer fan-out. Pilot cost in total is dominated by Connect either way. Any telephony rate above about $0.01 per
minute makes telephony the larger part.
