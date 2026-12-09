"""The kinds of wrong answer under each instruction (addendum section A13.1).

Reclassifies the failures on the chain tests with the classifier of section
A12.4, in the default condition and under the step-by-step instruction and
its two writing controls (cot/, after_review_cot/, filler/, describe/). It
computes; it does not choose. It calls no model and writes only to
data/results/simulation/probe_errors/.

Before reporting, it checks its default-condition counts against the table
in after_review/report.json and stops on any mismatch.

    uv run python scripts/analyze.py --only probe_errors
"""

from __future__ import annotations

import json
import statistics
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from scripts.analysis.after_review import (  # noqa: E402
    HELDOUT,
    RESULTS,
    chain_rows,
    classify_corrected,
    counts,
    stage,
    table,
)

OUT = RESULTS / "probe_errors"
CATEGORIES = ["true venue", "original venue", "other venue", "not a venue",
              "no location"]
# stage directory -> (pool, condition) of its chain-test rows
PROBES = {
    "cot": ("heldout_cot", "full_cot"),
    "after_review_cot": ("heldout_cot", "full_cot"),
    "filler": ("heldout_filler", "full_filler"),
    "describe": ("heldout_describe", "full_describe"),
}
KEEPS_ERROR = 0.25          # §A13.1: above this share, the model keeps the error
FILLER_LEAVES = 0.75        # §A13.1: median share at or above this = left in place


def failures(rows: list[dict]) -> Counter:
    c: Counter = Counter()
    for r in rows:
        if r["outcome"] == "failure":
            c[classify_corrected(r["action"], HELDOUT[r["episode_id"]])] += 1
    return c


def probe_rows(rows: list[dict], name: str) -> list[dict]:
    pool, condition = PROBES[name]
    return chain_rows(rows, pool, condition)


def main() -> None:
    s4 = stage("s4")
    earlier = json.loads((RESULTS / "after_review" / "report.json").read_text())

    default = {m: failures(chain_rows(rows, "heldout", "full"))
               for m, rows in s4.items()}
    for m, expect in earlier["errors"]["corrected"].items():
        got = {k: v for k, v in default[m].items() if v}
        if got != expect:
            raise SystemExit(f"§A12.4 mismatch for {m}: {got} != {expect}")

    report: dict = {"default": {}, "probes": {}, "readings": {}}
    lines = ["# The kinds of wrong answer under each instruction", "",
             "Declared in docs/PREREGISTRATION_ADDENDUM_S3.md §A13; "
             "exploratory; alters no pre-registered number. Chain-test "
             "failures by the §A12.4 classifier. The default-condition "
             "counts reproduce the §A12.4 table exactly.", ""]

    shares: dict[str, dict[str, float]] = {}
    for name in PROBES:
        models = stage(name)
        if not models:
            continue
        body = []
        report["probes"][name] = {}
        shares[name] = {}
        for m in sorted(models):
            rows = probe_rows(models[m], name)
            if not rows or m not in default:
                continue
            _, scored, invalid = counts(rows)
            c = failures(rows)
            d = default[m]
            _, d_scored, _ = counts(chain_rows(s4[m], "heldout", "full"))
            share = (c["true venue"] / d["true venue"]) if d["true venue"] else None
            if share is not None:
                shares[name][m] = share
            report["probes"][name][m] = {
                "default": dict(d), "default_scored": d_scored,
                "probe": dict(c), "probe_scored": scored,
                "probe_invalid": invalid, "share_kept": share,
            }
            body.append([m, f"{d['true venue']} / {sum(d.values())}", d_scored,
                         f"{c['true venue']} / {sum(c.values())}", scored,
                         invalid, "—" if share is None else f"{share:.0%}"])
        lines += [f"## {name}", "",
                  "True-venue failures / all failures, by default and under "
                  "the instruction. *kept* is the instructed true-venue count "
                  "as a share of the default count.", ""]
        lines += table(["model", "default true / failures", "default scored",
                        "instructed true / failures", "instructed scored",
                        "instructed INVALID", "kept"], body)
        lines.append("")

    elicited = {**shares.get("cot", {}), **shares.get("after_review_cot", {})}
    keeps = sorted(m for m, s in elicited.items() if s > KEEPS_ERROR)
    removed = sorted(m for m, s in elicited.items() if s <= KEEPS_ERROR)
    report["readings"]["elicitation"] = {"keeps_error": keeps,
                                         "error_removed": removed}
    lines += ["## Readings fixed in §A13.1", "",
              f"- **Elicitation.** True-venue failures fall to at most a "
              f"quarter of the default count in {len(removed)} of "
              f"{len(elicited)} models with a default count above zero. "
              f"Keeping the error (above a quarter): "
              f"{', '.join(keeps) if keeps else 'none'}."]
    if shares.get("filler"):
        med = statistics.median(shares["filler"].values())
        left = med >= FILLER_LEAVES
        report["readings"]["filler"] = {"median_share_kept": med,
                                        "left_in_place": left}
        lines.append(
            f"- **Filler.** The median model keeps {med:.0%} of its default "
            f"true-venue count, so the error is "
            f"{'left in place' if left else 'not left in place as §A13.1 defines it'}.")
    lines.append("")

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "report.md").write_text("\n".join(lines))
    (OUT / "report.json").write_text(json.dumps(report, indent=1, sort_keys=True))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
