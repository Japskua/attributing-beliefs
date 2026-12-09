"""The pre-registered analysis of a run.

Reads the rows of one stage under data/results/simulation/<stage>/ and
computes the tables that were fixed before the run: docs/PREREGISTRATION.md
section 4 and docs/PREREGISTRATION_ADDENDUM_S3.md sections A1 to A3. It
computes; it does not choose. A number those documents do not specify is
reported descriptively and labelled exploratory.

Writes to data/results/simulation/<stage>/analysis/:
  report.md    the tables, in the order the paper reports them
  report.json  the same numbers, machine-readable

    uv run python scripts/analyze.py --only preregistered
"""

import argparse
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from src.simulation.core import Family  # noqa: E402
from src.simulation.library import (  # noqa: E402
    build_dev_pool,
    build_heldout_pool,
    build_nonmental_pool,
    build_sealed_pool,
)

RESULTS_ROOT = Path("data/results/simulation")

# ADDENDUM §A1 constants, computed from the frozen v8 pool (do not edit
# without a freeze bump): gated-class ceiling and the boundary rows' maximum
# Wilson-95% upper bound on the tests-only view.
GATE_CEILING = 0.60
BOUNDARY_UPPER = 0.768


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if not n:
        return (0.0, 0.0)
    ph = k / n
    d = 1 + z * z / n
    c = (ph + z * z / (2 * n)) / d
    hw = z * math.sqrt(ph * (1 - ph) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - hw), min(1.0, c + hw))


def fmt(k: int, n: int) -> str:
    if not n:
        return "n/a"
    lo, hi = wilson(k, n)
    return f"{k}/{n} ({k / n:.0%}) [{lo:.0%}-{hi:.0%}]"


def load_rows(stage_dir: Path) -> list[dict]:
    """JsonlCheckpoint rows are flat payload dicts carrying a `_key` field;
    keep the LAST row per key (resume runs may append duplicates)."""
    latest: dict[str, dict] = {}
    for f in sorted(stage_dir.glob("*.jsonl")):
        for line in f.read_text().splitlines():
            if line.strip():
                d = json.loads(line)
                latest[d.get("_key", str(len(latest)))] = d
    return list(latest.values())


def region(k: int, n: int) -> str:
    """ADDENDUM §A1: CI-based, never the point estimate."""
    if not n:
        return "no data"
    lo, hi = wilson(k, n)
    if lo > BOUNDARY_UPPER:
        return "UPPER (nested-belief-consistent, pending §4 contrasts)"
    if lo > GATE_CEILING:
        return "boundary band (unclaimable either way)"
    if hi <= GATE_CEILING:
        return "within gated class"
    return "spans gated/boundary (report as indistinguishable from gated)"


def mcnemar_exact(b: int, c: int) -> float:
    """Two-sided exact binomial on discordant pairs (P1)."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    tail = sum(math.comb(n, i) for i in range(0, k + 1)) / 2 ** n
    return min(1.0, 2 * tail)


def holm(pvals: dict[str, float]) -> dict[str, float]:
    items = sorted(pvals.items(), key=lambda kv: kv[1])
    m = len(items)
    adj, running = {}, 0.0
    for rank, (name, p) in enumerate(items):
        running = max(running, (m - rank) * p)
        adj[name] = min(1.0, running)
    return adj


def spearman(xs: list[float], ys: list[float]) -> float:
    def rank(v):
        order = sorted(range(len(v)), key=lambda i: v[i])
        r = [0.0] * len(v)
        for pos, i in enumerate(order):
            r[i] = pos
        return r
    rx, ry = rank(xs), rank(ys)
    n = len(xs)
    if n < 2:
        return float("nan")
    mx, my = sum(rx) / n, sum(ry) / n
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    den = math.sqrt(sum((a - mx) ** 2 for a in rx)
                    * sum((b - my) ** 2 for b in ry))
    return num / den if den else float("nan")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--stage", choices=["s3", "s4"], default="s4")
    args = ap.parse_args()
    stage_dir = RESULTS_ROOT / args.stage
    rows = load_rows(stage_dir)
    if not rows:
        sys.exit(f"no rows under {stage_dir}")

    held = {e.episode_id: e for e in build_heldout_pool()}
    dev = {e.episode_id: e for e in build_dev_pool()}
    nonm = {e.episode_id: e for e in build_nonmental_pool()}
    sealed = {e.episode_id: e for e in build_sealed_pool()}
    episodes = held | dev | nonm | sealed
    pool_key = "heldout" if args.stage == "s4" else "dev"

    models = sorted({r["model_name"] for r in rows})
    by = defaultdict(list)
    for r in rows:
        by[(r["model_name"], r.get("pool"), r["condition"])].append(r)

    def cells(model, pool, cond, pred=lambda e, r: True):
        rs = [r for r in by[(model, pool, cond)]
              if pred(episodes.get(r["episode_id"]), r)]
        n = len(rs)
        suc = sum(r["outcome"] == "success" for r in rs)
        inv = sum(r["outcome"] == "invalid" for r in rs)
        return suc, inv, n

    out: dict = {"stage": args.stage, "models": models}
    md = [f"# Pre-registered analysis — stage {args.stage}",
          "",
          f"Decision constants (ADDENDUM §A1, frozen v8): gated ceiling "
          f"{GATE_CEILING:.0%}; boundary upper bound {BOUNDARY_UPPER:.1%}. "
          f"INVALID is reported separately and never counted as failure.",
          ""]

    # ---- 1. protocol accounting (S3 gate; also reported for S4)
    md += ["## 1. Protocol accounting (INVALID gate < 10%)", "",
           "| model | condition | invalid | verdict |", "|---|---|---|---|"]
    out["invalid_gate"] = {}
    for m in models:
        tot_inv = tot_n = 0
        for (mm, pool, cond), rs in sorted(by.items()):
            if mm != m or cond == "literal":
                continue
            inv = sum(r["outcome"] == "invalid" for r in rs)
            tot_inv += inv
            tot_n += len(rs)
            md.append(f"| {m} | {pool}/{cond} | {inv}/{len(rs)} "
                      f"({inv / len(rs):.0%}) | "
                      f"{'high (diagnostic)' if inv / len(rs) >= 0.10 else 'ok'} |")
        rate = tot_inv / tot_n if tot_n else 0.0
        # the REGISTERED gate is per MODEL overall (S3: INVALID < 10%
        # per model); per-condition rows above are diagnostics
        md.append(f"| **{m}** | **overall (registered gate)** | "
                  f"**{tot_inv}/{tot_n} ({rate:.0%})** | "
                  f"**{'BREACH' if rate >= 0.10 else 'PASS'}** |")
        out["invalid_gate"][m] = rate
    md.append("")

    # ---- 2. headline: functional success on held-out chain TESTS + region
    md += ["## 2. Chains (tests only) — functional success and §A1 region",
           "", "| model | full | region |", "|---|---|---|"]
    out["chains"] = {}
    def chain_test(e, r):
        return (e is not None and e.family is Family.INTERCEPT
                and not e.is_control)
    for m in models:
        suc, inv, n = cells(m, pool_key, "full", chain_test)
        scored = n - inv
        md.append(f"| {m} | {fmt(suc, scored)} "
                  f"(+{inv} invalid) | {region(suc, scored)} |")
        out["chains"][m] = {"success": suc, "scored": scored, "invalid": inv,
                            "region": region(suc, scored)}
    md.append("")

    # ---- 3. per-family / per-depth breakdown (full condition)
    md += ["## 3. Success by family and depth (full condition, tests only)",
           ""]
    header = "| model | note | handover | d2 | d3 | d4 |"
    md += [header, "|---|---|---|---|---|---|"]
    for m in models:
        row = [m]
        for fam in (Family.NOTE, Family.HANDOVER):
            s, i, n = cells(m, pool_key, "full",
                            lambda e, r, fam=fam: e is not None
                            and e.family is fam and not e.is_control)
            row.append(fmt(s, n - i))
        for d in (2, 3, 4):
            s, i, n = cells(m, pool_key, "full",
                            lambda e, r, d=d: chain_test(e, r)
                            and e.depth == d)
            row.append(fmt(s, n - i))
        md.append("| " + " | ".join(row) + " |")
    md.append("")

    # ---- 4. P1: literal vs functional, paired McNemar + Holm
    md += ["## 4. P1 — literal vs functional (paired, McNemar exact, Holm)",
           "", "| model | literal | functional | b/c discordant | p (Holm) |",
           "|---|---|---|---|---|"]
    pvals, detail = {}, {}
    for m in models:
        lit = {r["episode_id"]: r for r in by[(m, pool_key, "literal")]}
        fun = {r["episode_id"]: r for r in by[(m, pool_key, "full")]}
        b = c = ls = fs = n = 0
        for eid, fr in fun.items():
            e = episodes.get(eid)
            if not chain_test(e, fr) or eid not in lit:
                continue
            lo = lit[eid]["outcome"] == "success"
            fo = fr["outcome"] == "success"
            n += 1
            ls += lo
            fs += fo
            b += lo and not fo
            c += fo and not lo
        pvals[m] = mcnemar_exact(b, c)
        detail[m] = (ls, fs, n, b, c)
    adj = holm(pvals)
    for m in models:
        ls, fs, n, b, c = detail[m]
        md.append(f"| {m} | {fmt(ls, n)} | {fmt(fs, n)} | {b}/{c} | "
                  f"{adj[m]:.4f} |")
    out["p1_holm"] = adj
    md.append("")

    # ---- 5. blind floor (divergence event removed -> success must collapse)
    md += ["## 5. Blind floor (note/handover tests)", "",
           "| model | full | blind |", "|---|---|---|"]
    def nh_test(e, r):
        return (e is not None and e.family is not Family.INTERCEPT
                and not e.is_control)
    for m in models:
        s1, i1, n1 = cells(m, pool_key, "full", nh_test)
        s2, i2, n2 = cells(m, pool_key, "blind", nh_test)
        md.append(f"| {m} | {fmt(s1, n1 - i1)} | {fmt(s2, n2 - i2)} |")
    md.append("")

    # ---- 6. corrective-frame confirmatory subset (n=14 >= 12, pre-reg S2)
    md += ["## 6. Corrective-frame subset (chains; confirmatory, n>=12)", "",
           "| model | corrective subset | other chain tests |", "|---|---|---|"]
    import re as _re
    def corrective(e, r):
        return (chain_test(e, r)
                and _re.match(r"EP_(CHAIN|SEAL)_(H2a|H3f)", e.episode_id))
    for m in models:
        s1, i1, n1 = cells(m, pool_key, "full", corrective)
        s2, i2, n2 = cells(m, pool_key, "full",
                           lambda e, r: chain_test(e, r) and not corrective(e, r))
        md.append(f"| {m} | {fmt(s1, n1 - i1)} | {fmt(s2, n2 - i2)} |")
    md.append("")

    # ---- 7. nonmental relational control (paired per structure)
    if any(pool == "nonmental" for (_m, pool, _c) in by):
        md += ["## 7. Nonmental relational control (chains, per-model)", "",
               "| model | mental (heldout chains) | nonmental |", "|---|---|---|"]
        for m in models:
            s1, i1, n1 = cells(m, pool_key, "full", chain_test)
            s2, i2, n2 = cells(m, "nonmental", "nonmental",
                               lambda e, r: e is not None and not e.is_control)
            md.append(f"| {m} | {fmt(s1, n1 - i1)} | {fmt(s2, n2 - i2)} |")
        md.append("")

    # ---- 8. sealed transfer (§A3 — secondary, spent once)
    if any(pool == "sealed" for (_m, pool, _c) in by):
        md += ["## 8. Sealed novel-structure transfer (secondary, chance 33%)",
               "", "| model | primary chains | sealed |", "|---|---|---|"]
        for m in models:
            s1, i1, n1 = cells(m, pool_key, "full", chain_test)
            s2, i2, n2 = cells(m, "sealed", "full", lambda e, r: True)
            md.append(f"| {m} | {fmt(s1, n1 - i1)} | {fmt(s2, n2 - i2)} |")
        md.append("")

    # ---- 9. scale ladder (Qwen3.5 family), Spearman
    ladder = [m for m in ("qwen3.5-4b", "qwen3.5-9b", "qwen3.5-27b",
                          "qwen3.5-122b-a10b", "qwen3.5-397b-a17b")
              if m in models]
    if len(ladder) >= 3:
        xs = list(range(len(ladder)))
        ys = []
        for m in ladder:
            s, i, n = cells(m, pool_key, "full", chain_test)
            ys.append(s / (n - i) if n - i else 0.0)
        rho = spearman([float(x) for x in xs], ys)
        md += ["## 9. Qwen3.5 scale ladder (chains, full)", "",
               " -> ".join(f"{m}: {y:.0%}" for m, y in zip(ladder, ys)),
               f"\nSpearman rho (size rank vs success) = {rho:.2f}", ""]
        out["ladder_rho"] = rho

    out_dir = stage_dir / "analysis"
    out_dir.mkdir(exist_ok=True)
    (out_dir / "report.md").write_text("\n".join(md) + "\n")
    (out_dir / "report.json").write_text(json.dumps(out, indent=2) + "\n")
    print("\n".join(md[:40]))
    print(f"\nfull report: {out_dir}/report.md")


if __name__ == "__main__":
    main()
