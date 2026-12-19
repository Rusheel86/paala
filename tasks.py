"""Task runner: uv run python tasks.py <local|backtest|test|demo-seed|deploy|destroy>"""
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PY = [sys.executable]
SHELL = sys.platform == "win32"   # so `npx` resolves to npx.cmd


def sh(cmd, cwd=ROOT):
    print("+", " ".join(cmd))
    r = subprocess.run(cmd, cwd=cwd, shell=SHELL)
    if r.returncode:
        sys.exit(r.returncode)


def deploy():
    sh(PY + ["-m", "ml.export"])
    shutil.copy(ROOT / "ml/export/model.json", ROOT / "functions/model.json")   # bundled fallback in the Lambda asset
    sh(["npx", "cdk", "deploy", "--all", "--require-approval", "never"], ROOT / "infra")


TARGETS = {
    "local": lambda: sh(PY + ["scripts/local_run.py"]),
    "backtest": lambda: [sh(PY + ["-m", m]) for m in ("ml.evaluate", "ml.report")],
    "test": lambda: sh(PY + ["-m", "pytest", "-q"]),
    "demo-seed": lambda: sh(PY + ["scripts/demo_seed.py"]),
    "deploy": deploy,
    "destroy": lambda: sh(["npx", "cdk", "destroy", "--all", "--force"], ROOT / "infra"),
}

if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in TARGETS:
        sys.exit("usage: python tasks.py {" + "|".join(TARGETS) + "}")
    TARGETS[sys.argv[1]]()
