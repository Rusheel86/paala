# Paala demo video script (3 minutes)

Earlier draft. The final narration lives in `video/`.

Target 3:00, under the 3-minute limit. Narration is about 390 words at a steady pace. Run on the phone simulator unless
Amazon Connect is confirmed working (it is not: this account denies Connect). Record the dashboard and simulator at
1080p; keep the browser at the same zoom throughout.

**Numbers that are simulated:** every farmer, sign-up, alert, answer and the dashboard's counts, shifts and
"predicted vs reported" chart come from the fixed-seed demo generator (`scripts/demo_seed.py`) and the live simulator.
The dashboard badge says "Simulated data". The weather in the seed is real: archived Open-Meteo forecasts replayed for 6 to 13 January 2026
(`scripts/demo_seed.py`). Tonight's live run places no calls (warm December), so do not rely on it for the demo. **Numbers that are real:** the backtest and station-test results and the pricing (all from the repo or
AWS pages). Say "simulated" out loud where marked.

Setup before recording: `uv run python tasks.py demo-seed` then `uv run python tasks.py local`,
dashboard open at `/`, simulator at `/phone` in a second tab, simulator phone number empty, call log cleared.

## 0:00 to 0:20  Hook

- **On screen:** Black, then one line of text: "Ground frost, Rajasthan, January 2023". Cut to the Down To Earth
  headline (https://www.downtoearth.org.in/climate-change/frost-causes-heavy-damage-to-potato-vegetable-crops-in-north-india-87256)
  with the "30 to 40 per cent" line highlighted. Then a plain feature phone photo or the simulator phone, screen dark.
- **Narration:** "On a clear winter night, frost can ruin a potato or mustard field before sunrise. In January 2023,
  farmers in Punjab reported losing up to eighty per cent of late potato. The fix is cheap: irrigate lightly that
  evening. But a farmer has to know that evening. Most weather apps need a smartphone. Paala uses a phone call."
- **Click path:** none (edited cuts).

## 0:20 to 1:20  Live: sign-up, 6 PM call, morning answer (simulator, simulated farmer)

- **On screen:** Simulator tab at `/phone`.
- **Narration, part 1 (0:20 to 0:40):** "This is the phone simulator. It runs the same flow as the real phone line. A farmer
  signs up with a missed call, then enters a PIN code and picks a crop."
- **Clicks:** type a ten-digit number in the phone field (a test number, not a real one) -> click the green call key ->
  Hindi welcome prompt plays and appears in the call log -> type a Sri Ganganagar PIN from the dashboard map (for example
  335001) on the keypad -> press 2 for potato -> sign-up confirmation plays. Click the red key.
- **Narration, part 2 (0:40 to 1:00):** "Now it is evening, and the forecast says frost is likely at this PIN. Paala rings."
  (Pause.) "In Hindi: frost is likely tonight, irrigate lightly between six and eight."
- **Clicks:** "Simulate tonight's alert" -> the keypad phone rings -> click the green key -> the alert plays, call log shows
  Hindi and English.
- **Narration, part 3 (1:00 to 1:20):** "Next morning, Paala asks one question: did you see frost? One for yes, two for no.
  The farmer presses one."
- **Clicks:** "Simulate tomorrow's morning call" -> green key -> press 1 -> thanks message plays. Click "Back to dashboard".

## 1:20 to 2:00  Dashboard: answers move the map (simulated data)

- **On screen:** Dashboard at `/`. "Simulated data" badge visible.
- **Narration:** "The dashboard shows frost risk by PIN code. Each morning answer shifts the forecast for that PIN. This
  switch shows the difference. With farmer answers, and forecast model only. This is a real cold night from January 2026, replayed with simulated
  farmers, so the switch shows the mechanism, not a result. On the right, each line is one PIN: hollow dot before the answers, filled dot
  after. Farmers are the weather stations."
- **Click path:** in the history strip, click the replayed night of 11 January 2026 so the map shows that night (the banner reads "Viewing 11 Jan 2026 (replay)"; "Back to tonight" returns) -> point at the map (colours by P(frost)) -> click
  "Forecast model only" -> pause 3 s -> click "With farmer answers" -> pause -> hover the "What the answers changed" panel ->
  click "Back to tonight" -> scroll slowly past the "Morning answers, as they arrive" list.

## 2:00 to 2:35  Architecture

- **On screen:** `docs/architecture.png` full screen; highlight each group as it is named.
- **Narration:** "At half past five each evening, EventBridge Scheduler starts a Step Functions workflow. Lambda functions fetch
  the forecast from Open-Meteo, score each PIN with a model trained in SageMaker, and pick who to call. Amazon Connect places the
  call, and Polly reads fixed Hindi prompts. We use fixed prompts, not generated text, because a farm warning must not be
  made up. Answers go to DynamoDB, and the model re-fits nightly. API Gateway and Amplify serve this dashboard.
  CloudWatch raises an alarm if a night fails."
- **Click path:** none; use zoom or highlight in the editor. The scheduler runs at 17:30 IST (`docs/contracts.md`) and the
  calls go out from there, so the farmer hears them at about 6 PM.

## 2:35 to 3:00  Results and cost

- **On screen:** Two-row table: backtest headline, then the cost line. Then the repo URL.
- **Narration:** "Backtest, nine winters, leave-one-winter-out. Against a plain forecast-temperature rule, Paala
  catches the same share of frost-risk nights, 41.7 per cent, with slightly fewer false calls: 0.68 against 0.77 per farmer
  per season. That difference is not statistically clear, and we say so. Its probabilities are better calibrated: Brier
  0.0109 against 0.0211. In a station test, learning from answers cut the error from 0.0522 to 0.0448. Cost: about three
  calls per farmer per season, around five cents of Connect voice charges. The India telephony rate we could not confirm,
  so we do not quote a total."
- **Click path:** none.

## Checks before submitting

- Total length under 3:00 with audio. Word count of the narration above: about 390.
- "Simulated" is said or shown in the live and dashboard segments.
- Do not show a real phone number, an AWS account id or the API URL's key if any.
