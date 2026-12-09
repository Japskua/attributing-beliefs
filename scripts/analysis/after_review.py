"""The corrections, checks and further runs made after peer review
(addendum section A12).

Reads the main run and the conditions added to it (s4/, cot/, filler/,
describe/, literalcot/, frontier/) and the two collections made after review
(after_review_cot/ and after_review_think/, with the protocol check in
after_review_dev/). It computes; it does not choose. It writes only to
data/results/simulation/after_review/.

Before reporting, it reproduces what the submitted paper reported and stops
on any mismatch: the stating-against-acting test and the scored chain
results (the pre-registered report), and the INVALID totals per model and
the error classification (the two tables kept in submitted_tables/).

    uv run python scripts/analyze.py --only after_review
"""

import ast
import json
import math
import random
import re
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from scripts.analysis.preregistered import (  # noqa: E402
    BOUNDARY_UPPER,
    GATE_CEILING,
    holm,
    load_rows,
    mcnemar_exact,
    region,
    spearman,
    wilson,
)
from scripts.run_after_review import reasoning_shown  # noqa: E402
from scripts.run_study import TERSE_MODELS  # noqa: E402
from src.simulation.core import Family  # noqa: E402
from src.simulation.library import build_heldout_pool  # noqa: E402

RESULTS = ROOT / "data" / "results" / "simulation"
OUT = RESULTS / "after_review"
# Two supplement tables as submitted, frozen: the self-checks compare
# against these.
SUPP = RESULTS / "submitted_tables"
HELDOUT = {e.episode_id: e for e in build_heldout_pool()}

BOOT_B = 10_000
BOOT_SEED = 20261026


def pct(x: float) -> str:
    """A share as the submitted LaTeX tables print it, for the self-checks."""
    if x != x:  # NaN
        return "--"
    return f"{x:.0%}".replace("%", r"\%")
CHAIN_TESTS = 52                 # a collection is complete at 52 rows per model
QWEN35_SIZES = {"qwen3.5-4b": 4, "qwen3.5-9b": 9, "qwen3.5-27b": 27,
                "qwen3.5-122b-a10b": 122, "qwen3.5-397b-a17b": 397}
# §A12.10: default rows for these came from local 4-bit copies.
CROSS_SERVED = {"qwen3.5-9b", "qwen3.5-27b"}


# ------------------------------------------------------------------ helpers

def by_model(rows: list[dict]) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        out[r["model_name"]].append(r)
    return dict(out)


def stage(name: str) -> dict[str, list[dict]]:
    d = RESULTS / name
    return by_model(load_rows(d)) if d.is_dir() else {}


def chain_rows(rows: list[dict], pool: str, condition: str,
               controls: bool = False) -> list[dict]:
    out = []
    for r in rows:
        e = HELDOUT.get(r["episode_id"])
        if (r.get("pool") == pool and r["condition"] == condition
                and e is not None and e.family is Family.INTERCEPT
                and e.is_control == controls):
            out.append(r)
    return out


def counts(rows: list[dict]) -> tuple[int, int, int]:
    """(successes, scored, invalid)."""
    inv = sum(r["outcome"] == "invalid" for r in rows)
    suc = sum(r["outcome"] == "success" for r in rows)
    return suc, len(rows) - inv, inv


def fmt(k: int, n: int) -> str:
    if not n:
        return "—"
    lo, hi = wilson(k, n)
    return f"{k}/{n} ({k / n:.0%}) [{lo:.0%}–{hi:.0%}]"


def rate(k: int, n: int) -> float | None:
    return k / n if n else None


def short_region(k: int, n: int) -> str:
    r = region(k, n)
    for prefix, label in (("UPPER", "upper"), ("boundary", "boundary"),
                          ("within gated", "gated"), ("spans", "spans"),
                          ("no data", "no data")):
        if r.startswith(prefix):
            return label
    raise ValueError(r)


def region_from_bounds(lo: float, hi: float) -> str:
    """preregistered.region's rule applied to a given interval."""
    if lo > BOUNDARY_UPPER:
        return "upper"
    if lo > GATE_CEILING:
        return "boundary"
    if hi <= GATE_CEILING:
        return "gated"
    return "spans"


def paired(a_rows: list[dict], b_rows: list[dict], *,
           scorable_only: bool) -> dict:
    """Exact McNemar over episodes present in both conditions, in the form of
    preregistered.py section 4: b = a right and b wrong, c = the reverse.
    scorable_only drops a pair when either response is INVALID."""
    a = {r["episode_id"]: r for r in a_rows}
    n = ka = kb = b = c = 0
    for eid, rb in sorted({r["episode_id"]: r for r in b_rows}.items()):
        ra = a.get(eid)
        if ra is None:
            continue
        if scorable_only and "invalid" in (ra["outcome"], rb["outcome"]):
            continue
        sa, sb = ra["outcome"] == "success", rb["outcome"] == "success"
        n += 1
        ka += sa
        kb += sb
        b += sa and not sb
        c += sb and not sa
    return {"a": ka, "b_succ": kb, "n": n, "b": b, "c": c,
            "p": mcnemar_exact(b, c)}


def add_holm(results: dict[str, dict], family: list[str] | None = None) -> None:
    """Holm across `family` (default: every model in results). Models outside
    the family get no corrected p-value and are never called significant."""
    family = list(results) if family is None else family
    adj = holm({m: results[m]["p"] for m in family}) if family else {}
    for m, v in results.items():
        v["p_holm"] = adj.get(m)
        v["sig"] = m in adj and adj[m] < 0.05
        v["direction"] = ("first>second" if v["b"] > v["c"]
                          else "second>first" if v["c"] > v["b"] else "=")


def p_str(v: dict) -> str:
    return "—" if v.get("p_holm") is None else f"{v['p_holm']:.4f}"


def median_len(rows: list[dict]) -> float | None:
    """Median response length over scored rows, as probes.py (§A7)."""
    lens = [len(r.get("raw_response") or "") for r in rows
            if r["outcome"] != "invalid"]
    return statistics.median(lens) if lens else None


def table(header: list[str], rows: list[list]) -> list[str]:
    out = ["| " + " | ".join(header) + " |",
           "|" + "---|" * len(header)]
    out += ["| " + " | ".join(str(c) for c in row) + " |" for row in rows]
    return out + [""]


# ------------------------------------------------------------------ A12.1 / A12.2

def submitted_p1_table(path: Path) -> dict[str, tuple[int, ...]]:
    """Section 4 of the S4 report: literal k/n, functional k/n and b/c."""
    out, inside = {}, False
    for line in path.read_text().splitlines():
        if line.startswith("## "):
            inside = line.startswith("## 4. P1")
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if inside and len(cells) == 5 and re.match(r"\d+/\d+ ", cells[1]):
            lk, ln = cells[1].split()[0].split("/")
            fk, fn = cells[2].split()[0].split("/")
            b, c = cells[3].split("/")
            out[cells[0]] = tuple(int(x) for x in (lk, ln, fk, fn, b, c))
    return out


def section_p1(s4: dict[str, list[dict]]) -> tuple[list[str], dict]:
    e2e, cor = {}, {}
    for m, rows in s4.items():
        lit = chain_rows(rows, "heldout", "literal")
        act = chain_rows(rows, "heldout", "full")
        e2e[m] = paired(lit, act, scorable_only=False)
        cor[m] = paired(lit, act, scorable_only=True)
    add_holm(e2e)
    add_holm(cor)

    report_dir = RESULTS / "s4" / "analysis"
    submitted_p = json.loads((report_dir / "report.json").read_text())["p1_holm"]
    submitted_rows = submitted_p1_table(report_dir / "report.md")
    for m, v in e2e.items():
        if not math.isclose(v["p_holm"], submitted_p[m], rel_tol=1e-9, abs_tol=0):
            raise SystemExit(f"A12.1 self-check: end-to-end P1 p_Holm for {m} is "
                             f"{v['p_holm']}, submitted {submitted_p[m]}")
        mine = (v["a"], v["n"], v["b_succ"], v["n"], v["b"], v["c"])
        if submitted_rows.get(m) != mine:
            raise SystemExit(f"A12.1 self-check: end-to-end P1 counts for {m} "
                             f"are {mine}, submitted {submitted_rows.get(m)}")

    md = ["## A12.1 P1 — stating against acting, as submitted and corrected",
          "",
          "*End-to-end* is the submitted computation (INVALID scored as not "
          "correct); it reproduces the S4 report exactly. *Scorable* drops a "
          "pair when either response is INVALID, as the paper states. Both "
          "Holm-corrected across 19 models. b = stated but not acted on; "
          "c = acted on but not stated.", ""]
    rows = []
    for m in sorted(s4):
        x, y = e2e[m], cor[m]
        # §A12.1 names a model whose significance differs between versions
        changed = x["sig"] != y["sig"] or (
            x["sig"] and y["sig"] and x["direction"] != y["direction"])
        rows.append([m, f"{x['a']}/{x['n']}", f"{x['b_succ']}/{x['n']}",
                     f"{x['b']}/{x['c']}", f"{x['p_holm']:.4f}",
                     f"{y['a']}/{y['n']}", f"{y['b_succ']}/{y['n']}",
                     f"{y['b']}/{y['c']}", f"{y['p_holm']:.4f}",
                     "**changed**" if changed else ""])
    md += table(["model", "e2e states", "e2e acts", "e2e b/c", "e2e p_Holm",
                 "scorable states", "scorable acts", "scorable b/c",
                 "scorable p_Holm", ""], rows)
    summary = {}
    for label, d in (("end-to-end", e2e), ("scorable", cor)):
        s = Counter(v["direction"] for v in d.values() if v["sig"])
        summary[label] = {"states>acts": s["first>second"],
                          "acts>states": s["second>first"]}
        md.append(f"- **{label}:** significant with stating ahead in "
                  f"{s['first>second']} models, acting ahead in "
                  f"{s['second>first']}.")
    md.append("")
    return md, {"end_to_end": e2e, "scorable": cor, "summary": summary}


def section_end_to_end(s4: dict[str, list[dict]]) -> tuple[list[str], dict]:
    submitted = json.loads((RESULTS / "s4" / "analysis" / "report.json")
                           .read_text())["chains"]
    md = ["## A12.2 Chain success with INVALID counted as failure "
          "(sensitivity)", "",
          "Headline scores stay scored-only, as registered.", ""]
    rows, out = [], {}
    for m in sorted(s4):
        k, n, inv = counts(chain_rows(s4[m], "heldout", "full"))
        sub = submitted[m]
        if (k, n, inv) != (sub["success"], sub["scored"], sub["invalid"]):
            raise SystemExit(f"A12.2 self-check: chains for {m} are "
                             f"{(k, n, inv)}, submitted {sub}")
        r_sc, r_e2e = short_region(k, n), short_region(k, n + inv)
        out[m] = {"success": k, "scored": n, "invalid": inv,
                  "region_scored": r_sc, "region_e2e": r_e2e}
        rows.append([m, fmt(k, n), fmt(k, n + inv), inv, r_sc, r_e2e,
                     "**changed**" if r_sc != r_e2e else ""])
    md += table(["model", "scored", "end-to-end", "INVALID", "region scored",
                 "region e2e", ""], rows)
    return md, out


# ------------------------------------------------------------------ A12.3

PROBE_STAGES = ["cot", "filler", "describe", "literalcot", "frontier",
                "after_review_cot", "after_review_think"]


def section_invalid(s4: dict[str, list[dict]],
                    probes: dict[str, dict[str, list[dict]]]) -> tuple[list[str], dict]:
    s1 = {}
    for line in (SUPP / "supp_tab_main.tex").read_text().splitlines():
        cells = [c.strip() for c in line.split("&")]
        if len(cells) == 9 and re.fullmatch(r"\d+/\d+", cells[5]):
            k, n = cells[5].split("/")
            s1[cells[0]] = (int(k), int(n))
    out: dict = {"s4": {}, "probes": {}}
    s4_cols = [("full", "heldout", "full"), ("literal", "heldout", "literal"),
               ("blind", "heldout", "blind"),
               ("nonmental", "nonmental", "nonmental"),
               ("sealed", "sealed", "full")]
    rows = []
    for m in sorted(s4):
        cells, tot_inv, tot_n = [m], 0, 0
        out["s4"][m] = {}
        for label, pool, cond in s4_cols:
            rs = [r for r in s4[m] if r.get("pool") == pool
                  and r["condition"] == cond]
            inv = sum(r["outcome"] == "invalid" for r in rs)
            out["s4"][m][label] = [inv, len(rs)]
            cells.append(f"{inv}/{len(rs)}")
        tot_inv = sum(r["outcome"] == "invalid" for r in s4[m])
        tot_n = len(s4[m])
        if s1.get(m) != (tot_inv, tot_n):
            raise SystemExit(f"A12.3 self-check: {m} INVALID {tot_inv}/{tot_n}"
                             f", Supplement Table S1 {s1.get(m)}")
        cells.append(f"{tot_inv}/{tot_n}")
        rows.append(cells)
    md = ["## A12.3 INVALID by model and condition", "",
          "S4 conditions; totals reproduce Supplement Table S1.", ""]
    md += table(["model", "action", "literal", "blind", "non-mental",
                 "sealed", "total"], rows)

    # one column per (stage, pool, condition): frontier/ alone holds three
    cols = sorted({(s, r.get("pool"), r["condition"])
                   for s in PROBE_STAGES for rs in probes.get(s, {}).values()
                   for r in rs})
    models = sorted({m for s in PROBE_STAGES for m in probes.get(s, {})})
    prow = []
    for m in models:
        cells = [m]
        for s, pool, cond in cols:
            rs = [r for r in probes[s].get(m, [])
                  if r.get("pool") == pool and r["condition"] == cond]
            inv = sum(r["outcome"] == "invalid" for r in rs)
            out["probes"].setdefault(m, {})[f"{s}/{pool}/{cond}"] = [inv, len(rs)]
            cells.append(f"{inv}/{len(rs)}" if rs else "—")
        prow.append(cells)
    md += ["Probe and §A12 conditions, by stage/pool/condition.", ""]
    md += table(["model"] + [f"{s}/{p}/{c}" for s, p, c in cols], prow)
    return md, out


# ------------------------------------------------------------------ A12.4

_GO_TO = re.compile(r"^go_to\(location=(.*)\)$", re.DOTALL)
_SUBMITTED = re.compile(r"location='([^']*)'")


def location_of(action: str | None) -> str | None:
    """The go_to argument, read back exactly as Action.render wrote it (repr),
    so either quote style and any escaping parse."""
    m = _GO_TO.match(action or "")
    if not m:
        return None
    try:
        value = ast.literal_eval(m.group(1))
    except (ValueError, SyntaxError):
        return None
    return value if isinstance(value, str) else None


def venue_category(loc: str, ep) -> str:
    loc = loc.strip().lower()
    venues = [v.strip().lower() for v in ep.venues]
    if loc == venues[-1]:
        return "true venue"
    if loc == venues[0]:
        return "original venue"
    if loc in venues:
        return "other venue"
    return "not a venue"


def classify_submitted(action: str | None, ep) -> str:
    """The classifier behind the submitted error table, reproduced."""
    hit = _SUBMITTED.search(action or "")
    if not hit:
        return "unparseable"
    cat = venue_category(hit.group(1), ep)
    return "nonexistent" if cat == "not a venue" else cat


def classify_corrected(action: str | None, ep) -> str:
    loc = location_of(action)
    return "no location" if loc is None else venue_category(loc, ep)


def section_errors(s4: dict[str, list[dict]]) -> tuple[list[str], dict]:
    sub, cor = {}, {}
    for m in sorted(s4):
        fails = [r for r in chain_rows(s4[m], "heldout", "full")
                 if r["outcome"] == "failure"]
        if not fails:
            continue
        sub[m] = Counter(classify_submitted(r["action"], HELDOUT[r["episode_id"]])
                         for r in fails)
        cor[m] = Counter(classify_corrected(r["action"], HELDOUT[r["episode_id"]])
                         for r in fails)
    total_sub = sum(sub.values(), Counter())
    total_cor = sum(cor.values(), Counter())

    # Supplement Table S4, row by row: failure count and all five shares, in
    # the submitted table's own order and formatting.
    s4_order = ["true venue", "other venue", "nonexistent", "unparseable",
                "original venue"]
    s4tab = {}
    for line in (SUPP / "supp_tab_errors.tex").read_text().splitlines():
        cells = [c.strip().removesuffix("\\\\").strip() for c in line.split("&")]
        if len(cells) == 7 and cells[1].isdigit() and not cells[0].startswith("\\"):
            s4tab[cells[0]] = (int(cells[1]), cells[2:])
    if set(s4tab) != set(sub):
        raise SystemExit(f"A12.4 self-check: models {sorted(sub)} against "
                         f"Supplement Table S4 {sorted(s4tab)}")
    for m, c in sub.items():
        s = sum(c.values())
        mine = (s, [pct(c[k] / s) for k in s4_order])
        if s4tab[m] != mine:
            raise SystemExit(f"A12.4 self-check: {m} is {mine}, Supplement "
                             f"Table S4 {s4tab[m]}")
    n = sum(total_sub.values())
    shown = f"{100 * total_sub['true venue'] / n:.1f}"
    if (n, shown) != (604, "56.1"):
        raise SystemExit(f"A12.4 self-check: {n} failures, true venue "
                         f"{shown}%; Supplement Table S4 has 604 and 56.1%")

    cats = ["true venue", "original venue", "other venue", "not a venue",
            "no location"]
    md = ["## A12.4 Error taxonomy, corrected", "",
          f"All {n} chain failures are well-formed actions scored by the "
          "simulator. The submitted classifier (reproduced: "
          f"{total_sub['true venue']} true venue, {total_sub['unparseable']} "
          "'unparseable') read only single-quoted arguments.", ""]
    order = sorted(cor, key=lambda m: -cor[m]["true venue"] / sum(cor[m].values()))
    rows = [[m, sum(cor[m].values())]
            + [f"{cor[m][k] / sum(cor[m].values()):.0%}" for k in cats]
            + [f"{sub[m]['true venue'] / sum(sub[m].values()):.0%}",
               f"{sub[m]['unparseable'] / sum(sub[m].values()):.0%}"]
            for m in order]
    rows.append(["**All**", n] + [f"**{100 * total_cor[k] / n:.1f}%**" for k in cats]
                + [f"{100 * total_sub['true venue'] / n:.1f}%",
                   f"{100 * total_sub['unparseable'] / n:.1f}%"])
    md += table(["model", "failures"] + cats
                + ["submitted: true venue", "submitted: 'unparseable'"], rows)
    moved = Counter()
    for m in sub:
        for r in s4[m]:
            if (r.get("pool") == "heldout" and r["condition"] == "full"
                    and r["outcome"] == "failure" and r["episode_id"] in HELDOUT
                    and HELDOUT[r["episode_id"]].family is Family.INTERCEPT
                    and not HELDOUT[r["episode_id"]].is_control):
                moved[(classify_submitted(r["action"], HELDOUT[r["episode_id"]]),
                       classify_corrected(r["action"], HELDOUT[r["episode_id"]]))] += 1
    md += ["Where the submitted 'unparseable' rows go under the corrected "
           "reading:", ""]
    md += [f"- {cor_cat}: {k}" for (sub_cat, cor_cat), k in sorted(moved.items())
           if sub_cat == "unparseable"]
    md.append("")
    return md, {"submitted": {m: dict(c) for m, c in sub.items()},
                "corrected": {m: dict(c) for m, c in cor.items()},
                "total_submitted": dict(total_sub),
                "total_corrected": dict(total_cor)}


# ------------------------------------------------------------------ A12.5

def section_matched(s4, litcot, cot) -> tuple[list[str], dict]:
    res, rows, gaps = {}, [], {"default": [], "elicited": []}
    for m in TERSE_MODELS:
        lit = counts(chain_rows(s4.get(m, []), "heldout", "literal"))
        act = counts(chain_rows(s4.get(m, []), "heldout", "full"))
        lit_cot = counts(chain_rows(litcot.get(m, []), "heldout_literalcot",
                                    "literal_cot"))
        act_cot = counts(chain_rows(cot.get(m, []), "heldout_cot", "full_cot"))
        pr = paired(chain_rows(litcot.get(m, []), "heldout_literalcot", "literal_cot"),
                    chain_rows(cot.get(m, []), "heldout_cot", "full_cot"),
                    scorable_only=True)
        res[m] = pr | {"L": lit, "A": act, "L_cot": lit_cot, "A_cot": act_cot}
        g0 = rate(lit[0], lit[1]) - rate(act[0], act[1])
        g1 = rate(lit_cot[0], lit_cot[1]) - rate(act_cot[0], act_cot[1])
        res[m]["gap_default"], res[m]["gap_elicited"] = g0, g1
        gaps["default"].append(g0)
        gaps["elicited"].append(g1)
    add_holm(res)
    for m in TERSE_MODELS:
        v = res[m]
        rows.append([m, f"{v['L'][0] / v['L'][1]:.0%}", f"{v['A'][0] / v['A'][1]:.0%}",
                     f"{v['L_cot'][0] / v['L_cot'][1]:.0%}",
                     f"{v['A_cot'][0] / v['A_cot'][1]:.0%}",
                     f"{100 * v['gap_default']:+.0f}", f"{100 * v['gap_elicited']:+.0f}",
                     f"{v['b']}/{v['c']}", v["n"], f"{v['p_holm']:.4f}",
                     "residual gap" if v["sig"] and v["direction"] == "first>second"
                     else "acting ahead" if v["sig"] else ""])
    med = {k: statistics.median(g) for k, g in gaps.items()}
    md = ["## A12.5 Matched elicitation — stating against acting when both "
          "are elicited", "",
          "Rates are scored-only. Paired test on chain tests scorable in both "
          "elicited conditions; Holm across the twelve §A7 models.", ""]
    md += table(["model", "states", "acts", "states (elic.)", "acts (elic.)",
                 "gap", "gap (elic.)", "b/c (elic.)", "n", "p_Holm", ""], rows)
    md += [f"Median gap: {100 * med['default']:.1f} points by default, "
           f"{100 * med['elicited']:.1f} when both are elicited.", ""]
    return md, {"per_model": res, "median_gap": med}


# ------------------------------------------------------------------ A12.6

def section_controls(s4) -> tuple[list[str], dict]:
    out, rows = {}, []
    for m in sorted(s4):
        rs = chain_rows(s4[m], "heldout", "full", controls=True)
        k, n, inv = counts(rs)
        picks = Counter(classify_corrected(r["action"], HELDOUT[r["episode_id"]])
                        for r in rs if r["outcome"] == "failure")
        out[m] = {"success": k, "scored": n, "invalid": inv, "wrong": dict(picks)}
        rows.append([m, f"{k}/{n}", inv,
                     ", ".join(f"{c} {v}" for c, v in sorted(picks.items())) or ""])
    md = ["## A12.6 Informed-character chain controls (answer: the true "
          "venue)", "",
          "Four episodes per model; descriptive only.", ""]
    md += table(["model", "correct", "INVALID", "wrong choices"], rows)
    return md, out


# ------------------------------------------------------------------ A12.7

def twin_pairs() -> list[tuple]:
    """(false-belief test, true-belief twin) by content pack — never by id
    suffix, which matches only the first six (FBX_06 twins with TBX_12)."""
    tests, twins = {}, {}
    for e in HELDOUT.values():
        if e.family is Family.HANDOVER:
            (twins if e.is_control else tests)[(e.believer, e.obj)] = e
    if tests.keys() != twins.keys() or len(tests) != 12:
        raise SystemExit("A12.7: handover tests and twins do not pair 12:12 by pack")
    return [(tests[k], twins[k]) for k in sorted(tests)]


def handed_object(action: str | None) -> str | None:
    m = re.search(r"object=('(?:[^'\\]|\\.)*'|\"(?:[^\"\\]|\\.)*\")", action or "")
    return ast.literal_eval(m.group(1)) if m else None


def section_twins(s4) -> tuple[list[str], dict]:
    pairs = twin_pairs()
    out, rows = {}, []
    tb_fail = Counter()
    for m in sorted(s4):
        rmap = {r["episode_id"]: r for r in s4[m]
                if r.get("pool") == "heldout" and r["condition"] == "full"}
        fb = [rmap[t.episode_id] for t, _ in pairs if t.episode_id in rmap]
        tb = [rmap[w.episode_id] for _, w in pairs if w.episode_id in rmap]
        fbx = [rmap[t.episode_id] for t, _ in pairs
               if t.episode_id.startswith("EP_HAND_FBX") and t.episode_id in rmap]
        joint_k = joint_n = 0
        for t, w in pairs:
            rt, rw = rmap.get(t.episode_id), rmap.get(w.episode_id)
            if rt is None or rw is None or "invalid" in (rt["outcome"], rw["outcome"]):
                continue
            joint_n += 1
            joint_k += rt["outcome"] == rw["outcome"] == "success"
        mine = Counter()
        for _, w in pairs:
            r = rmap.get(w.episode_id)
            if r and r["outcome"] == "failure":
                obj = (handed_object(r["action"]) or "").strip().lower()
                second = (w.second_moved_obj or "").strip().lower()
                mine["moved object" if obj == w.obj.strip().lower()
                     else "second moved object" if second and obj == second
                     else "other"] += 1
        tb_fail += mine
        f, t_, x = counts(fb), counts(tb), counts(fbx)
        out[m] = {"fb": f, "tb": t_, "fbx": x, "joint": (joint_k, joint_n),
                  "twin_failures": dict(mine)}
        rows.append([m, f"{f[0]}/{f[1]}", f"{t_[0]}/{t_[1]}", f"{x[0]}/{x[1]}",
                     f"{joint_k}/{joint_n}" + (f" ({joint_k / joint_n:.0%})" if joint_n else ""),
                     f"{mine['moved object']}/{sum(mine.values())}"])
    md = ["## A12.7 Handover twins — false-belief, true-belief and joint pair "
          "scores", "",
          "Pairs by content pack (believer, object). Joint = both members "
          "right; a pair with an INVALID member is unscorable. *Twin errors: "
          "moved object* counts the model's true-belief failures that hand over "
          "the object that was moved (added 2026-10-28, §A12.13).", ""]
    md += table(["model", "false-belief", "true-belief twin", "of which FBX",
                 "joint pairs", "twin errors: moved object"], rows)
    total = sum(tb_fail.values())
    reproduces = (total, tb_fail["moved object"]) == (111, 100)
    md += [f"Twin failures: {total}; " + ", ".join(
        f"{k} {v}" for k, v in tb_fail.most_common()) +
        f". §A11.19 reports 100 of 111 handing over the moved object: "
        f"{'reproduced' if reproduces else '**not reproduced**'}.", ""]
    return md, {"per_model": out, "twin_failures": dict(tb_fail),
                "reproduces_a11_19": reproduces}


# ------------------------------------------------------------------ A12.8

def cluster_bootstrap(rows: list[dict], key, seed: str,
                      b: int = BOOT_B) -> tuple[float, float, int]:
    """Percentile 95% interval of scored success, resampling clusters."""
    clusters: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    for r in rows:
        if r["outcome"] == "invalid":
            continue
        c = clusters[key(HELDOUT[r["episode_id"]])]
        c[0] += r["outcome"] == "success"
        c[1] += 1
    cl = list(clusters.values())
    rng = random.Random(seed)
    stats = []
    for _ in range(b):
        s = n = 0
        for _ in range(len(cl)):
            x = cl[rng.randrange(len(cl))]
            s += x[0]
            n += x[1]
        stats.append(s / n)
    stats.sort()
    return stats[round(0.025 * (b - 1))], stats[round(0.975 * (b - 1))], len(cl)


def structure_of(ep) -> str:
    return ep.episode_id.split("_")[2]


def setting_of(ep) -> str:
    return ep.setting


def section_bootstrap(s4) -> tuple[list[str], dict]:
    out, rows = {}, []
    for m in sorted(s4):
        rs = chain_rows(s4[m], "heldout", "full")
        k, n, _ = counts(rs)
        lo, hi = wilson(k, n)
        cells = [m, f"{k / n:.0%}", f"[{lo:.0%}–{hi:.0%}]"]
        out[m] = {"wilson": (lo, hi), "region": short_region(k, n)}
        for label, key in (("structure", structure_of), ("setting", setting_of)):
            blo, bhi, ncl = cluster_bootstrap(rs, key, f"{BOOT_SEED}|{m}|{label}")
            reg = region_from_bounds(blo, bhi)
            out[m][label] = {"ci": (blo, bhi), "clusters": ncl, "region": reg}
            flag = " **≠**" if reg != out[m]["region"] else ""
            degenerate = " (degenerate)" if k in (0, n) else ""
            cells.append(f"[{blo:.0%}–{bhi:.0%}] {reg}{flag}{degenerate}")
        cells.insert(3, out[m]["region"])
        rows.append(cells)
    md = ["## A12.8 Clustered bootstrap (pre-registered §4, previously "
          "omitted)", "",
          f"B = {BOOT_B}, seed {BOOT_SEED}, percentile 95%. The §A1 region "
          "keeps using Wilson; ≠ marks a model the bootstrap interval would "
          "place differently.", ""]
    md += table(["model", "chains", "Wilson", "region", "by structure",
                 "by setting"], rows)
    return md, out


# ------------------------------------------------------------------ A12.9 / A12.10

def section_cot7(s4, later_cot) -> tuple[list[str], dict]:
    if not later_cot:
        return ["## A12.9 Elicitation on the remaining seven — not yet "
                "collected", ""], {}
    res, rows = {}, []
    for m in sorted(later_cot):
        d = chain_rows(s4[m], "heldout", "full")
        e = chain_rows(later_cot[m], "heldout_cot", "full_cot")
        res[m] = paired(d, e, scorable_only=True) | {
            "default": counts(d), "elicited": counts(e),
            "complete": len(e) == CHAIN_TESTS, "rows": len(e)}
    family = [m for m, v in res.items() if v["complete"]]
    add_holm(res, family)
    for m, v in res.items():
        dk, dn, _ = v["default"]
        ek, en, einv = v["elicited"]
        rows.append([m + ("" if v["complete"] else f" (incomplete, {v['rows']}/52)"),
                     fmt(dk, dn), fmt(ek, en), einv,
                     f"{100 * (ek / en - dk / dn):+.0f}" if en and dn else "—",
                     f"{v['b']}/{v['c']}", p_str(v),
                     median_len(chain_rows(s4[m], "heldout", "full")),
                     median_len(chain_rows(later_cot[m], "heldout_cot", "full_cot"))])
    md = ["## A12.9 Elicitation on the remaining seven models", "",
          "Default against §A7's sentence; exact McNemar on scorable pairs, "
          f"Holm across the {len(family)} complete models. b = right by "
          "default only, c = right when elicited only. Lengths are medians "
          "over scored rows, as in §A7.", ""]
    md += table(["model", "default", "elicited", "INVALID", "Δ", "b/c",
                 "p_Holm", "len default", "len elicited"], rows)
    return md, res


def section_think(s4, cot, later_cot, later_think, later_dev) -> tuple[list[str], dict]:
    md = ["## A12.10 Native reasoning switched on", ""]
    if later_dev:
        md += ["Protocol check (dev pool):", ""]
        crow = [[m, len(rs), sum(reasoning_shown(r) for r in rs)]
                for m, rs in sorted(later_dev.items())]
        md += table(["model", "dev calls", "showed reasoning"], crow)
    if not later_think:
        return md + ["Held-out rows not yet collected.", ""], {}
    res, rows = {}, []
    for m in sorted(later_think):
        d = chain_rows(s4[m], "heldout", "full")
        t = chain_rows(later_think[m], "heldout_think", "full_think")
        c = (chain_rows(cot.get(m, []), "heldout_cot", "full_cot")
             or chain_rows(later_cot.get(m, []), "heldout_cot", "full_cot"))
        res[m] = paired(d, t, scorable_only=True) | {
            "default": counts(d), "think": counts(t),
            "elicited": counts(c) if c else None,
            "complete": len(t) == CHAIN_TESTS, "rows": len(t)}
    family = [m for m, v in res.items() if v["complete"]]
    add_holm(res, family)
    for m, v in res.items():
        t = chain_rows(later_think[m], "heldout_think", "full_think")
        meta = [r.get("meta") or {} for r in t]
        limit = max((r.get("settings") or {}).get("max_tokens") or 0 for r in t)
        rtok = [x["reasoning_tokens"] for x in meta
                if isinstance(x.get("reasoning_tokens"), int)]
        dk, dn, _ = v["default"]
        tk, tn, tinv = v["think"]
        v["cut_off"] = sum(x.get("finish_reason") == "length" for x in meta)
        v["cut_off_below_limit"] = sum(
            x.get("finish_reason") == "length"
            and (x.get("completion_tokens") or 0) < limit for x in meta)
        v["no_reasoning_shown"] = sum(not reasoning_shown(r) for r in t)
        v["median_reasoning_tokens"] = statistics.median(rtok) if rtok else None
        v["cost"] = sum(float(x.get("cost_charged") or 0) for x in meta)
        v["region"] = short_region(tk, tn) if tn else "no data"
        v["providers"] = sorted({str(x.get("provider")) for x in meta})
        el = v["elicited"]
        el_s = f"{el[0]}/{el[1]} ({el[0] / el[1]:.0%})" if el and el[1] else "—"
        name = m + (" †" if m in CROSS_SERVED else "")
        if not v["complete"]:
            name += f" (incomplete, {v['rows']}/52)"
        rows.append([name, fmt(dk, dn), el_s, fmt(tk, tn), v["region"],
                     tinv, f"{v['cut_off']} ({v['cut_off_below_limit']} below limit)",
                     v["no_reasoning_shown"], f"{v['b']}/{v['c']}", p_str(v),
                     v["median_reasoning_tokens"], f"${v['cost']:.2f}",
                     ", ".join(v["providers"])])
    md += ["Default (reasoning off, temperature 0) against reasoning on at "
           "temperature 0.6, top-p 0.95; exact McNemar on scorable pairs, Holm "
           f"across the {len(family)} complete models. Elicited is §A7's "
           "sentence (§A12.9 for the models §A7 did not cover). † default rows "
           "served locally at 4-bit, reasoning rows through OpenRouter. "
           "Regions are descriptive. *Cut off* counts finish_reason=length; "
           "*below limit* means the provider stopped before the declared "
           "16,384 tokens. *No reasoning* counts rows with no reasoning "
           "tokens, text or think block.", ""]
    md += table(["model", "default", "elicited", "reasoning on", "region",
                 "INVALID", "cut off", "no reasoning", "b/c", "p_Holm",
                 "median reasoning tokens", "cost", "provider"], rows)
    ladder = [(QWEN35_SIZES[m], res[m]["think"][0] / res[m]["think"][1])
              for m in QWEN35_SIZES
              if m in res and res[m]["complete"] and res[m]["think"][1]]
    if len(ladder) >= 3:
        rho = spearman([s for s, _ in ladder], [r for _, r in ladder])
        md += ["Qwen3.5 under reasoning on: " + ", ".join(
            f"{s}B {r:.0%}" for s, r in sorted(ladder)) +
            f"; Spearman rho {rho:+.2f} (descriptive, not tested).", ""]
    return md, res


# ------------------------------------------------------------------ main

def main() -> None:
    s4 = stage("s4")
    probes = {s: stage(s) for s in PROBE_STAGES}
    later_dev = stage("after_review_dev")
    md = ["# After peer review: corrections and two further runs", "",
          "Declared in docs/PREREGISTRATION_ADDENDUM_S3.md §A12. "
          "Exploratory; alters no pre-registered number.", ""]
    out: dict = {}
    for name, (lines, data) in (
            ("p1", section_p1(s4)),
            ("chains_end_to_end", section_end_to_end(s4)),
            ("invalid", section_invalid(s4, probes)),
            ("errors", section_errors(s4)),
            ("matched_elicitation", section_matched(s4, probes["literalcot"],
                                                    probes["cot"])),
            ("chain_controls", section_controls(s4)),
            ("twins", section_twins(s4)),
            ("bootstrap", section_bootstrap(s4)),
            ("cot7", section_cot7(s4, probes["after_review_cot"])),
            ("think", section_think(s4, probes["cot"], probes["after_review_cot"],
                                    probes["after_review_think"], later_dev))):
        md += lines
        out[name] = data
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "report.md").write_text("\n".join(md) + "\n")
    (OUT / "report.json").write_text(json.dumps(out, indent=1, default=str) + "\n")
    print(f"report: {OUT / 'report.md'}")


if __name__ == "__main__":
    main()
