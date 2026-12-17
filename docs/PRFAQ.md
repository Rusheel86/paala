# Paala PR/FAQ

Working-backwards document for a pilot. Numbers come from `docs/results.md`, `docs/feedback-results.md` and
`docs/costs.md`; the README summarises this file. Items marked TODO(verify) are not yet checked.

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
0.0401. Paala runs on Amazon Connect, Amazon Polly, AWS Step Functions, AWS Lambda, Amazon DynamoDB, Amazon S3 and
Amazon SageMaker. The pilot has not yet called a real farmer.

## Customer FAQ

**Do I need a smartphone or internet?** No. Sign-up and every call use voice and the keypad.

**How often will you call?** Only when frost is likely at your PIN code, and never more than twice in any seven nights.
In the Sri Ganganagar backtest, calling at a probability of 0.2 or above meant 1.49 calls per farmer per season (1 December to 15 February), and 0.3 or above meant 0.75.
Morning question calls are extra: one after each warning, plus a random 10% sample of other farmers each night.

**What if there is no frost after you call?** You irrigated lightly for one evening. In the backtest, about 0.7 calls
per farmer per season were false alarms. Pressing 2 the next morning makes the forecast for your PIN a little lower next time.

**What if frost comes and you did not call?** It happens. The backtest missed about 58% of frost-risk nights, about as many as the
simple rule. Do not rely on Paala alone.

**Who hears my number?** The phone number is stored so we can call it, never printed in logs, and never shown on the
dashboard. The dashboard shows PIN-level counts.

**What does it cost me?** Not decided. TODO(verify): who pays for the calls (farmer, government or a sponsor).

## Internal FAQ

**What is the real cost per farmer per season?** Detail and sources: `docs/costs.md`. A farmer gets about 11.5 calls
a season (1.49 alerts, 1.49 morning calls after alerts, 7.55 random-sample morning calls, and one sign-up call).
Amazon Connect voice service at $0.038 per minute, billed per second, is $0.105. Outbound telephony bills per
second with a 60-second minimum per call, so 11.5 minutes; the India per-minute rate was not found on AWS pages, so
the total is $0.105 + 11.5 x rate, plus about $0.0007 for the rest of AWS (estimate). At 1,000 farmers voice service
is about $105 a season; at 100,000 about $10,500 plus telephony. About 78% of calls are the random feedback sample;
that fraction is one setting (`FEEDBACK_SAMPLE`).

**Does it work better than the plain rule?** Not on catches or false alarms in this backtest. The bootstrap interval over the
nine winters for the difference includes zero (-7.0 to +5.5 points caught; -0.37 to +0.15 false calls). In the latest winter
(2025-26), the rule caught 54.8% and Paala 35.5%, with fewer calls. The case for Paala is the probabilities and the
feedback loop, not the headline catch rate.

**Does the feedback loop help?** On the station test, yes for the error score and for per-site over district-wide
shifts: Brier 0.0522 to 0.0401 (95% interval [-0.0195, -0.0057]), against 0.0435 for one district-wide shift. False calls rose from 0.30
to 0.43 per site per season, and part of the gain is the correction of a warm bias in the label. A station is not a
farmer; no real answers exist yet.

**Why fixed prompts rather than a language model?** The message is a safety instruction. It is short, reviewed in advance and
the same every time. A generated sentence could add a wrong detail.

**Why a proxy label?** Gridded data almost never reach 0 C. The label (ERA5 night minimum at or below 4 C with clear, calm
conditions) stands in for frost. The threshold is an assumption; the morning answers are the check against the field.

**Can it scale to every frost-prone district?** The model and PIN data cover Punjab, Haryana, Chandigarh and six
Rajasthan districts (92 grid points). Voice cost is linear in farmers. The current handlers read whole tables and pass
the call list through Step Functions state, which needs a queue-based design beyond a pilot. Open-Meteo's free API is
non-commercial; production needs a paid plan or another source.

**What blocks a real launch?** (1) Amazon Connect: India number availability, outbound calling to Indian mobiles and
the telephony rate. TODO(verify), being checked Saturday. (2) Indian rules for automated voice calls. TODO(verify).
(3) Expert review of the Hindi text and the irrigation advice. (4) A field trial where real answers can be compared
with the station and model results. (5) A forecast archive that matches the 17:30 forecast, because the backtest used
later model runs.

**What are the main risks?** A frost night with no call; a false alarm that teaches the farmer to ignore the phone;
the proxy label hiding a bias that only field answers will show; and farmers reporting different things as "frost".

## Sources

- Backtest: `docs/results.md` (`uv run python -m ml.evaluate`, `uv run python -m ml.report`).
- Feedback test: `docs/feedback-results.md` (`uv run python -m ml.feedback`).
- Costs and AWS prices fetched 2026-12-17: `docs/costs.md`.
- Down To Earth, 20 January 2023: https://www.downtoearth.org.in/climate-change/frost-causes-heavy-damage-to-potato-vegetable-crops-in-north-india-87256
- Down To Earth, 30 January 2023: https://www.downtoearth.org.in/agriculture/rain-frost-damage-acres-of-mustard-crop-sown-this-rabi-season-87375
