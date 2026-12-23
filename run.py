"""Run everything: python run.py   (--keep-data: only check the lake that is there)"""
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent

if __name__ == "__main__":
    keep = "--keep-data" in sys.argv and (ROOT / "data" / "raw").exists()
    steps = [["check_results"]] if keep else [["generate"], ["lake", "--until", "2025-11"], ["lake"], ["check_results"]]
    if not keep:
        shutil.rmtree(ROOT / "data" / "lake", ignore_errors=True)
    for step, *more in steps:                               # the lake loads year one first, then only what is new
        subprocess.run([sys.executable, "-X", "utf8", f"pipeline/{step}.py", *more], cwd=ROOT, check=True)
