# Credits and third-party assets (demo video)

Everything below is open source or an AWS service the project already uses. No stock footage, music, icons or templates.

| Asset | Use | Licence / terms |
|---|---|---|
| Mukta (Ek Type) | all English text and captions | SIL Open Font License 1.1 (`fonts/OFL-Mukta.txt`) |
| Noto Sans Devanagari (Google) | Hindi text | SIL OFL 1.1 (`fonts/OFL-NotoSansDevanagari.txt`) |
| JetBrains Mono | terminal panel | SIL OFL 1.1 (`fonts/OFL-JetBrainsMono.txt`) |
| Playwright (`playwright-core`) + Chromium | headless capture of the live site, frame-by-frame rendering of the scene page | Apache-2.0 / BSD-style (Chromium) |
| FFmpeg | encoding, audio mixing, loudness normalisation, loudness measurement | LGPL/GPL (used as a command-line tool) |
| Amazon Polly (Kajal, neural, en-IN) | English narration | AWS service, used from the project's own account |
| Hindi prompts `web/public/audio/*.mp3` | the real prompts of the product (Polly, Kajal, hi-IN) | project's own files |
| Ring tone | synthesised in `mix.py` (sine tones, no sample) | n/a |
| OpenStreetMap contributors (map tiles seen in the dashboard recording) | dashboard map | ODbL, attribution shown in the recording and end card |
| Open-Meteo (weather data behind the dashboard) | forecasts replayed for 6 to 13 Jan 2026 | CC BY 4.0, attributed on the end card |
| Down To Earth, "Frost causes heavy damage to potato, vegetable crops in north India", 20 Jan 2023 | one fact (30 to 40 per cent damage in some fields) cited on screen with the source | cited, not reproduced beyond the headline |
| AWS CloudWatch / CloudFormation / Step Functions data | real numbers from this account, drawn in the scene page; account id and ARNs are not shown | n/a |

No music. Everything else (night field, thermometer, architecture, charts, cursor) is drawn in HTML/SVG in `scenes/`.
