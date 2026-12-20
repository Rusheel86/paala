# Paala: frost warnings by phone call

**Live dashboard:** https://main.d386j5dntxgc8c.amplifyapp.com (phone simulator: `/phone`). Deployed in `ap-southeast-2`.
**Demo video:** https://youtu.be/oniqIfK-ehI
Built for WeMakeDevs Winter Hacks (AWS), 17 to 19 December 2026. More: `docs/PRFAQ.md`, `docs/submission.md`.

## Press release

Farmers in Rajasthan, Punjab and Haryana lose mustard, potato, chickpea and vegetable crops to ground frost on clear,
still winter nights, and most have no way to hear about it in time: weather apps need a smartphone and data. Paala is a
phone-call service for them. A farmer signs up with a missed call, types the PIN code and the crop on the keypad, and
from then on gets a Hindi call at about 6 PM only on evenings when frost is likely at that PIN, at most twice in any
seven days, with one instruction: irrigate lightly between 6 and 8. It needs a feature phone, no app and no internet.
The next morning Paala asks "did you see frost?", and the answer (press 1 or 2) shifts the forecast for that PIN, so
every farmer who answers is a weather station for their village. In a nine-winter backtest Paala
catches about the same share of frost-risk nights as a plain forecast-temperature rule, with about the same false
alarms and better-calibrated probabilities. In a station test, learning from answers lowered the error further.

**What is real today:** the model, the backtest, the AWS pipeline and dashboard (deployed and run end to end), and the
Polly-voiced Hindi prompts. **What is not:** no real farmer has been called. Amazon Connect, the intended telephone path,
is not used: an organisation policy on this AWS account denies every Connect call. A browser keypad phone runs the same
handlers through `deliver_call()`. Demo farmers and answers are simulated.

## The problem

Ground frost is the cold at crop height, and can occur while the reported air temperature (1.5 to 2 m up) is above zero
(the UK Met Office defines it from the grass minimum temperature:
https://weather.metoffice.gov.uk/learn-about/weather/types-of-weather/frost-and-ice/frost). In January 2023, farmers
in Punjab reported 30 to 40 per cent damage in some potato fields and up to 80 per cent in late-sown ones (Down To
Earth, 20 January 2023,
https://www.downtoearth.org.in/climate-change/frost-causes-heavy-damage-to-potato-vegetable-crops-in-north-india-87256).
Rajasthan's agriculture department gave a preliminary estimate of about 25 per cent of sown mustard affected (Down To
Earth, 30 January 2023,
https://www.downtoearth.org.in/agriculture/rain-frost-damage-acres-of-mustard-crop-sown-this-rabi-season-87375).
These are reported estimates, not a measured national loss. A light irrigation that evening is cheap, if the farmer
knows.

## How it works for a farmer

1. **Sign-up** by missed call, then PIN and crop (1 mustard, 2 potato, 3 chickpea, 4 vegetables) on the keypad. In the
   demo, the browser phone's call does this; the missed-call trigger was never built.
2. **6 PM alert**, only if P(frost) at the farmer's PIN is at or above the crop's threshold (potato and vegetables
   0.20, mustard and chickpea 0.30) and the farmer had fewer than two alerts in the previous seven nights.
3. **Next morning, one-key question** (1 frost, 2 no frost) to every farmer called the night before, and now and then to a
   farmer who was not called but whose PIN had a near miss (below).

Prompts are fixed text in `flows/prompts_hi.json`; Amazon Polly (Kajal, neural, hi-IN) generated all eight.

| Prompt | Hindi | English |
|---|---|---|
| Alert (6 PM) | नमस्ते, यह पाला चेतावनी सेवा है। आज रात पाला पड़ने की संभावना है। शाम 6 से 8 बजे के बीच खेत में हल्की सिंचाई करें। | Hello, this is the Paala frost warning service. Frost is likely tonight. Lightly irrigate your field between 6 and 8 in the evening. |
| Morning question | नमस्ते, यह पाला सेवा है। क्या आज सुबह आपके खेत में पाला दिखा? हाँ के लिए 1, नहीं के लिए 2 दबाएँ। | Hello, this is the Paala service. Did you see frost in your field this morning? Press 1 for yes, 2 for no. |

No native-speaker agronomist has reviewed the Hindi or the irrigation advice; that is needed before any real farmer
hears them.

## Every farmer is a weather station

The model is trained on gridded data, which runs warm on cold nights. Each night, before scoring, Paala refits a
per-PIN shift in log-odds from all morning answers so far (Gaussian prior, mean 0, sd 1, so a PIN with no answers keeps
the plain forecast).

**Near-miss checks.** Answers only from warned farmers would teach the model nothing about frost it missed. So on
mornings after a near miss, an uncalled farmer whose PIN had probability from 0.05 up to their crop's threshold may get
the question: a 10% sample, at most once per 14 nights, never on warm nights. The aim is to learn about the frost Paala
missed without pestering farmers (`docs/contracts.md`).

We tested the loop with eight NOAA stations standing in for farmers (`docs/feedback-results.md`): 43 station-winters,
3,284 nights, a daily minimum at or below 3 C counting as "yes, frost", test winters 2019-20 to 2024-25, design fixed
before results.

| System | Brier score | Caught % of answered-frost nights | False-alarm calls per site per season |
|---|---|---|---|
| Baseline (forecast minimum <= 3 C) | 0.0548 | 14.4 | 0.44 |
| Paala, forecast only | 0.0522 | 13.5 | 0.30 |
| **Paala + per-station shift, deployed answer policy (A2)** | **0.0448** | 17.3 | 0.42 |
| Same, if more farmers answered (A: random 10% of all other nights) | 0.0401 | 19.9 | 0.43 |

A2 against forecast-only: Brier -0.0074 (95% bootstrap interval [-0.0115, -0.0038], excludes zero). The caught-share
gain does not clear zero ([-1.0, 9.1] points) and false calls rose. In scenario A a district-wide shift scored 0.0435,
so per-station shifts did better. Part of the gain corrects a global warm bias in the label, not anything local. Eight
stations is small and a station is not a farmer. Reproduce: `uv run python -m ml.feedback`.

![Dashboard](web/screenshots/dashboard.png)

The dashboard shows frost risk by PIN, a switch between "With farmer answers" and "Forecast model only", and any replayed
night. Its farmers and answers are simulated (a badge says so); the nights are real archived forecasts for 6 to 13
January 2026 (`scripts/demo_seed.py`). Phone numbers never appear on it.

## Results

Numbers come from code in this repository (`docs/results.md`). The target is a proxy: an ERA5 night minimum at or below
4 C with cloud at or below 30% and wind at or below 10 km/h (the 4 C limit is an assumption). 92 grid points over Punjab,
Haryana, Chandigarh and six Rajasthan districts, nine winters, 1 Dec to 15 Feb, leave-one-winter-out. Baseline: call
when the forecast minimum is at or below 3 C. Same cap for both. Paala's threshold is set on training winters to
match the baseline's call count.

| Nine winters pooled | Frost-risk nights caught | False-alarm calls per farmer per season | Brier score |
|---|---|---|---|
| Baseline | 41.7% | 0.77 | 0.0211 (as a 0/1 forecast) |
| Paala | 41.7% | 0.68 | 0.0109 (climatology 0.0130) |

**The two are not distinguishable on catches and false alarms**: the bootstrap interval for the difference includes
zero (-7.0 to 5.5 points caught, -0.37 to +0.15 false calls). In 2025-26 the baseline caught 54.8% and Paala 35.5%,
with fewer calls. Paala's probabilities are better calibrated, partly by construction (a 0/1 forecast is penalised hard);
above about 0.5 they were overconfident.

![Caught versus false alarms](docs/figures/caught_vs_false_alarms.png)
![Reliability](docs/figures/reliability.png)

Reproduce: `uv run python tasks.py backtest` (runs `ml.evaluate` and `ml.report`; figures and `docs/results.md`).

**What the deployed replay showed.** The replayed nights use a model that never saw winter 2025-26. On 11 Jan 2026 it
called 273 simulated farmers and 182 of 207 answers were "no frost": a false-alarm night. On 13 Jan it called 105, and
81 of 92 answers said frost; per reanalysis, 5 of the 8 pilot grid points had a frost-risk night. Answers are simulated
(`scripts/demo_seed.py`), so this shows the mechanism, not skill.

## Architecture

![Architecture](docs/architecture.png)

Dashed boxes are not used today. Verified end to end on AWS: `/phone` sign-up, a Step Functions replay of 13 Jan 2026,
the phone rings and the Polly alert plays, the morning run asks, pressing 1 updates the dashboard at once, and re-running
a night calls nobody twice.

| Service | Why it is here | Used today |
|---|---|---|
| EventBridge Scheduler | Starts the nightly run (17:30 IST) and the morning run (08:00 IST) | yes |
| AWS Step Functions | Recalibrate, Fetch, Score, Select, Call each, Record; retries a failed call without failing the night | yes |
| AWS Lambda | One small Python function per step | yes |
| Amazon DynamoDB | Farmers, risk, calls, answers; a conditional write stops two alerts in one night | yes |
| Amazon S3 | Forecasts, `model.json`, prompt audio, dashboard snapshot | yes |
| Amazon Polly | Voiced all 8 fixed Hindi prompts | yes |
| API Gateway, Amplify | Dashboard data and hosting; phone-simulator routes | yes |
| Amazon CloudWatch | Metrics and an alarm when the nightly run fails | yes |
| Amazon Connect | Places and takes real calls | **no**: calls denied by account policy |
| Amazon SageMaker | Training job for `model.json` (`ml/sagemaker_job.py`) | **no**: quota for ml.m5.large is 0, increase pending; trained locally with the same `ml/train.py` |
| Open-Meteo (not AWS) | Forecast source at each pilot PIN centroid | yes |

The live nightly run on 19 Dec 2026 succeeded and placed no calls (highest P(frost) about 0.3%). Contracts:
`docs/contracts.md`.

## Design choices

- **Fixed prompts, not generated text.** A night-time irrigation instruction must not vary or contain an
  invented detail. No language model writes at run time.
- **Proxy label, stated as one.** ERA5 never reached 0 C on days when stations recorded 37 nights at or below 0 C, so
  the label is a "frost-risk night"; morning answers are the only field check.
- **Rolling cap** of two alerts in seven nights. **Per-crop thresholds:** light irrigation costs little and a frost-hit
  crop costs a lot, so potato and vegetables are called at a lower probability. This is our judgement.
- **Simulator behind `deliver_call()`.** Modes `connect` and `simulator`; all other code is identical, and simulator
  data is flagged `simulated`.

## FAQ

**Cost per farmer per season?** (`docs/costs.md`; Sydney prices where deployed, Mumbai for production.) About 3 calls a
season across all grid points: 0.85 alerts, 0.85 morning questions, 0.27 near-miss checks, one sign-up (pilot: 3.5). Connect voice service ($0.038 per minute, per second) is about $0.050. Telephony bills one
minute per call, and **the India outbound rate was not found on AWS pages**, so the total is **$0.050 + 2.97 x T**, T
being the telephony rate per minute (pilot $0.056 + 3.49 x T). At T = $0.02, for illustration only, about $0.11. Other
AWS services add about $0.0002. This is arithmetic: Connect has placed no call here.

**All frost-prone districts?** The model covers the 92-point region; the pilot is Sri Ganganagar (28 PINs, 8 grid
points). Call charges scale linearly; the code does not: the farmer list passes through Step Functions state, capped at
256 KiB, roughly a thousand farmers per run (`docs/costs.md`).

**A wrong alarm?** One evening of light irrigation: 0.68 false-alarm calls per farmer per season in the backtest. It also
missed about 58% of frost-risk nights, so it is no replacement for other warnings.

**Privacy?** The farmer ID is the first 16 hex characters of SHA-256 of the phone number. The number is stored (Paala
must call it), never logged, never shown on the dashboard. The hash is an identifier, not anonymisation.

**Why not an app or WhatsApp?** Both need a smartphone and data; a voice call needs neither.

**What would real Indian telephony need?** Untested: whether Connect can claim an India number or call Indian mobiles,
the rate, and India's rules for automated calls (not researched). The free Open-Meteo API is non-commercial only.

## Limitations

- The label is an ERA5 proxy with an assumed 4 C threshold; gridded data ran 3.3 C warm on station-cold days.
- The archived forecast is not the 17:30 forecast; real-time skill is likely lower, for Paala and baseline alike.
- There are no real answers. Demo farmers, answers and pickup (75%) are simulated.
- One night of answers can over-correct. The corrections learned from the 11 Jan false alarm also lowered risk, and so
  calls, on 13 Jan, a real frost-risk night.
- Connect, its contact flows and the missed-call sign-up were not built or tested. SageMaker has not run.
- The PIN directory is old (pre-2023 districts) with some wrong coordinates (`docs/pincode-check.md`).
- Nine winters are few and uneven (252 positives in 2022-23, 15 in 2023-24). The cap can leave a long frost spell
  partly unwarned.

## AI tools used

Claude Code, with Claude Opus 5.5 and Claude Sonnet 5.5, wrote most of the code and documents under the author's
direction. Amazon Polly voices the Hindi prompts; the author narrates the demo video. Everything was built from 17 December 2026 on.

## Run, test, deploy

```
uv run python tasks.py local       # one night in-process against fake AWS (moto), writes dashboard JSON
uv run python tasks.py demo-seed   # simulated farmers, replayed January 2026 nights
uv run python tasks.py backtest    # regenerate results and figures
uv run python tasks.py test        # unit tests
uv run python tasks.py deploy      # CDK deploy (schedules off; see deploy-notes to enable)
uv run python tasks.py destroy     # remove the stack
```

AWS: `aws login --region ap-southeast-2`, deploy, then `uv run python scripts/seed_aws.py`, `python infra/deploy_web.py`
and `bash scripts/run_night.sh nightly|morning [YYYY-MM-DD]` (`docs/deploy-notes.md`). Dashboard locally:
`cd web && npm install && npm run dev`.

## Credits and licences

Code: MIT (`LICENSE`, copyright 2026 Rusheel Sharma). Open-source packages keep their own licences (`uv.lock`, `web/package-lock.json`). Data, checked 2026-12-17 and 2026-12-19:

- **Open-Meteo** APIs: CC BY 4.0 (https://open-meteo.com/en/terms). We credit Open-Meteo.com; its licence page would not
  load, so any required wording is unchecked.
- **ERA5**, via Open-Meteo: CC-BY per the CDS dataset page, DOI 10.24381/cds.adbb2d47. Notice, per ECMWF guidance:
  "Contains modified Copernicus Climate Change Service information 2026."
- **NOAA NCEI Global Summary of the Day:** no warranty from NOAA; the AWS Open Data listing states no restrictions and asks
  for NOAA attribution without implying endorsement. NCEI's own use statement was not retrieved.
- **India Post pincode directory** (Department of Posts, data.gov.in, via a GitHub mirror): data.gov.in publishes under the
  Government Open Data Licence India, which requires attribution (secondary summaries). The dataset's own licence field
  and the mirror's terms could not be checked.
- **OpenStreetMap** tiles and data: ODbL, credit "OpenStreetMap contributors" (https://www.openstreetmap.org/copyright),
  shown on the dashboard map.

None of these providers endorses this project.
