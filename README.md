# Paala: frost warnings by phone call

Built for WeMakeDevs Winter Hacks (AWS), December 2026. Longer write-up in the Amazon PR/FAQ format: `docs/PRFAQ.md`.

## Press release

Farmers in the north-western plains of India, in Rajasthan, Punjab and Haryana, lose mustard, potato, chickpea and
vegetable crops to ground frost on clear, still winter nights, and most of them have no way to hear about it in time:
weather apps need a smartphone and a data connection. Paala is a phone-call service for them. A farmer signs up with a
missed call, types the PIN code of the village and the crop on the keypad, and from then on gets a Hindi call at about
6 PM only on the evenings when frost is likely at that PIN, at most twice in any seven days, with one instruction:
irrigate lightly between 6 and 8. It works on a feature phone with no app and no internet. The next morning Paala asks
the farmer, "Did you see frost?", and the answer (press 1 or 2) shifts the forecast for that PIN code, so every
farmer who answers acts as a weather station for their own village. In a backtest over nine winters against a plain
forecast-temperature rule, Paala catches about the same share of frost-risk nights with about the same number of
false alarms, and its probabilities are better calibrated. In a station test, per-site recalibration lowered the error
score further. The system runs on AWS. Call charges are almost the whole cost, about 11 calls per farmer per season, and the India
telephony rate is the one price we could not confirm (see the FAQ).

## The problem

Ground frost is the cold at crop height on a clear night, and it can be below freezing when the air temperature a
weather service reports at 1.5 to 2 metres is still above zero (UK Met Office defines ground frost from the grass
minimum temperature: https://weather.metoffice.gov.uk/learn-about/weather/types-of-weather/frost-and-ice/frost).
In January 2023, farmers in Punjab reported 30 to 40 per cent damage in some potato fields, up to 80 per cent in late
sown ones (Down To Earth, 20 January 2023,
https://www.downtoearth.org.in/climate-change/frost-causes-heavy-damage-to-potato-vegetable-crops-in-north-india-87256).
Rajasthan's agriculture department gave a preliminary estimate of about 25 per cent of the sown mustard affected
(Down To Earth, 30 January 2023,
https://www.downtoearth.org.in/agriculture/rain-frost-damage-acres-of-mustard-crop-sown-this-rabi-season-87375).
A farmer quoted in the first article said frost-like conditions occur every year, but an episode that severe comes
about once in three or four years. These are news reports with farmer and official estimates, not a measured national
loss figure, and we did not find one. The response available on the day is cheap: a light irrigation in the evening.
It only helps if the farmer knows that evening.

## How it works for a farmer

1. **Sign-up.** The farmer gives a missed call to the Paala number. The call asks for the six-digit PIN and a crop key
   (1 mustard, 2 potato, 3 chickpea, 4 vegetables). TODO(verify): how the missed-call trigger is implemented in Amazon Connect.
2. **6 PM alert, only on nights that need it.** Paala calls if the chance of frost at the farmer's PIN is at or above
   the crop's threshold (potato and vegetables 0.20, mustard and chickpea 0.30) and the farmer has had fewer than two
   alert calls in the previous seven nights.
3. **Next morning, a one-key question** to farmers who were called the night before, and to a random 10% of the
   others each night.

The prompts are fixed, reviewed text in `flows/prompts_hi.json`. They are voiced by Amazon Polly (Kajal, hi-IN,
neural); the English is a reference translation for reviewers.

| Prompt | Hindi | English |
|---|---|---|
| Welcome | पाला चेतावनी सेवा में आपका स्वागत है। कृपया अपने गाँव का छह अंकों का पिन कोड दबाएँ। | Welcome to the Paala frost warning service. Please type your village's six-digit PIN code. |
| Crop | अपनी फसल चुनें। सरसों के लिए 1, आलू के लिए 2, चने के लिए 3, और सब्ज़ी के लिए 4 दबाएँ। | Choose your crop. Press 1 for mustard, 2 for potato, 3 for chickpea, 4 for vegetables. |
| Sign-up done | धन्यवाद, आपका पंजीकरण हो गया है। जिस रात पाला पड़ने की संभावना होगी, हम आपको शाम को फ़ोन करेंगे। हफ़्ते में दो से ज़्यादा फ़ोन नहीं आएँगे। | Thank you, you are registered. On nights when frost is likely we will call you in the evening. You will get no more than two calls a week. |
| Alert (6 PM) | नमस्ते, यह पाला चेतावनी सेवा है। आज रात पाला पड़ने की संभावना है। शाम 6 से 8 बजे के बीच खेत में हल्की सिंचाई करें। फिर से सुनें: आज रात पाला पड़ने की संभावना है। शाम 6 से 8 बजे के बीच खेत में हल्की सिंचाई करें। | Hello, this is the Paala frost warning service. Frost is likely tonight. Lightly irrigate your field between 6 and 8 in the evening. Again: frost is likely tonight. Lightly irrigate your field between 6 and 8 in the evening. |
| Morning question | नमस्ते, यह पाला सेवा है। क्या आज सुबह आपके खेत में पाला दिखा? हाँ के लिए 1, नहीं के लिए 2 दबाएँ। | Hello, this is the Paala service. Did you see frost in your field this morning? Press 1 for yes, 2 for no. |
| Thanks | धन्यवाद। आपका जवाब आपके गाँव की चेतावनी को और सही बनाएगा। | Thank you. Your answer will make your village's warning more accurate. |

The Hindi has not been reviewed by a native-speaker agronomist yet. TODO(verify): get the Hindi and the "6 to 8 PM
light irrigation" advice reviewed by an agronomist before any real farmer hears it.

## Every farmer is a weather station

The forecast model is trained on gridded data, which runs warm on cold nights. Each morning answer ("1 = frost",
"2 = no frost") is stored against the PIN code. Every night, before scoring, Paala refits a per-PIN shift in
log-odds from all answers so far (a logistic regression with a Gaussian prior, mean 0, standard deviation 1, so a PIN
with no answers keeps the unshifted forecast). The shift is added to the model's log-odds before the call decision.

We tested this with weather stations standing in for farmers, because there are no real answers yet
(`docs/feedback-results.md`). Eight NOAA stations in Punjab, Haryana and Rajasthan, 43 station-winters, 3,284 nights.
The station's observed daily minimum at or below 3 C counts as "yes, frost". Test winters 2019-20 to 2024-25. The
design was fixed before results were seen.

| System | Brier score | Caught % of answered-frost nights | False-alarm calls per site per season |
|---|---|---|---|
| Baseline (forecast minimum <= 3 C) | 0.0548 | 14.4 | 0.44 |
| Paala, forecast model only | 0.0522 | 13.5 | 0.30 |
| Paala + per-station shift, answers on called nights and a random 10% | 0.0401 | 19.9 | 0.43 |
| Paala + one district-wide shift, same answers | 0.0435 | 11.1 | 0.27 |

The Brier improvement from the per-station shift over the forecast model alone is -0.0121 with a 95% bootstrap interval
of [-0.0195, -0.0057]. Lower is better. The shift did cost some extra false alarms (0.30 to 0.43). Part of the gain
is the shift correcting a global warm bias in the training label, not learning anything local; comparing the
per-station shift with the district shift is the local part, and it still favours per-station (Brier difference
[-0.0064, -0.0005]). Eight stations is a small test and a station is not a farmer.

Reproduce: `uv run python -m ml.feedback` (writes `docs/feedback-results.md`, `docs/figures/feedback_brier.png`,
`docs/figures/feedback_shift.png`).

![Dashboard](web/screenshots/dashboard.png)

The dashboard above is running on simulated farmers and answers (the "Simulated data" badge is part of the page). The
map colours each PIN by its probability after the learned correction. The "With farmer answers / Forecast model only"
switch shows what the answers changed, and the panel on the right lists each PIN's shift.

![Feedback test, Brier by station](docs/figures/feedback_brier.png)

## Results

All numbers come from code in this repository and downloaded data. The target is a defined proxy for frost, not
observed crop damage (see Limitations). Full tables and method: `docs/results.md`.

**Label.** A "frost-risk night" is a night from 18:00 to 08:00 IST where the ERA5 minimum 2 m temperature is at or
below 4 C, mean cloud cover at or below 30% and mean wind at or below 10 km/h. The 4 C limit is an assumption
explained in `docs/results.md`, section 3. **Region.** 92 grid points over Punjab, Haryana, Chandigarh and six Rajasthan
districts, nine winters 2017-18 to 2025-26, 1 Dec to 15 Feb. **Evaluation.** Leave-one-winter-out, no random splits.
Baseline rule: call when the forecast night minimum is at or below 3 C. Both systems use the same cap (fewer than two
calls in the previous seven nights). Paala's threshold is set on training winters to match the baseline's number of calls.

| Nine winters, pooled | Frost-risk nights caught | False-alarm calls per farmer per season | Calls per farmer per season |
|---|---|---|---|
| Baseline (forecast min <= 3 C) | 41.7% | 0.77 | 1.19 |
| Paala | 41.7% | 0.68 | 1.10 |

The bootstrap interval over winters for the difference includes zero (-7.0 to 5.5 percentage points caught, -0.37 to
+0.15 false calls). **On catches and false alarms the two are not distinguishable in this backtest.** In the latest
winter, 2025-26, the baseline caught 54.8% (0.82 false calls) and Paala 35.5% (0.49): Paala made fewer calls and caught
fewer nights.

| Probability quality (pooled) | Brier score |
|---|---|
| Paala | 0.0109 |
| Baseline as a 0/1 forecast | 0.0211 |
| Constant climatology | 0.0130 |

The Brier comparison favours Paala partly by construction: a 0/1 forecast is penalised hard. It shows the
probabilities are usable, not that the decisions are better. Probabilities above about 0.5 were overconfident.

Sri Ganganagar pilot points (8 points), pooled: Paala calling at probability 0.2 or above made 1.49 calls per farmer
per season, caught 39.5% and made 0.65 false calls; at 0.3 or above, 0.75 calls, 19.1% caught, 0.35 false calls
(`docs/results.md`, section 6). Eight points over nine winters is noisy.

![Caught versus false alarms](docs/figures/caught_vs_false_alarms.png)
![Reliability](docs/figures/reliability.png)

Reproduce the backtest: `uv run python data/region.py`, `uv run python data/backfill.py`,
`uv run python data/stations.py`, `uv run python -m ml.sensitivity`, `uv run python -m ml.evaluate`,
`uv run python -m ml.report`, `uv run pytest -q`. The figures come from `ml.evaluate` and `ml.report`.
Or, once `tasks.py` exists: `uv run python tasks.py backtest`. TODO(verify): `tasks.py` is being written.

## Architecture

![Architecture](docs/architecture.png)

Source: `docs/architecture.svg`. Dashed boxes are the demo alternative.

| Service | Why it is here |
|---|---|
| Amazon Connect | Places the outbound calls and takes sign-up and keypad answers on ordinary phone lines |
| Amazon Polly | Reads the fixed Hindi prompts aloud (neural voice) |
| EventBridge Scheduler | Starts the nightly run at 17:30 IST and the morning run at 08:00 IST |
| AWS Step Functions | Runs Recalibrate, Fetch, Score, Select, Call each, Record in order; retries a failed call without failing the night |
| AWS Lambda | One small Python function per step; no servers to keep running |
| Amazon DynamoDB | Farmers, risk, calls and answers; a conditional write stops two alert calls to one farmer on one night |
| Amazon S3 | Raw forecasts, `model.json`, prompt audio, the dashboard snapshot |
| Amazon SageMaker | Runs the training job that produces `model.json`; no endpoint |
| Amazon API Gateway (HTTP API) | Read-only dashboard data and the phone-simulator routes |
| AWS Amplify Hosting | Hosts the dashboard |
| Amazon CloudWatch | Metrics and an alarm when the nightly run fails |
| Open-Meteo (not AWS) | Forecast source, queried at each pilot PIN centroid |

Inference is plain Python (a scaler, a logistic regression and an isotonic calibration read from `model.json`), so the
Lambdas need no numpy or scikit-learn. Handler contracts: `docs/contracts.md`. Stack: `infra/paala_infra/stack.py`.

## Design choices

- **Fixed, reviewed templates, not generated text.** A warning that tells someone to irrigate at night must not be
  worded differently each time or contain an invented detail. The words in `flows/prompts_hi.json` are fixed and
  reviewed; no language model writes at run time.
- **Proxy label, stated as a proxy.** True ground frost is rarely visible in gridded data (on the same days, ERA5
  never reached 0 C while the eight stations recorded 37 nights at or below 0 C). So the model predicts a
  "frost-risk night" defined from reanalysis, and the farmers' morning answers are the only way to check it against
  the field. The 4 C limit is an assumption; sensitivity to 2, 3 and 5 C is in `docs/results.md`.
- **Rolling cap.** No farmer gets more than two alert calls in any seven nights. A frost spell can last longer than
  that (see Limitations).
- **Per-crop thresholds in plain words.** Light evening irrigation costs a farmer little; losing a frost-hit crop
  costs a lot. Potato and vegetables are more sensitive and higher in value per field, so they are called at a lower
  probability (0.20) than mustard and chickpea (0.30). These are our judgement, not an agronomic measurement.
- **Simulator behind `deliver_call()`.** The one function that places a call has two modes, `connect` and
  `simulator`. In simulator mode the call is written to the Calls table and a browser keypad phone picks it up. Every
  other step is the same code, so the demo exercises the real pipeline. Everything it creates is flagged `simulated`.

## FAQ

**What does it cost per farmer per season?** Derivation, rates and sources are in `docs/costs.md` (AWS prices fetched
2026-12-17, Mumbai region). Using the pilot call counts (1.49 alert calls per farmer per season) plus a morning call
after each alert and a random 10% sample, a farmer receives about 11.5 calls a season. Amazon Connect's voice service
charge ($0.038 per minute, billed per second) comes to about $0.105 per farmer per season. Outbound telephony is
billed per second with a 60-second minimum per call, so each call bills one minute; **we could not find the India
outbound rate**, so the total is $0.105 + 11.5 x (telephony rate per minute). At $0.02 per minute, for illustration
only, that would be about $0.34. The rest of the AWS bill is about $0.0007 per farmer (estimate). About 78% of the
calls are the random feedback sample, not alerts; lowering it is a config change.

**Could it cover all frost-prone districts?** The model is trained and backtested on 92 grid points over Punjab,
Haryana, Chandigarh and six Rajasthan districts, and the PIN directory used has coordinates for 8,061 post offices
there. The pilot is Sri Ganganagar (28 PINs, which map to 8 grid points). Call charges scale linearly with farmers;
the current code does not: the morning and select steps read whole tables, and the Step Functions Map passes the list
in state. That needs a queue and per-farmer fan-out first (`docs/costs.md`, section 4).

**What happens on a wrong alarm?** The farmer irrigates lightly for one evening, which is the cost of the warning.
In the backtest, Paala made 0.68 false-alarm calls per farmer per season, about the same as the baseline, and the
cap limits any farmer to two alert calls in seven days. The farmer's next-morning "no frost" answer lowers that PIN's
forecast. A missed frost (no call on a frost night) is the other error and is common here: about 58% of frost-risk
nights were not caught in the backtest.

**Privacy.** The farmer ID is the first 16 hex characters of the SHA-256 of the phone number. The phone number is stored
in the Farmers table because Paala must call it, and is never written to logs or shown on the dashboard. A hash of a
10-digit number is an identifier, not anonymisation: someone with the table could brute-force it. The dashboard shows
PIN-level counts only.

**Why not an app or WhatsApp?** Both need a smartphone and a data connection at 6 PM in a village. A voice call works
on any phone that receives calls and does not need the farmer to read.

**What would real Indian telephony need?** Verified so far: Amazon Connect lists no India outbound rate or India number fee
on the pages we could read (`docs/costs.md`). Not verified: whether an Amazon Connect instance can claim an India phone
number or place calls to Indian mobiles from one, which region to use, and India's rules for automated and
commercial voice calls. TODO(verify): Amazon Connect India number availability and outbound calling to India (being
checked Saturday). TODO(verify): Indian telecom regulation for automated calls.

**What if Open-Meteo is unavailable?** The nightly run fails, the CloudWatch alarm fires, and no calls go out that night.
We have no fallback forecast source. The free Open-Meteo API is for non-commercial use under its terms
(https://open-meteo.com/en/terms); a production service would need its paid plan or another provider.

## Limitations

- The label is a proxy defined on ERA5 reanalysis, not observed frost. Its 4 C threshold is an assumption.
- Gridded data run warm on cold nights, by 3.3 C on average on days when the nearest station minimum was at or below
  4 C, with a different bias at each station. Real field frost is colder than the gridded value.
- The historical forecast archive is not the forecast issued at 17:30. Real-time skill is likely lower than the
  backtest, for Paala and baseline alike.
- The feedback test uses 8 stations; a station is not a farmer and a farmer's answer is noisy. The deployed loop has no
  real answers yet. The demo's farmers and answers are simulated (a fixed-seed generator in `scripts/demo_seed.py`,
  with stated local biases, 75% pickup).
- The PIN directory is old (pre-2023 districts) and some office coordinates are wrong (`docs/pincode-check.md`).
- The backtest cannot say Paala beats the forecast baseline on catches or false alarms. The winters differ a lot
  (252 positives in 2022-23, 15 in 2023-24).
- The cap of two calls in seven nights can leave a long frost spell partly unwarned.
- Probabilities above about 0.5 are overconfident (few samples).
- No call has been placed to a real farmer. Hindi prompts and irrigation advice need expert review.

## Run it

Needs Python with `uv`, Node 22 for the dashboard, and for deployment the AWS CLI and CDK.

```
uv run python tasks.py local        # seed simulated farmers, run a night in-process, write the dashboard JSON
uv run python tasks.py backtest     # regenerate the backtest results and figures
uv run python tasks.py test         # unit tests
uv run python tasks.py demo-seed    # simulated farmers and answers for the demo
uv run python tasks.py deploy       # deploy the stack to AWS (CDK)
uv run python tasks.py destroy      # remove everything the stack created
```

TODO(verify): the `tasks.py` commands above are as specified for the backend task; check each once it exists. Without
`tasks.py`, the underlying commands are `uv run python scripts/demo_seed.py`, `uv run python scripts/local_run.py`,
`uv run pytest -q`, and, for the dashboard, `cd web && npm install && npm run dev` (open `/phone` for the simulator).
Deployment details, context flags and the Amazon Connect step: `docs/deploy-notes.md`. The schedules are created
disabled, and the stack starts in `CALL_MODE=simulator`.

## Repository layout

| Path | What |
|---|---|
| `data/` | Download and prepare Open-Meteo, NOAA GSOD and the PIN directory; fixtures |
| `ml/` | Labels, features, training, evaluation, feedback test, report generation |
| `functions/` | The Lambda handlers (standard library plus boto3) |
| `flows/` | Fixed Hindi prompts |
| `infra/` | AWS CDK stack (Python) and web deploy script |
| `web/` | Dashboard and phone simulator (Vite, React, Leaflet) |
| `scripts/` | Local run and demo seeding against a fake AWS |
| `tests/` | Unit tests |
| `docs/` | Results, costs, contracts, PR/FAQ, architecture, demo script |

## Data sources and licences

Checked on the pages named, 2026-12-17.

| Source | Use | Licence and attribution |
|---|---|---|
| Open-Meteo Historical Forecast, Archive and Elevation APIs (https://open-meteo.com) | Forecast features, ERA5 label, elevation | CC BY 4.0 per https://open-meteo.com/en/terms (attribution details are on its licence page, not retrieved). The free API is for non-commercial use. |
| ERA5 reanalysis, Copernicus Climate Change Service, via the Open-Meteo archive | Label (truth) | Dataset page lists a CC-BY licence and DOI 10.24381/cds.adbb2d47 (https://cds.climate.copernicus.eu/datasets/reanalysis-era5-single-levels). TODO(verify): exact attribution wording required by Copernicus. |
| NOAA NCEI Global Summary of the Day | Station check and the feedback test | NCEI's metadata carries a no-warranty disclaimer. The AWS Open Data listing states no restrictions and asks for NOAA attribution without implying NOAA endorsement. TODO(verify): NCEI's own use statement. |
| India Post pincode directory, from data.gov.in (via a GitHub mirror) | PIN to coordinates | Government Open Data Licence India: commercial and non-commercial use with an attribution statement (secondary summaries; the licence text was not retrieved). TODO(verify): the licence field on the data.gov.in resource and the mirror's terms. |
| OpenStreetMap map tiles and data | Dashboard map | ODbL; credit "OpenStreetMap contributors" (https://www.openstreetmap.org/copyright). The dashboard footer carries it. |

Open-Meteo.com, Copernicus Climate Change Service (ERA5), NOAA NCEI and OpenStreetMap contributors are the data providers
credited here; none of them endorses this project.
