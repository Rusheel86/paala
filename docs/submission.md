# Submission text (WeMakeDevs Winter Hacks, AWS)

Paste-ready. Same facts as `README.md`; numbers come from `docs/results.md`, `docs/feedback-results.md` and `docs/costs.md`.

## Tagline

Frost warnings by phone call for farmers with feature phones, with morning answers that sharpen the next forecast.

## Description (about 150 words)

Paala warns farmers in Rajasthan, Punjab and Haryana about ground frost by phone call. A farmer signs up with a PIN code and a crop on the keypad. On evenings when frost is likely at that PIN, Paala calls at about 6 PM in Hindi: irrigate lightly between 6 and 8. It calls at most twice in seven days, and needs no app and no internet. The next morning it asks "did you see frost?"; each answer shifts the forecast for that PIN. In a nine-winter backtest Paala catches the same share of frost-risk nights as a plain forecast-temperature rule (41.7%) with slightly fewer false alarms (0.68 against 0.77 per farmer per season; the difference is within noise) and better-calibrated probabilities. In a station test, learning from answers cut the Brier score from 0.0522 to 0.0448. It runs on AWS in the Sydney region. No real farmer has been called yet, and Amazon Connect is not used today.

## The problem

Ground frost on clear, still winter nights damages mustard, potato, chickpea and vegetables. In January 2023, Punjab farmers reported 30 to 40 per cent damage in some potato fields, and Rajasthan's agriculture department estimated about 25 per cent of sown mustard affected (Down To Earth, 20 and 30 January 2023). A light irrigation that evening helps, if the farmer hears in time. Weather apps need a smartphone and data. Sources are linked in `README.md`.

## What we built

- A backtest over nine winters (1 Dec to 15 Feb, 92 grid points, leave-one-winter-out) with an honest baseline, and a station test of the feedback loop. Tables and figures in `docs/`.
- A nightly and morning pipeline: forecast fetch, score, call selection with per-crop thresholds and a two-alerts-in-seven-nights cap, calls, and nightly recalibration from answers.
- Eight fixed Hindi prompts voiced by Amazon Polly. No generated text at run time.
- A dashboard (frost risk by PIN, what the answers changed, replayed nights) and a browser keypad phone.
- Deployed and verified on AWS: sign-up on the phone, a Step Functions replay of 13 January 2026, the alert rings, the morning question, pressing 1 updates the dashboard, and a re-run calls nobody twice.

Not done: no real call has been placed; the demo's farmers and answers are simulated; Hindi text and irrigation advice are not expert-reviewed; Connect and SageMaker training were not run.

## Where AWS fits

EventBridge Scheduler starts the 17:30 and 08:00 IST runs. Step Functions runs Recalibrate, Fetch, Score, Select, Call each, Record, with retries per call. Lambda holds one function per step. DynamoDB stores farmers, risk, calls and answers (a conditional write stops two alerts to one farmer in a night). S3 holds forecasts, `model.json`, prompt audio and the dashboard snapshot. Polly voiced the prompts. API Gateway and Amplify serve the dashboard and the phone. CloudWatch raises an alarm when a night fails. Amazon Connect is the intended production telephone path; an organisation policy on our account denies every Connect call, so a browser phone runs the same handlers through `deliver_call()`. SageMaker training is written (`ml/sagemaker_job.py`) but has not run (quota 0, increase pending); the model was trained locally with the same code. Region: ap-southeast-2.

Cost per farmer per season (`docs/costs.md`): about 3 calls, Connect voice service about $0.050 plus 2.97 x the India telephony rate, which we could not find; other AWS services about $0.0002.

## AI tools used

Claude Code, with Claude Opus 5.5 and Claude Sonnet 5.5, wrote most of the code and documents under the author's direction. Amazon Polly voices the Hindi prompts; the author narrates the demo video. Everything was built from 17 December 2026 on.

## Credits and licence

Code: MIT, copyright 2026 Rusheel Sharma (`LICENSE`). Data: Open-Meteo (CC BY 4.0), ERA5 from the Copernicus Climate Change Service, NOAA NCEI Global Summary of the Day, India Post pincode directory via data.gov.in, OpenStreetMap (ODbL). Details and what we could not check: `README.md`, "Credits and licences".

## Links

- Live dashboard: https://main.d386j5dntxgc8c.amplifyapp.com
- Phone simulator: https://main.d386j5dntxgc8c.amplifyapp.com/phone
- Demo video: https://youtu.be/oniqIfK-ehI
- Repository: https://github.com/Rusheel86/paala
