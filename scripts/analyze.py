#!/usr/bin/env python3
"""Recompute every number reported in the paper from the raw model responses.

Runs the four parts of the analysis in order. Each part reads the responses
under data/results/simulation/ and writes a report there. No model is
called. Nothing is random except one bootstrap, which is seeded.

    uv run python scripts/analyze.py                  # all four parts
    uv run python scripts/analyze.py --only probes    # one part
    uv run python scripts/analyze.py --verbose        # print the tables too

A later part first checks numbers that an earlier part reported and stops on
a mismatch, so the parts run in the order below.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = "data/results/simulation"

# module in scripts/analysis/, its arguments, what it computes, its report
PARTS = [
    ("preregistered", ["--stage", "s4"],
     "the pre-registered tables of the main run",
     f"{RESULTS}/s4/analysis/report.md"),
    ("probes", [],
     "the conditions added to the main run",
     f"{RESULTS}/probes_report.md"),
    ("after_review", [],
     "the corrections and the two further runs made after peer review",
     f"{RESULTS}/after_review/report.md"),
    ("probe_errors", [],
     "the kinds of wrong answer under each instruction",
     f"{RESULTS}/probe_errors/report.md"),
]


def main() -> int:
    ap = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    ap.add_argument("--only", choices=[name for name, *_ in PARTS], help="run one part")
    ap.add_argument("--verbose", action="store_true", help="print each part's own output")
    args = ap.parse_args()

    for name, extra, what, report in PARTS:
        if args.only and name != args.only:
            continue
        print(f"{name}: {what}", flush=True)
        done = subprocess.run(
            [sys.executable, "-m", f"scripts.analysis.{name}", *extra],
            cwd=ROOT, capture_output=not args.verbose, text=True)
        if done.returncode != 0:
            if not args.verbose:
                print(done.stdout[-3000:])
                print(done.stderr[-3000:], file=sys.stderr)
            print(f"{name} stopped with an error; the later parts were not run.",
                  file=sys.stderr)
            return done.returncode
        print(f"  wrote {report}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
