#!/usr/bin/env bash
# Rebuild the final video from the captures in cache/cap (phone, dash) and the recorded narration in cache/nar.
# Re-capture first if needed (needs the live system, a reset seed, AWS creds):
#   uv run python ../scripts/seed_aws.py --reset ; node cap/phone.mjs ; node cap/dash.mjs ; bash aws_data.sh <exec-id from cache/cap/phone_runs.json>
#   uv run --with faster-whisper python voice.py         # cut the author's recording into cache/nar (narrate.py is the older Polly version)
set -euo pipefail
cd "$(dirname "$0")"; export PATH="$PATH:/c/Users/rushe/AppData/Local/Microsoft/WinGet/Links" PYTHONIOENCODING=utf8
node render.mjs timeline
python mix.py
node render.mjs frames 4
total=$(python -c "import json;print(round(json.load(open('cache/timeline.json',encoding='utf8'))['total'],3))")
ffmpeg -y -v error -framerate 30 -i cache/frames/%05d.jpg -i cache/audio.wav -c:v libx264 -preset slow -crf 17 -pix_fmt yuv420p -r 30 -c:a aac -b:a 192k -ar 48000 -movflags +faststart -t "$total" out/paala-demo.mp4
python mkstills.py
ls -la out
