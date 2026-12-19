# Paala costs

Fetched 2026-12-17 (Mumbai) and 2026-12-19 (Sydney). Prices are USD. Every rate below has a source; where a rate could
not be found it says so, and the calculation keeps it as a named variable instead of a guess. Nothing here is a
measured bill: Amazon Connect has never placed a call from this account (an organisation policy denies them), so the
call part is arithmetic from published rates and the backtest's call counts.

Two regions appear. The stack is **deployed in ap-southeast-2 (Sydney)** because the student AWS project only allows that
region. **Mumbai (ap-south-1) is the production estimate**, because the farmers are in India. Where the two differ, both
are shown.

## 1. Rates used

Sources: the AWS Price List files, `https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/<ServiceCode>/current/<region>/index.json`
(AWS's own machine-readable price lists; publication dates below), and the pricing pages named.

| Service | Sydney (deployed) | Mumbai (production estimate) | Source |
|---|---|---|---|
| Amazon Connect voice service | $0.038 per voice minute (Connect Customer), per second, 10 s minimum. The price list also shows $0.018 per end-customer minute in both regions, which matches the "Customer Basic" row. This document uses $0.038 and shows $0.018 as the low case. | same | https://aws.amazon.com/connect/pricing/ ; https://aws.amazon.com/products/connect/customer/pricing/appendix/ ; price list `AmazonConnect`, 2026-12-16 |
| Amazon Connect telephony | **Not found.** No India outbound per-minute rate and no India number fee could be read: the pricing page says "standard telephony rates apply", its country tables did not load, and the price list has no telephony lines. Billing rule from the appendix: outbound per second, **60-second minimum per interaction**. | same | appendix page above |
| Amazon Polly, neural | $16 per million characters | $16 | https://aws.amazon.com/polly/pricing/ ; price list `AmazonPolly`, 2026-10-22 |
| AWS Lambda, Arm | $0.20 per million requests; $0.0000133334 per GB-second | same | price list `AWSLambda`, 2026-12-10 |
| Step Functions Standard | **$0.000025** per state transition | **$0.0000285** | price list `AmazonStates`, 2026-12-10; free tier 4,000 per month (https://aws.amazon.com/step-functions/pricing/) |
| DynamoDB on-demand | $0.71 per million writes, $0.1425 per million reads, $0.285 per GB-month after 25 GB free | same | price list `AmazonDynamoDB`, 2026-12-10 |
| API Gateway HTTP API | **$1.29** per million (first 300 million) | **$1.05** | price list `AmazonApiGateway`, 2026-12-10 |
| S3 Standard | $0.025 per GB-month; $0.0055 per 1,000 PUT/LIST; $0.0044 per 10,000 GET | $0.025; $0.005; $0.004 | price list `AmazonS3`, 2026-12-14 |
| EventBridge Scheduler | $1.00 per million invocations, 14 million free per month (from a worked example on the page; no region file found) | same | https://aws.amazon.com/eventbridge/pricing/ |
| Amplify Hosting | Basic plan $0 per month. Pay-as-you-go lines: storage $0.023 per GB, data out $0.15 per GB, build $0.01 per minute | same | https://aws.amazon.com/amplify/pricing/ ; price list `AWSAmplify`, 2026-09-11 |
| CloudWatch | custom metric $0.30 per metric-month; standard alarm $0.10 per alarm-month; log ingestion $0.67 per GB. Free tier: 10 metrics, 10 alarms, 3 dashboards, 5 GB logs. Dashboard price beyond three: not found | same | price list `AmazonCloudWatch`, 2026-12-17; https://aws.amazon.com/cloudwatch/pricing/ |
| SageMaker training, ml.m5.large | **$0.144 per hour** | **$0.121 per hour** | price list `AmazonSageMaker`, 2026-12-19 (Sydney) and 2026-12-16 (Mumbai) |
| Budgets | Monitoring free; first 2 action-enabled budgets free; Paala's budget has no action | same | https://aws.amazon.com/aws-cost-management/aws-budgets/pricing/ |
| SNS email | Not found on the pricing page. Open item; the volume here is a handful of alarm emails | same | https://aws.amazon.com/sns/pricing/ |

## 2. Cost per farmer per season (1 December to 15 February, 77 nights)

### Assumptions

| Item | Value | Source |
|---|---|---|
| Calls per farmer per season, crop-mix weighted | **All 92 grid points: 0.85 alerts + 0.85 feedback after alerts + 0.27 random checks = 1.97.** **Sri Ganganagar pilot points: 1.08 + 1.08 + 0.33 = 2.49.** Both exclude the sign-up call. Mix used: mustard 40%, potato 20%, chickpea 15%, vegetables 25% (the demo seed's mix, `scripts/demo_seed.py`; the real mix is unknown). | `docs/call-volume.json` (leave-one-winter-out probabilities, 9 winters) |
| Feedback call after each alert | 1 per alert | `docs/contracts.md` |
| Random check policy | Only for uncalled farmers whose PIN had a near miss, 0.05 <= P(frost) < their crop threshold; 10% of those are sampled; at most one per farmer per 14 nights; none on warm nights | `docs/contracts.md` (`morning.handler`), `docs/call-volume.json` |
| Sign-up call | 1 per farmer, 45 seconds | Welcome 6.3 s + crop 6.9 s + done 10.5 s = 23.7 s of audio, plus typing a 6-digit PIN and a crop key; 45 s is an assumption |
| Alert call length | 20 seconds | The Polly alert audio is 17.2 s (`web/public/audio/alert.mp3`, summed MP3 frame durations); 20 s allows for pickup and hang-up |
| Feedback and random-check call length | 15 seconds | Question audio is 8.0 s and the thanks message 5.0 s (13.0 s) plus the key press |
| Every placed call is answered and billed | yes (upper bound; unanswered calls may not bill, not checked) | assumption |
| Voice service billing | per second, 10-second minimum | Connect appendix |
| Telephony billing | per second, **60-second minimum per outbound interaction**: every call here is under 60 s, so each bills one minute | Connect appendix |
| Sign-up direction | treated as one call at the same 60-second minimum. The inbound rate is also unknown, and how a missed call becomes a sign-up in Connect was never built or tested (open item) | assumption |

### Result

| Per farmer per season | All points | Pilot points |
|---|---|---|
| Alert calls | 0.85 | 1.08 |
| Feedback after alerts | 0.85 | 1.08 |
| Random checks | 0.27 | 0.33 |
| Sign-up call | 1 | 1 |
| **Total calls** | **2.97** | **3.49** |
| Voice-service seconds (20 s, 15 s, 45 s) | 79 s = 1.31 min | 88 s = 1.46 min |
| Telephony minutes billed (60 s minimum each) | 2.97 | 3.49 |
| **Connect voice service at $0.038/min** | **$0.050** | **$0.056** |
| Connect voice service at $0.018/min (Basic) | $0.024 | $0.026 |
| Telephony | 2.97 min x T | 3.49 min x T |

**T, the India outbound telephony rate per minute, could not be found, so the total is a formula:**

- Cost per farmer per season = **$0.050 + 2.97 x T** (all points) or **$0.056 + 3.49 x T** (pilot), plus about
  $0.0002 per farmer of other AWS services (section 3, either region).
- Each $0.01 per minute of T adds $0.030 (all points) or $0.035 (pilot).
- For illustration only, not a quote: T = $0.02, $0.04, $0.08 per minute gives $0.11, $0.17, $0.29 (all points) and
  $0.13, $0.20, $0.34 (pilot).

Observations from the arithmetic:

- Random checks are now about 14% of the alert, feedback and check calls (0.27 of 1.97; 0.33 of 2.49). They were
  about 78% under the earlier "10% of every uncalled farmer, every night" rule (7.5 random calls per farmer per
  season). Restricting checks to near-miss PINs cut the call volume by about a factor of three and the voice charge
  from about $0.11 to $0.056 (pilot).
- The sign-up call is now a large part of the total: 1 of 3.49 calls, and 45 of 88 voice seconds.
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

Not included, because no rate was found or the item is unused: the Amazon Connect phone number monthly fee for an India number, SNS email,
CloudWatch dashboards beyond three.

### Variable, per 1,000 farmers per season

Estimate from unit rates and stated guesses, not a measurement (Sydney rates; Mumbai adds about $0.02): 2 Step Functions transitions per Map item plus 7 per
run, two runs a day; 1.5 s average Lambda duration at 256 MB on Arm; 3 DynamoDB writes per call item. Call items per
1,000 farmers per season: 1,969 (all points, 0.85 + 0.85 + 0.27, times 1,000).

| Item | All points | Basis |
|---|---|---|
| Step Functions | $0.13 | about 5,000 transitions x $0.000025 (Mumbai: $0.14) |
| Lambda | $0.02 | about 3,000 invocations, Arm, 256 MB |
| DynamoDB writes | $0.004 | 3 x 1,969 x $0.71 per million |
| Polly | $0.012 once | 766 characters in `flows/prompts_hi.json` x $16 per million, if every prompt is synthesised once (before free tier) |
| **Total, excluding Connect** | **about $0.15 per 1,000 farmers, $0.00015 per farmer** (Mumbai about $0.16) | |

### SageMaker training

$0.144 per hour in Sydney ($0.121 in Mumbai) for one ml.m5.large. **No SageMaker job has run:** the account's quota for
ml.m5.large training is 0 and an increase request is pending, so the deployed model was trained locally with the same
`ml/train.py` code. A 10-minute job would cost about $0.02 (arithmetic). No endpoint is created.

## 4. Scaling (all-points call volume, 2.97 calls per farmer)

Connect voice service at $0.038 per minute; the telephony part stays as the unknown multiplier.

| Farmers | Calls per season | Connect voice service | Telephony | Other AWS (est.) |
|---|---|---|---|---|
| 300 (demo seed size) | 891 | $15 | 891 min x T | $0.05 |
| 1,000 | 2,969 | $50 | 2,969 min x T | $0.15 |
| 100,000 | 296,929 | $4,990 | 296,929 min x T | $11 (Mumbai $13) |

The 100,000 line is multiplication by the unit rates. It is not a statement that the current code runs at that size:
`morning.handler` and `select_calls.handler` read whole tables with a scan, and Step Functions has limits on state
payload size and Map concurrency that the current design (`MaxConcurrency 5`, the list passed in the state) would hit
well before 100,000 farmers. The documented limits (https://docs.aws.amazon.com/step-functions/latest/dg/service-quotas.html,
fetched 2026-12-19): 256 KiB maximum input or output per state, and 25,000 events in one Standard execution history. A
call item is a few hundred bytes of JSON, so the list passed through state caps out at roughly a thousand farmers per
run, and each Map iteration adds events to the history. A larger deployment needs a queue and per-farmer fan-out. Connect charges dominate either way, and any telephony rate above about $0.015 per minute makes
telephony the larger part.
