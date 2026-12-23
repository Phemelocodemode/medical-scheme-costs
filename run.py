"""Run everything: python run.py   (--keep-data: don't make the raw files again)"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def run(*args, cwd=ROOT):
    subprocess.run([sys.executable, "-X", "utf8", *args], cwd=cwd, check=True)


if __name__ == "__main__":
    if "--keep-data" not in sys.argv or not (ROOT / "data" / "raw").exists():
        run("pipeline/generate.py")
    run("-c", "import sys; from dbt.cli.main import cli; sys.argv[0] = 'dbt'; cli()", "build", "--profiles-dir", ".", "--quiet", cwd=ROOT / "dbt")
    print("dbt: all models built and tested")
    run("pipeline/check_results.py")
