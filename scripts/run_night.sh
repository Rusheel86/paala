#!/usr/bin/env bash
# Run the nightly or morning workflow on AWS and wait for it: scripts/run_night.sh nightly|morning [YYYY-MM-DD]
# With a replayed date (6-13 Jan 2026) the archived forecast of that night is used.
set -euo pipefail
key=$([ "$1" = morning ] && echo MorningStateMachineArn || echo NightlyStateMachineArn)
arn=$(aws cloudformation describe-stacks --stack-name PaalaStack --query "Stacks[0].Outputs[?OutputKey=='$key'].OutputValue" --output text)
input=$([ -n "${2:-}" ] && echo "{\"night\":\"$2\"}" || echo '{}')
ex=$(aws stepfunctions start-execution --state-machine-arn "$arn" --input "$input" --query executionArn --output text)
while s=$(aws stepfunctions describe-execution --execution-arn "$ex" --query status --output text); [ "$s" = RUNNING ]; do sleep 2; done
echo "$1 ${2:-tonight}: $s"; echo "${ex##*:}"
[ "$s" = SUCCEEDED ]
