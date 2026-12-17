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
| Calls per farmer per season, crop-mix weighted | **All 92 grid points: 0.85 alerts + 0.85 feedback after alerts + 0.27 random checks = 1.97.** **Sri Ganganagar pilot points: 1.08 + 1.08 + 0.33 = 2.49.** Both exclude the sign-up call. Mix used: mustard 40%, potato 20%, chickpea 15%, vegetables 25% (the demo seed's mix, `scripts/demo_seed.py`; the real mix is unknown). | `docs/call-volume.json` (leave-one-winter-out probabilities, 9 winters) |
| Feedback call after each alert | 1 per alert | `docs/contracts.md` |
| Random check policy | Only for uncalled farmers whose PIN had a near miss, 0.05 <= P(frost) < their crop threshold; 10% of those are sampled; at most one per farmer per 14 nights; none on warm nights | `docs/contracts.md` (`morning.handler`), `docs/call-volume.json` |
| Sign-up call | 1 per farmer, 45 seconds | task brief |
| Alert call length | 20 seconds | task brief. The Hindi alert prompt repeats itself, so real audio may be longer. TODO(verify) against the real prompt audio |
| Feedback and random-check call length | 10 seconds | task brief. TODO(verify) |
| Every placed call is answered and billed | yes (upper bound; unanswered calls may not bill, not checked) | assumption |
| Voice service billing | per second, 10-second minimum | Connect appendix |
| Telephony billing | per second, **60-second minimum per outbound interaction**: every call here is under 60 s, so each bills one minute | Connect appendix |
| Sign-up direction | treated as one call at the same 60-second minimum; the inbound rate is also unknown | assumption. TODO(verify) how the missed-call sign-up works in Connect |

### Result

| Per farmer per season | All points | Pilot points |
|---|---|---|
| Alert calls | 0.85 | 1.08 |
| Feedback after alerts | 0.85 | 1.08 |
| Random checks | 0.27 | 0.33 |
| Sign-up call | 1 | 1 |
| **Total calls** | **2.97** | **3.49** |
| Voice-service seconds (20 s, 10 s, 45 s) | 73 s = 1.22 min | 81 s = 1.34 min |
| Telephony minutes billed (60 s minimum each) | 2.97 | 3.49 |
| **Connect voice service at $0.038/min** | **$0.046** | **$0.051** |
| Connect voice service at $0.018/min (Basic) | $0.022 | $0.024 |
| Telephony | 2.97 min x T | 3.49 min x T |

**T, the India outbound telephony rate per minute, could not be found, so the total is a formula:**

- Cost per farmer per season = **$0.046 + 2.97 x T** (all points) or **$0.051 + 3.49 x T** (pilot), plus about
  $0.0002 per farmer of other AWS services (section 3).
- Each $0.01 per minute of T adds $0.030 (all points) or $0.035 (pilot).
- For illustration only, not a quote: T = $0.02, $0.04, $0.08 per minute gives $0.11, $0.17, $0.28 (all points) and
  $0.12, $0.19, $0.33 (pilot).

Observations from the arithmetic:

- Random checks are now about 14% of the alert, feedback and check calls (0.27 of 1.97; 0.33 of 2.49). They were
  about 78% under the earlier "10% of every uncalled farmer, every night" rule (7.5 random calls per farmer per
  season). Restricting checks to near-miss PINs cut the call volume by about a factor of three and the voice charge
  from $0.105 to $0.051 (pilot).
- The sign-up call is now a large part of the total: 1 of 3.49 calls, and 45 of 81 voice seconds.
- The 60-second telephony minimum means shortening the prompts below a minute does not reduce the telephony part.
- Pickup is not modelled. The demo assumes 75% pick up (`scripts/demo_seed.py`); the real figure is unknown.
- Call volumes come from 8 pilot points (92 for all points) and 9 winters of reanalysis-based labels, not field data.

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
run, two runs a day; 1.5 s average Lambda duration at 256 MB on Arm; 3 DynamoDB writes per call item. Call items per
1,000 farmers per season: 1,969 (all points, 0.85 + 0.85 + 0.27, times 1,000).

| Item | All points | Basis |
|---|---|---|
| Step Functions | $0.14 | about 5,000 transitions x $0.0000285 |
| Lambda | $0.02 | about 3,000 invocations, Arm, 256 MB |
| DynamoDB writes | $0.004 | 3 x 1,969 x $0.71 per million |
| Polly | $0.012 once | 766 characters in `flows/prompts_hi.json` x $16 per million, if every prompt is synthesised once (before free tier) |
| **Total, excluding Connect** | **about $0.16 per 1,000 farmers, $0.0002 per farmer** | |

### SageMaker training

$0.121 per hour for one ml.m5.large. A job's length has not been measured here; a 10-minute job would cost about $0.02
(arithmetic). No endpoint is created, so there is no hosting charge.

## 4. Scaling (all-points call volume, 2.97 calls per farmer)

Connect voice service at $0.038 per minute; the telephony part stays as the unknown multiplier.

| Farmers | Calls per season | Connect voice service | Telephony | Other AWS (est.) |
|---|---|---|---|---|
| 300 (demo seed size) | 891 | $14 | 891 min x T | $0.07 |
| 1,000 | 2,969 | $46 | 2,969 min x T | $0.16 |
| 100,000 | 296,929 | $4,635 | 296,929 min x T | $13 |

The 100,000 line is multiplication by the unit rates. It is not a statement that the current code runs at that size:
`morning.handler` and `select_calls.handler` read whole tables with a scan, and Step Functions has limits on state
payload size and Map concurrency that the current design (`MaxConcurrency 5`, the list passed in the state) would hit
well before 100,000 farmers. TODO(verify): the exact Step Functions limits. A larger deployment needs a queue and
per-farmer fan-out. Connect charges dominate either way, and any telephony rate above about $0.015 per minute makes
telephony the larger part.
