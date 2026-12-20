# Paala PR/FAQ

Working-backwards document for a pilot. Numbers come from `docs/results.md`, `docs/feedback-results.md` and
`docs/costs.md`; the README summarises this file. Open items are stated in the text as open.

## Press release

**Paala: a phone call tells farmers when frost is coming, and their answers make the next warning better**

*Sri Ganganagar, Rajasthan. Winter 2026-27.*

Paala is a frost-warning service for farmers who have a basic phone and no smartphone. A farmer signs up with a missed
call and uses the keypad to enter the PIN code of the village and the crop: mustard, potato, chickpea or vegetables.
On a winter evening when frost is likely at that PIN code, Paala calls at about 6 PM in Hindi with one instruction,
irrigate lightly between 6 and 8. On other evenings the phone does not ring. No farmer
is called more than twice in any seven days. The next morning Paala asks one question, "did you see frost?", and the
farmer presses 1 or 2. Those answers move the forecast for that PIN code, so the farmers who answer become the weather
stations the area does not have.

Ground frost is the cold at crop height, and it can occur when the official air temperature is still above freezing.
In January 2023, Punjab farmers reported 30 to 40 per cent damage in some potato fields, and Rajasthan's agriculture
department estimated about 25 per cent of sown mustard affected (Down To Earth, 20 and 30 January 2023). A light
irrigation the same evening is the response, if the farmer hears in time.

In a nine-winter backtest, Paala caught 41.7% of frost-risk nights with 0.68 false-alarm calls per farmer per season, against
41.7% and 0.77 for a plain rule that calls when the forecast minimum is 3 C or lower. The difference is within
the noise of the test. Paala's probabilities are better calibrated (Brier score 0.0109 against 0.0211). In a test that used
eight weather stations as stand-in farmers, recalibrating from their answers lowered the Brier score from 0.0522 to
0.0448. Paala is deployed on AWS (Sydney region) with Amazon Polly, AWS Step Functions, AWS Lambda, Amazon DynamoDB, Amazon S3,
API Gateway and Amplify. Connect and SageMaker training are written but not run. The pilot has not called a real farmer: Amazon Connect, the telephone path, is the intended production route and is not used today (an organisation policy on our AWS account denies every Connect call). A browser keypad phone runs the same handlers.

## Customer FAQ

**Do I need a smartphone or internet?** No. Sign-up and every call use voice and the keypad.

**How often will you call?** Only when frost is likely at your PIN code, and never more than twice in any seven nights.
In the backtest, a Sri Ganganagar farmer would get about 1.1 warning calls per season (1 December to 15 February), crop mix
weighted (`docs/call-volume.json`); potato and vegetable growers are called more often than mustard and chickpea growers.
Morning question calls are extra: one after each warning, and occasionally one on a morning after a near miss (see below).

**What if there is no frost after you call?** You irrigated lightly for one evening. In the backtest, about 0.7 calls
per farmer per season were false alarms. Pressing 2 the next morning makes the forecast for your PIN a little lower next time.

**What if frost comes and you did not call?** It happens. The backtest missed about 58% of frost-risk nights, about as many as the
simple rule. Do not rely on Paala alone.

**Who hears my number?** The phone number is stored so we can call it, never printed in logs, and never shown on the
dashboard. The dashboard shows PIN-level counts.

**What does it cost me?** Not decided; who pays for the calls (farmer, government or a sponsor) is an open question.

## Internal FAQ

**What is the real cost per farmer per season?** Detail and sources: `docs/costs.md`. Across all 92 grid points a farmer
gets about 3 calls a season: 0.85 warnings, 0.85 morning questions after warnings, 0.27 near-miss checks and one sign-up
call (Sri Ganganagar pilot points: 1.08, 1.08, 0.33 and 1, so 3.5). Amazon Connect voice service at $0.038 per minute,
billed per second, is $0.050 (pilot $0.056). Outbound telephony bills per second with a 60-second minimum per call, so 2.97
minutes; the India per-minute rate was not found on AWS pages, so the total is **$0.050 + 2.97 x T** (pilot $0.056 + 3.49 x T),
where T is the telephony rate per minute, plus about $0.0002 for the rest of AWS (estimate). At 1,000 farmers voice
service is about $50 a season; at 100,000 about $5,000, plus telephony. Connect has placed no call from our account, so this is arithmetic from published rates. Prices are Sydney (where the stack is deployed) and Mumbai (production estimate); see `docs/costs.md`.

**Why not ask everyone every morning?** The model must learn about frost it missed, which happens on nights Paala did
not call. But calling every farmer would cost money and wear out their patience. So a random check goes only to
farmers whose PIN had a near miss (probability from 0.05 up to their crop's call threshold), a 10% sample of them,
at most once per farmer per 14 nights, and never on warm nights. Under the first design (10% of all uncalled farmers
every night) random checks were about 78% of calls; now they are about 14% (`docs/costs.md`).

**Does it work better than the plain rule?** Not on catches or false alarms in this backtest. The bootstrap interval over the
nine winters for the difference includes zero (-7.0 to +5.5 points caught; -0.37 to +0.15 false calls). In the latest winter
(2025-26), the rule caught 54.8% and Paala 35.5%, with fewer calls. The case for Paala is the probabilities and the
feedback loop, not the headline catch rate.

**Does the feedback loop help?** On the station test with the policy that is deployed (answers from called farmers plus
near-miss checks, "A2"), the Brier score fell from 0.0522 to 0.0448 (95% interval [-0.0115, -0.0038]). The share of
answered-frost nights caught rose from 13.5% to 17.3%, but that interval includes zero ([-1.0, 9.1] points). False calls
rose from 0.30 to 0.42 per site per season. If more farmers answered (scenario A, a random 10% of all other nights),
the Brier score would be 0.0401, and in that scenario per-site shifts also beat one district-wide shift (0.0435). Part
of the gain is the correction of a warm bias in the label. A station is not a farmer; no real answers exist yet.

**Why fixed prompts rather than a language model?** The message is a safety instruction. It is short, reviewed in advance and
the same every time. A generated sentence could add a wrong detail.

**Why a proxy label?** Gridded data almost never reach 0 C. The label (ERA5 night minimum at or below 4 C with clear, calm
conditions) stands in for frost. The threshold is an assumption; the morning answers are the check against the field.

**Can it scale to every frost-prone district?** The model and PIN data cover Punjab, Haryana, Chandigarh and six
Rajasthan districts (92 grid points). Voice cost is linear in farmers. The current handlers read whole tables and pass
the call list through Step Functions state, which needs a queue-based design beyond a pilot. Open-Meteo's free API is
non-commercial; production needs a paid plan or another source.

**What did the deployment show?** On AWS (Sydney): a `/phone` sign-up, a Step Functions replay of 13 January 2026, the phone
rings, the Polly alert plays, the morning run asks, pressing 1 updates the dashboard at once, and re-running a night
calls nobody twice. The replayed nights use a model that never saw winter 2025-26. On 11 Jan it called 273 simulated
farmers and 182 of 207 answers were "no frost" (a false-alarm night). On 13 Jan it called 105 and 81 of 92 answers said
frost; per reanalysis 5 of the 8 pilot grid points had a frost-risk night. Answers are simulated, so this shows the
mechanism. It also showed a weakness: the corrections learned from 11 Jan lowered risk, and so calls, on 13 Jan. One night
of answers can over-correct.

**What blocks a real launch?** (1) Amazon Connect: it is denied on our account, so India number availability, outbound
calling to Indian mobiles, the telephony rate, contact flows and the missed-call sign-up are all untested. (2) Indian
rules for automated voice calls, not researched. (3) Expert review of the Hindi text and the irrigation advice. (4) A
field trial where real answers can be compared with the station and model results. (5) A forecast archive that matches
the 17:30 forecast, because the backtest used later model runs. (6) SageMaker training has not run (quota 0, increase
pending); the model was trained locally with the same code.

**What are the main risks?** A frost night with no call; a false alarm that teaches the farmer to ignore the phone;
the proxy label hiding a bias that only field answers will show; and farmers reporting different things as "frost".

## AI tools used

Claude Code, with Claude Opus 5.5 and Claude Sonnet 5.5, wrote most of the code and documents under the author's direction. Amazon Polly voices the Hindi prompts; the author narrates the demo video. Built from 17 December 2026 on.

## Sources

- Backtest: `docs/results.md` (`uv run python -m ml.evaluate`, `uv run python -m ml.report`).
- Feedback test: `docs/feedback-results.md` (`uv run python -m ml.feedback`).
- Costs and AWS prices fetched 2026-12-17: `docs/costs.md`.
- Down To Earth, 20 January 2023: https://www.downtoearth.org.in/climate-change/frost-causes-heavy-damage-to-potato-vegetable-crops-in-north-india-87256
- Down To Earth, 30 January 2023: https://www.downtoearth.org.in/agriculture/rain-frost-damage-acres-of-mustard-crop-sown-this-rabi-season-87375
