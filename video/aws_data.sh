#!/usr/bin/env bash
# Pull the real AWS data the scenes draw from: Step Functions history of the replayed nightly run and CloudWatch metrics.
# usage: bash aws_data.sh <nightly-execution-id>   (the id printed by scripts/run_night.sh nightly 2026-01-13)
set -euo pipefail
export AWS_PROFILE=${AWS_PROFILE:-paala} AWS_REGION=ap-southeast-2 AWS_PAGER="" MSYS_NO_PATHCONV=1
cd "$(dirname "$0")"; mkdir -p cache
arn=$(aws cloudformation describe-stacks --stack-name PaalaStack --query "Stacks[0].Outputs[?OutputKey=='NightlyStateMachineArn'].OutputValue" --output text)
aws stepfunctions get-execution-history --execution-arn "${arn/stateMachine/execution}:$1" --output json > cache/sf_nightly_raw.json
python sf_summary.py
S=$(date -u -d '-3 hours' +%FT%TZ); E=$(date -u +%FT%TZ)
for k in Nightly Morning; do
  a=$(aws cloudformation describe-stacks --stack-name PaalaStack --query "Stacks[0].Outputs[?OutputKey=='${k}StateMachineArn'].OutputValue" --output text)
  aws cloudwatch get-metric-statistics --namespace AWS/States --metric-name ExecutionsSucceeded --dimensions Name=StateMachineArn,Value=$a --start-time $S --end-time $E --period 300 --statistics Sum --query 'sort_by(Datapoints,&Timestamp)[].[Timestamp,Sum]' --output json > cache/cw_$k.json
done
