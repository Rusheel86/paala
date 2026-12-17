"""Build web/ and push it to Amplify Hosting (manual deployment, no repo connection).

Usage (from infra/, venv active, AWS creds set):  python deploy_web.py [--stack PaalaStack]
"""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

import boto3

WEB = Path(__file__).resolve().parent.parent / "web"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stack", default="PaalaStack")
    ap.add_argument("--branch", default="main")
    ap.add_argument("--skip-build", action="store_true")
    a = ap.parse_args()

    cfn = boto3.client("cloudformation")
    outs = {o["OutputKey"]: o["OutputValue"]
            for o in cfn.describe_stacks(StackName=a.stack)["Stacks"][0]["Outputs"]}
    api_url, app_id = outs["ApiUrl"], outs["AmplifyAppId"]

    if not a.skip_build:
        env = {**os.environ, "VITE_API_URL": api_url}
        subprocess.run("npm ci" if (WEB / "package-lock.json").exists() else "npm install",
                       cwd=WEB, shell=True, check=True)
        subprocess.run("npm run build", cwd=WEB, shell=True, check=True, env=env)
    dist = WEB / "dist"
    if not dist.is_dir():
        sys.exit(f"{dist} not found; build failed?")

    with tempfile.TemporaryDirectory() as tmp:
        zpath = shutil.make_archive(str(Path(tmp) / "site"), "zip", dist)
        amp = boto3.client("amplify")
        dep = amp.create_deployment(appId=app_id, branchName=a.branch)
        with open(zpath, "rb") as f:
            req = urllib.request.Request(dep["zipUploadUrl"], data=f.read(), method="PUT",
                                         headers={"Content-Type": "application/zip"})
            urllib.request.urlopen(req).close()
        amp.start_deployment(appId=app_id, branchName=a.branch, jobId=dep["jobId"])
        while True:
            status = amp.get_job(appId=app_id, branchName=a.branch, jobId=dep["jobId"])["job"]["summary"]["status"]
            print("amplify:", status)
            if status in ("SUCCEED", "FAILED", "CANCELLED"):
                break
            time.sleep(5)
    if status != "SUCCEED":
        sys.exit(1)
    print(f"https://{a.branch}.{outs['AmplifyDefaultDomain']}")


if __name__ == "__main__":
    main()
