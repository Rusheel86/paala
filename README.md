# Paala: frost warnings by phone call

Built for WeMakeDevs Winter Hacks (AWS), December 2026. Longer write-up in the Amazon PR/FAQ format: `docs/PRFAQ.md`.

## Press release

Farmers in Rajasthan, Punjab and Haryana lose mustard, potato, chickpea and vegetable crops to ground frost on clear,
still winter nights, and most have no way to hear about it in time: weather apps need a smartphone and data. Paala is a
phone-call service for them. A farmer signs up with a missed call, types the PIN code and the crop on the keypad, and
from then on gets a Hindi call at about 6 PM only on evenings when frost is likely at that PIN, at most twice in any
seven days, with one instruction: irrigate lightly between 6 and 8. It needs a feature phone, no app and no internet.
The next morning Paala asks "did you see frost?", and the answer (press 1 or 2) shifts the forecast for that PIN, so
every farmer who answers is a weather station for their village. In a nine-winter backtest against a plain
forecast-temperature rule, Paala catches about the same share of frost-risk nights with about the same false alarms,
with better-calibrated probabilities. In a station test, learning from answers lowered the error score further.

## The problem

Ground frost is the cold at crop height. It can occur while the air temperature a weather service reports (1.5 to 2 m
up) is still above zero; the UK Met Office defines ground frost from the grass minimum temperature
(https://weather.metoffice.gov.uk/learn-about/weather/types-of-weather/frost-and-ice/frost). In January 2023, farmers
in Punjab reported 30 to 40 per cent damage in some potato fields and up to 80 per cent in late-sown ones (Down To
Earth, 20 January 2023,
https://www.downtoearth.org.in/climate-change/frost-causes-heavy-damage-to-potato-vegetable-crops-in-north-india-87256).
Rajasthan's agriculture department gave a preliminary estimate of about 25 per cent of sown mustard affected (Down To
Earth, 30 January 2023,
https://www.downtoearth.org.in/agriculture/rain-frost-damage-acres-of-mustard-crop-sown-this-rabi-season-87375).
These are news reports of farmer and official estimates, not a measured national loss; we did not find one. The
response is cheap, a light irrigation that evening, but only if the farmer knows that evening.

## How it works for a farmer

1. **Sign-up** by missed call, then PIN and crop (1 mustard, 2 potato, 3 chickpea, 4 vegetables) on the keypad.
   TODO(verify): how the missed-call trigger is implemented in Amazon Connect.
2. **6 PM alert**, only if P(frost) at the farmer's PIN is at or above the crop's threshold (potato and vegetables
   0.20, mustard and chickpea 0.30) and the farmer had fewer than two alerts in the previous seven nights.
3. **Next morning, one-key question** (1 frost, 2 no frost) to every farmer called the night before, and now and then to a
   farmer who was not called but whose PIN had a near miss (below).

Prompts are fixed, reviewed text in `flows/prompts_hi.json`, voiced by Amazon Polly (Kajal, hi-IN, neural).

| Prompt | Hindi | English |
|---|---|---|
| Alert (6 PM) | नमस्ते, यह पाला चेतावनी सेवा है। आज रात पाला पड़ने की संभावना है। शाम 6 से 8 बजे के बीच खेत में हल्की सिंचाई करें। (repeated once) | Hello, this is the Paala frost warning service. Frost is likely tonight. Lightly irrigate your field between 6 and 8 in the evening. (repeated once) |
| Morning question | नमस्ते, यह पाला सेवा है। क्या आज सुबह आपके खेत में पाला दिखा? हाँ के लिए 1, नहीं के लिए 2 दबाएँ। | Hello, this is the Paala service. Did you see frost in your field this morning? Press 1 for yes, 2 for no. |

The Hindi and the advice have not been reviewed by an agronomist. TODO(verify): expert review before any real farmer
hears them.

## Every farmer is a weather station

The model is trained on gridded data, which runs warm on cold nights. Each night, before scoring, Paala refits a
per-PIN shift in log-odds from all morning answers so far (logistic regression, Gaussian prior with mean 0 and
standard deviation 1, so a PIN with no answers keeps the plain forecast).

**Near-miss checks.** Answers only from farmers who were warned would teach the model nothing about frost it missed.
So on mornings after a near miss, an uncalled farmer whose PIN had probability from 0.05 up to their crop's
threshold may get the question: a 10% sample, at most once per 14 nights, never on warm nights. The aim is to learn
about the frost Paala missed without pestering farmers (`docs/contracts.md`).

We tested the loop with eight NOAA weather stations standing in for farmers (`docs/feedback-results.md`): 43
station-winters, 3,284 nights, an observed daily minimum at or below 3 C counting as "yes, frost", test winters
2019-20 to 2024-25. The design was fixed before results were seen.

| System | Brier score | Caught % of answered-frost nights | False-alarm calls per site per season |
|---|---|---|---|
| Baseline (forecast minimum <= 3 C) | 0.0548 | 14.4 | 0.44 |
| Paala, forecast only | 0.0522 | 13.5 | 0.30 |
| **Paala + per-station shift, deployed answer policy (A2)** | **0.0448** | 17.3 | 0.42 |
| Same, if more farmers answered (A: random 10% of all other nights) | 0.0401 | 19.9 | 0.43 |

For A2 against forecast-only, the Brier change is -0.0074 (95% bootstrap interval [-0.0115, -0.0038], excludes zero).
The caught-share gain does not clear zero (interval [-1.0, 9.1] points) and false calls rose. In scenario A a
district-wide shift scored 0.0435, so per-station shifts did better. Part of the gain corrects a global warm bias in
the training label rather than learning anything local. Eight stations is small, and a station is not a farmer.
Reproduce: `uv run python -m ml.feedback`.

![Dashboard](web/screenshots/dashboard.png)

The dashboard shows frost risk by PIN, with a switch between "With farmer answers" and "Forecast model only". Its
farmers and answers are simulated (the page carries a "Simulated data" badge); the demo replays real archived forecasts
for 6 to 13 January 2026 with simulated farmers (`scripts/demo_seed.py`). Phone numbers never appear on it.

## Results

Numbers come from code in this repository (`docs/results.md`). The target is a defined proxy for frost, not observed
damage. **Label:** ERA5 night-minimum 2 m temperature at or below 4 C, cloud at or below 30%, wind at or below 10 km/h,
18:00 to 08:00 IST (the 4 C limit is an assumption, `docs/results.md` section 3). **Region:** 92 grid points over Punjab,
Haryana, Chandigarh and six Rajasthan districts, nine winters, 1 Dec to 15 Feb. **Evaluation:** leave-one-winter-out.
**Baseline:** call when the forecast minimum is at or below 3 C. Both use the same cap of two calls per seven nights.
Paala's threshold is set on training winters to match the baseline's number of calls.

| Nine winters pooled | Frost-risk nights caught | False-alarm calls per farmer per season | Brier score |
|---|---|---|---|
| Baseline | 41.7% | 0.77 | 0.0211 (as a 0/1 forecast) |
| Paala | 41.7% | 0.68 | 0.0109 (climatology 0.0130) |

**The two are not distinguishable on catches and false alarms**: the bootstrap interval for the difference includes
zero (-7.0 to 5.5 points caught, -0.37 to +0.15 false calls). In 2025-26 the baseline caught 54.8% and Paala 35.5%,
with fewer calls. Paala's probabilities are better calibrated, partly by construction, since a 0/1 forecast is
penalised hard; probabilities above about 0.5 were overconfident.

![Caught versus false alarms](docs/figures/caught_vs_false_alarms.png)
![Reliability](docs/figures/reliability.png)

Reproduce: `uv run python -m ml.evaluate` and `uv run python -m ml.report` (figures and `docs/results.md`), or
`uv run python tasks.py backtest` (TODO(verify): `tasks.py` is being written).

## Architecture

![Architecture](docs/architecture.png)

| Service | Why it is here |
|---|---|
| Amazon Connect | Places outbound calls, takes sign-up and keypad answers on ordinary phone lines |
| Amazon Polly | Reads the fixed Hindi prompts aloud |
| EventBridge Scheduler | Starts the nightly run (17:30 IST) and the morning run (08:00 IST) |
| AWS Step Functions | Runs Recalibrate, Fetch, Score, Select, Call each, Record; retries a failed call without failing the night |
| AWS Lambda | One small Python function per step |
| Amazon DynamoDB | Farmers, risk, calls, answers; a conditional write stops two alerts to one farmer in a night |
| Amazon S3 | Forecasts, `model.json`, prompt audio, dashboard snapshot |
| Amazon SageMaker | Training job that produces `model.json`; no endpoint |
| API Gateway, Amplify | Dashboard data and hosting; phone-simulator routes |
| Amazon CloudWatch | Metrics and an alarm when the nightly run fails |
| Open-Meteo (not AWS) | Forecast source at each pilot PIN centroid |

Contracts: `docs/contracts.md`. Stack: `infra/paala_infra/stack.py`.

## Design choices

- **Fixed, reviewed prompts, not generated text.** A night-time irrigation instruction must not vary or contain an
  invented detail. No language model writes at run time.
- **Proxy label, stated as one.** Gridded data almost never show 0 C (on the same days ERA5 never reached 0 C while the
  eight stations recorded 37 nights at or below 0 C), so the label is a "frost-risk night". Morning answers are the only
  field check.
- **Rolling cap** of two alerts in seven nights. **Per-crop thresholds:** light irrigation costs little and a frost-hit
  crop costs a lot, so potato and vegetables are called at a lower probability. These are our judgement.
- **Simulator behind `deliver_call()`.** Two modes, `connect` and `simulator`; everything else is identical, and
  everything the simulator creates is flagged `simulated`.

## FAQ

**Cost per farmer per season?** (`docs/costs.md`, Mumbai prices fetched 2026-12-17.) A farmer gets about 3 calls a season
across all grid points: 0.85 alerts, 0.85 morning questions, 0.27 near-miss checks and one sign-up (pilot: 3.5).
Connect voice service ($0.038 per minute, per second) is about $0.046. Telephony bills one minute per call, and **the
India outbound rate was not found on AWS pages**, so the total is **$0.046 + 2.97 x T**, T being the telephony rate
per minute (pilot $0.051 + 3.49 x T). At T = $0.02, for illustration only, about $0.11. Other AWS services add about
$0.0002.

**All frost-prone districts?** The model and PIN data cover the 92-point region; the pilot is Sri Ganganagar (28 PINs, 8
grid points). Call charges scale linearly; the current code does not (whole-table reads, list passed in Step Functions
state), see `docs/costs.md`.

**A wrong alarm?** One evening of light irrigation. The backtest made 0.68 false-alarm calls per farmer per season, and
it missed about 58% of frost-risk nights. Paala is not a replacement for other warnings.

**Privacy?** The farmer ID is the first 16 hex characters of SHA-256 of the phone number. The number itself is stored
(Paala must call it) and is never logged or shown on the dashboard. A hash of a 10-digit number is an identifier, not
anonymisation.

**Why not an app or WhatsApp?** Both need a smartphone and data at 6 PM in a village; a voice call needs neither.

**Indian telephony for production?** Not verified: whether Amazon Connect can claim an India number or call Indian
mobiles, the rate, and India's rules for automated calls. TODO(verify): Connect India number availability and outbound
calling (being checked Saturday). TODO(verify): Indian telecom regulation. The free Open-Meteo API is for
non-commercial use (https://open-meteo.com/en/terms).

## Limitations

- The label is an ERA5-based proxy with an assumed 4 C threshold; gridded data ran 3.3 C warm on station-cold days.
- The archived forecast is not the 17:30 forecast, so real-time skill is likely lower, for Paala and baseline alike.
- Eight stations are not farmers; there are no real answers yet. Demo farmers, answers and pickup (75%) are simulated.
- The PIN directory is old (pre-2023 districts) and some coordinates are wrong (`docs/pincode-check.md`).
- Nine winters are few and uneven (252 positives in 2022-23, 15 in 2023-24); intervals are wide.
- The cap can leave a long frost spell partly unwarned. No call has been placed to a real farmer.

## Run, test, deploy

```
uv run python tasks.py local        # run a night in-process against fake AWS, write the dashboard JSON
uv run python tasks.py demo-seed    # simulated farmers and replayed January 2026 nights
uv run python tasks.py backtest     # regenerate results and figures
uv run python tasks.py test         # unit tests
uv run python tasks.py deploy       # CDK deploy (schedules off, simulator mode)
uv run python tasks.py destroy      # remove the stack
```

TODO(verify): `tasks.py` commands are as specified for the backend task; check once it exists. Underlying commands:
`uv run python scripts/demo_seed.py`, `uv run python scripts/local_run.py`, `uv run pytest -q`, and
`cd web && npm install && npm run dev` (simulator at `/phone`). Deployment and the Connect step: `docs/deploy-notes.md`.

Layout: `data/` downloads and fixtures, `ml/` labels, training, evaluation, `functions/` Lambda handlers, `flows/` Hindi
prompts, `infra/` CDK, `web/` dashboard and phone simulator, `scripts/` local runs and seeding, `tests/`, `docs/`.

## Data sources and licences

Checked 2026-12-17 on the pages named.

- **Open-Meteo** Historical Forecast, Archive, Elevation APIs: CC BY 4.0 (https://open-meteo.com/en/terms); attribute
  Open-Meteo.com (wording on its licence page, not retrieved).
- **ERA5** (Copernicus Climate Change Service), via Open-Meteo: dataset page lists a CC-BY licence, DOI
  10.24381/cds.adbb2d47. TODO(verify): required attribution wording.
- **NOAA NCEI Global Summary of the Day:** no-warranty disclaimer on NCEI; the AWS Open Data listing states no
  restrictions and asks for NOAA attribution without implying endorsement. TODO(verify): NCEI's own use statement.
- **India Post pincode directory** (data.gov.in, via a GitHub mirror): Government Open Data Licence India, which
  requires an attribution statement (from secondary summaries). TODO(verify): licence field on the data.gov.in resource.
- **OpenStreetMap:** ODbL, credit "OpenStreetMap contributors" (https://www.openstreetmap.org/copyright), shown on the
  dashboard map.

None of these providers endorses this project.
