#!/usr/bin/env python3
"""Run the 200-question golden dataset and print the scorecard.

Exit code is non-zero when any case fails, so this can gate a deploy.
Baseline 2026-12-27: 182/200 (refuse 49/49, escalate 27/35) — see
docs/eval-plan.md for the failure taxonomy.
"""
import pathlib
import runpy
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.argv = ["run_evals.py"]
try:
    runpy.run_path(str(ROOT / "evals/run_evals.py"), run_name="__main__")
except SystemExit as exc:
    raise SystemExit(exc.code)
