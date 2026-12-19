"""Synthesize every Hindi prompt in flows/prompts_hi.json with Amazon Polly (SATURDAY USE; needs AWS credentials).

    uv run python scripts/make_audio.py --bucket <paala-bucket>

Voice Kajal, neural engine, hi-IN, mp3. Writes web/public/audio/<id>.mp3 and uploads to s3://<bucket>/prompts/<id>.mp3.
"""
import argparse
import json
from pathlib import Path

import boto3

ROOT = Path(__file__).resolve().parents[1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bucket")
    ap.add_argument("--region", default="ap-southeast-2")
    a = ap.parse_args()
    polly = boto3.client("polly", region_name=a.region)
    s3 = boto3.client("s3", region_name=a.region) if a.bucket else None
    out = ROOT / "web" / "public" / "audio"
    out.mkdir(parents=True, exist_ok=True)
    prompts = json.loads((ROOT / "flows" / "prompts_hi.json").read_text(encoding="utf-8"))
    for pid, p in prompts.items():
        if pid.startswith("_"):
            continue
        audio = polly.synthesize_speech(Text=p["hi"], VoiceId="Kajal", Engine="neural", LanguageCode="hi-IN",
                                        OutputFormat="mp3")["AudioStream"].read()
        (out / f"{pid}.mp3").write_bytes(audio)
        if s3:
            s3.put_object(Bucket=a.bucket, Key=f"prompts/{pid}.mp3", Body=audio, ContentType="audio/mpeg")
        print(pid, len(audio))


if __name__ == "__main__":
    main()
