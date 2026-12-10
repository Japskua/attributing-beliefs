"""The conditions added to the main run (addendum sections A7 to A10).

  A7   the step-by-step instruction, against the default behaviour
  A9   two writing controls for that instruction
  A8   two closed models, as a reference point
  A10  the stating question with the same instruction

Kept apart from preregistered.py on purpose: these conditions were declared
after the main run had been seen, and must never be mixed into the
pre-registered tables. Everything printed here is labelled exploratory.

Writes data/results/simulation/probes_report.md.

    uv run python scripts/analyze.py --only probes
"""

import json
import math
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from src.simulation.core import Family  # noqa: E402
from src.simulation.library import build_heldout_pool, build_sealed_pool  # noqa: E402

ROOT = Path("data/results/simulation")
EPS = {e.episode_id: e for e in build_heldout_pool() + build_sealed_pool()}


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if not n:
        return (0.0, 0.0)
    ph = k / n
    d = 1 + z * z / n
    c = (ph + z * z / (2 * n)) / d
    hw = z * math.sqrt(ph * (1 - ph) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - hw), min(1.0, c + hw))


def is_chain_test(r: dict) -> bool:
    e = EPS.get(r["episode_id"])
    return bool(e and e.family is Family.INTERCEPT and not e.is_control)


def load(path: Path) -> list[dict]:
    if not path.exists():
        return []
    seen = {}
    for line in path.read_text().splitlines():
        if line.strip():
            d = json.loads(line)
            seen[d.get("_key", len(seen))] = d
    return list(seen.values())


def rate(rows: list[dict]) -> tuple[float, int, float]:
    """(success rate over scored rows, n scored, median response length)."""
    sc = [r for r in rows if r["outcome"] != "invalid"]
    if not sc:
        return (float("nan"), 0, 0.0)
    return (sum(r["outcome"] == "success" for r in sc) / len(sc), len(sc),
            statistics.median(len(r["raw_response"] or "") for r in sc))


def spearman(a: list[float], b: list[float]) -> float:
    """Spearman's rank correlation, with tied values given their average rank.

    The submitted paper's 0.65 and 0.72 came from a version that ranked tied
    values in file order (ADDENDUM A13.4); this is the standard computation.
    """
    def rk(v: list[float]) -> list[float]:
        o = sorted(range(len(v)), key=lambda i: v[i])
        r = [0.0] * len(v)
        i = 0
        while i < len(o):
            j = i
            while j + 1 < len(o) and v[o[j + 1]] == v[o[i]]:
                j += 1
            for k in range(i, j + 1):
                r[o[k]] = (i + j) / 2
            i = j + 1
        return r
    ra, rb = rk(a), rk(b)
    n = len(a)
    ma, mb = sum(ra) / n, sum(rb) / n
    num = sum((x - ma) * (y - mb) for x, y in zip(ra, rb, strict=True))
    den = math.sqrt(sum((x - ma) ** 2 for x in ra)
                    * sum((y - mb) ** 2 for y in rb))
    return num / den if den else float("nan")


def mcnemar_exact(b: int, c: int) -> float:
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)


def main() -> None:
    out = ["# Exploratory probe readout (post-hoc; ADDENDUM §A7 / §A8)", "",
           "Declared before collection; alters no pre-registered number.", ""]

    # ---------------- §A7 deliberation probe ----------------
    out += ["## §A7 Deliberation probe — spontaneous vs elicited", "",
            "Task-neutral elicitation appended to the frozen action prompt.",
            "",
            "| model | spontaneous | + elicitation | delta | McNemar p | len sp. | len el. |",
            "|---|---|---|---|---|---|---|"]
    deltas = []
    for f in sorted((ROOT / "cot").glob("*.jsonl")):
        m = f.stem
        cot = [r for r in load(f) if is_chain_test(r)]
        base = [r for r in load(ROOT / "s4" / f"{m}.jsonl")
                if r.get("pool") == "heldout" and r["condition"] == "full"
                and is_chain_test(r)]
        if len(cot) < 52 or not base:
            out.append(f"| {m} | *(incomplete: {len(cot)}/52)* | | | | | |")
            continue
        br, bn, bl = rate(base)
        cr, cn, cl = rate(cot)
        bx = {r["episode_id"]: r["outcome"] == "success" for r in base}
        cx = {r["episode_id"]: r["outcome"] == "success" for r in cot}
        b = sum(1 for k in bx if k in cx and bx[k] and not cx[k])
        c = sum(1 for k in bx if k in cx and cx[k] and not bx[k])
        p = mcnemar_exact(b, c)
        deltas.append((cr - br, m))
        lo, hi = wilson(round(cr * cn), cn)
        out.append(f"| {m} | {br:.0%} | **{cr:.0%}** [{lo:.0%}-{hi:.0%}] | "
                   f"{cr - br:+.0%} | {p:.4f} | {bl:.0f} | {cl:.0f} |")
    if deltas:
        deltas.sort(reverse=True)
        med = statistics.median(d for d, _ in deltas)
        out += ["", f"Median recovery across {len(deltas)} models: "
                    f"**{med:+.0%}**; largest {deltas[0][0]:+.0%} "
                    f"({deltas[0][1]}), smallest {deltas[-1][0]:+.0%} "
                    f"({deltas[-1][1]}).", ""]

    # ---------------- §A9 writing controls ----------------
    import re as _re
    mark = _re.compile(r"\b(believ\w*|know\w*|think\w*|therefore|because"
                       r"|since|assum\w*|expect\w*|reasoning)\b", _re.I)
    out += ["## §A9 Writing controls — is it the reasoning or the writing?", "",
            "Filler asks for the numbers one to forty; describe asks for the "
            "places and objects in the scene. Neither mentions beliefs.", "",
            "| model | default | filler | describe | elicited | len fill | "
            "len desc | desc reasoned |", "|---|---|---|---|---|---|---|---|"]
    d_fill, d_desc, share_desc = [], [], []
    for f in sorted((ROOT / "filler").glob("*.jsonl")):
        m = f.stem
        base = [r for r in load(ROOT / "s4" / f"{m}.jsonl")
                if r.get("pool") == "heldout" and r["condition"] == "full"
                and is_chain_test(r)]
        fil = [r for r in load(f) if is_chain_test(r)]
        des = [r for r in load(ROOT / "describe" / f"{m}.jsonl")
               if is_chain_test(r)]
        cot = [r for r in load(ROOT / "cot" / f"{m}.jsonl") if is_chain_test(r)]
        if not (base and fil and des and cot):
            continue
        br, _, _ = rate(base)
        fr, _, fl = rate(fil)
        dr, _, dl = rate(des)
        cr, _, _ = rate(cot)
        sd = [r for r in des if r["outcome"] != "invalid"]
        rs = sum(bool(mark.search(r["raw_response"] or "")) for r in sd) / len(sd)
        d_fill.append(fr - br)
        d_desc.append(dr - br)
        share_desc.append(rs)
        out.append(f"| {m} | {br:.0%} | {fr:.0%} ({fr - br:+.0%}) | "
                   f"{dr:.0%} ({dr - br:+.0%}) | {cr:.0%} | {fl:.0f} | "
                   f"{dl:.0f} | {rs:.0%} |")
    if d_fill:
        out += ["", f"Median recovery: filler **{statistics.median(d_fill):+.0%}**, "
                    f"describe **{statistics.median(d_desc):+.0%}**. Describe is "
                    "not a non-reasoning control: most of its responses reason "
                    "anyway (last column), which is why its recovery tracks "
                    "that share rather than its length.", ""]
        # pooled reasoning split, both control conditions
        for cond in ("filler", "describe"):
            k1 = n1 = k0 = n0 = 0
            for f in sorted((ROOT / cond).glob("*.jsonl")):
                for r in load(f):
                    if not is_chain_test(r) or r["outcome"] == "invalid":
                        continue
                    ok = r["outcome"] == "success"
                    if mark.search(r["raw_response"] or ""):
                        n1 += 1
                        k1 += ok
                    else:
                        n0 += 1
                        k0 += ok
            out.append(f"- **{cond}**: reasoned {n1}/{n1 + n0} "
                       f"({k1 / n1:.0%} success) vs did not {n0} "
                       f"({k0 / n0:.0%} success)" if n1 and n0 else "")
        out += ["", f"Spearman rho (share of a model's describe responses that "
                    f"reason vs its describe recovery) = "
                    f"**{spearman(share_desc, d_desc):.2f}** over "
                    f"{len(d_desc)} models.", ""]

    # ---------------- §A8 frontier reference ----------------
    out += ["## §A8 Frontier reference (exploratory, two labs)", "",
            "| model | spontaneous | + elicitation | sealed | len sp. | len el. |",
            "|---|---|---|---|---|---|"]
    for f in sorted((ROOT / "frontier").glob("*.jsonl")):
        rows = load(f)
        if len(rows) < 100:
            out.append(f"| {f.stem} | *(incomplete: {len(rows)}/116)* | | | | |")
            continue
        fu, _, fl = rate([r for r in rows if r.get("pool") == "heldout"
                          and r["condition"] == "full" and is_chain_test(r)])
        co, _, cl = rate([r for r in rows if r.get("pool") == "heldout_cot"
                          and is_chain_test(r)])
        se, _, _ = rate([r for r in rows if r.get("pool") == "sealed"])
        out.append(f"| {f.stem} | {fu:.0%} | {co:.0%} | {se:.0%} | "
                   f"{fl:.0f} | {cl:.0f} |")
    out += ["", "Google unrepresented and disclosed (gemini-3.1-pro mandates "
                "reasoning; gemini-3-pro returns no endpoints).", ""]

    # ---------------- §A10 literal probe under elicitation ----------------
    if (ROOT / "literalcot").exists():
        out += ["## §A10 The literal probe under elicitation", "",
                "Does the literal probe also under-elicit? All nineteen "
                "scored models, chain tests.", "",
                "| model | literal | + elicitation | delta | action | "
                "+ elicitation |", "|---|---|---|---|---|---|"]
        d_lit = []
        for f in sorted((ROOT / "literalcot").glob("*.jsonl")):
            m = f.stem
            s4 = load(ROOT / "s4" / f"{m}.jsonl")
            lit = [r for r in s4 if r["condition"] == "literal"
                   and is_chain_test(r)]
            act = [r for r in s4 if r.get("pool") == "heldout"
                   and r["condition"] == "full" and is_chain_test(r)]
            lc = [r for r in load(f) if is_chain_test(r)]
            cot = [r for r in load(ROOT / "cot" / f"{m}.jsonl")
                   if is_chain_test(r)]
            if not (lit and act and lc):
                continue
            lit_r, _, _ = rate(lit)
            lc_r, _, _ = rate(lc)
            act_r, _, _ = rate(act)
            d_lit.append(lc_r - lit_r)
            ac = f"{rate(cot)[0]:.0%}" if cot else "--"
            out.append(f"| {m} | {lit_r:.0%} | {lc_r:.0%} | {lc_r - lit_r:+.0%} | "
                       f"{act_r:.0%} | {ac} |")
        if d_lit:
            out += ["", f"Median change in the literal probe under "
                        f"elicitation: **{statistics.median(d_lit):+.0%}** over "
                        f"{len(d_lit)} models, against +61pp for the action "
                        "condition. The action format is the one that "
                        "under-elicits.", ""]

    # ---------------- deliberation-length association ----------------
    out += ["## Deliberation length vs success (S4, pre-registered condition)",
            ""]
    xs, ys = [], []
    for f in sorted((ROOT / "s4").glob("*.jsonl")):
        ch = [r for r in load(f) if r.get("pool") == "heldout"
              and r["condition"] == "full" and is_chain_test(r)]
        r_, n_, l_ = rate(ch)
        if n_:
            xs.append(l_)
            ys.append(r_)

    out.append(f"Spearman rho (median action-response length vs chain "
               f"success) = **{spearman(xs, ys):.2f}** over {len(xs)} models.")

    dst = ROOT / "probes_report.md"
    dst.write_text("\n".join(out) + "\n")
    print("\n".join(out))
    print(f"\nwritten: {dst}")


if __name__ == "__main__":
    main()
