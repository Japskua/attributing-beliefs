"""Generate the paper figures from the frozen result files.

Reproducible: reads only data/results/simulation/**, writes PDF (for LaTeX)
and PNG (for previews) into figures/. No API calls, no randomness.

Usage:
    uv run python scripts/make_figures.py
"""

import json
import math
import statistics
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.simulation.core import Family  # noqa: E402
from src.simulation.library import build_heldout_pool  # noqa: E402

ROOT = Path("data/results/simulation")
OUT = Path("figures")
EPS = {e.episode_id: e for e in build_heldout_pool()}

# Decision constants (ADDENDUM §A1) — must match analysis/preregistered.py
GATE = 0.60
BOUNDARY_UPPER = 0.768

plt.rcParams.update({
    "font.size": 9, "axes.spines.top": False, "axes.spines.right": False,
    "figure.dpi": 200, "savefig.bbox": "tight", "axes.axisbelow": True,
})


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


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if not n:
        return (0.0, 0.0)
    ph = k / n
    d = 1 + z * z / n
    c = (ph + z * z / (2 * n)) / d
    hw = z * math.sqrt(ph * (1 - ph) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - hw), min(1.0, c + hw))


def chain_rate(rows: list[dict]) -> tuple[float, int, int, float]:
    """(rate, successes, n scored, median response length)."""
    sc = [r for r in rows if r["outcome"] != "invalid"]
    if not sc:
        return (float("nan"), 0, 0, 0.0)
    k = sum(r["outcome"] == "success" for r in sc)
    return (k / len(sc), k, len(sc),
            statistics.median(len(r["raw_response"] or "") for r in sc))


def spontaneous(model: str):
    return chain_rate([r for r in load(ROOT / "s4" / f"{model}.jsonl")
                       if r.get("pool") == "heldout"
                       and r["condition"] == "full" and is_chain_test(r)])


def elicited(model: str):
    return chain_rate([r for r in load(ROOT / "cot" / f"{model}.jsonl")
                       if is_chain_test(r)])


def reasoning_on(model: str):
    """§A12.10: the frozen action prompt with built-in reasoning switched on."""
    return chain_rate([r for r in load(ROOT / "after_review_think" / f"{model}.jsonl")
                       if is_chain_test(r)])


def save(fig, name: str) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for ext in ("pdf", "png"):
        fig.savefig(OUT / f"{name}.{ext}")
    plt.close(fig)
    print(f"  wrote {OUT}/{name}.pdf/.png")


# ---------------------------------------------------------------- figure 1
def fig_scale_ladder() -> None:
    """Qwen3.5 ladder: by default, asked to reason, and (§A12.10, four
    models) with built-in reasoning on. Described in the paper, not tested."""
    ladder = [("qwen3.5-4b", "4B"), ("qwen3.5-9b", "9B"),
              ("qwen3.5-27b", "27B"), ("qwen3.5-122b-a10b", "122B"),
              ("qwen3.5-397b-a17b", "397B")]
    xs = list(range(len(ladder)))
    sp = [spontaneous(m)[0] for m, _ in ladder]
    el = [elicited(m)[0] for m, _ in ladder]
    think = [(x, reasoning_on(m)[0]) for x, (m, _) in enumerate(ladder)
             if reasoning_on(m)[2]]

    fig, ax = plt.subplots(figsize=(4.6, 3.1))
    ax.axhspan(0, GATE, color="#d9534f", alpha=0.07)
    ax.axhspan(GATE, BOUNDARY_UPPER, color="#f0ad4e", alpha=0.09)
    ax.axhline(GATE, color="#d9534f", lw=0.9, ls="--")
    ax.axhline(BOUNDARY_UPPER, color="#f0ad4e", lw=0.9, ls="--")
    ax.text(0.02, GATE - 0.055, "shortcut ceiling (60%)", fontsize=6.6,
            color="#a33", transform=ax.get_yaxis_transform())
    ax.text(0.02, BOUNDARY_UPPER + 0.02, "boundary reader upper bound (76.8%)",
            fontsize=6.6, color="#a1750f",
            transform=ax.get_yaxis_transform())

    ax.plot(xs, el, "-o", color="#2c7fb8", lw=1.9, ms=5,
            label="asked to reason")
    if think:
        ax.plot([x for x, _ in think], [y for _, y in think], marker="^",
                color="#1b7837", lw=1.4, ms=5, ls=":",
                label="built-in reasoning on")
    ax.plot(xs, sp, marker="s", color="#666666", lw=1.6, ms=4.5, ls="--",
            label="by default")
    for x, (a, b) in enumerate(zip(sp, el)):
        ax.annotate("", xy=(x, b - 0.03), xytext=(x, a + 0.03),
                    arrowprops=dict(arrowstyle="->", color="#2c7fb8",
                                    lw=0.8, alpha=0.55))

    ax.set_xticks(xs)
    ax.set_xticklabels([lab for _, lab in ladder])
    ax.set_ylim(0, 1.04)
    ax.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
    ax.set_yticklabels(["0%", "25%", "50%", "75%", "100%"])
    ax.set_xlabel("Qwen3.5 model size")
    ax.set_ylabel("nested-belief chain success")
    ax.legend(frameon=False, fontsize=7, loc="lower center",
              bbox_to_anchor=(0.5, 1.0), ncol=3, columnspacing=1.2,
              handlelength=2.2)
    ax.grid(axis="y", color="#eeeeee", lw=0.7)
    save(fig, "fig1_scale_ladder")


# ---------------------------------------------------------------- figure 2
def fig_model_regions() -> None:
    """All scored models: spontaneous chain success with Wilson CIs against
    the pre-registered reference ladder."""
    rows = []
    for f in sorted((ROOT / "s4").glob("*.jsonl")):
        r, k, n, _ = spontaneous(f.stem)
        if n:
            rows.append((r, k, n, f.stem))
    rows.sort()
    ys = list(range(len(rows)))

    fig, ax = plt.subplots(figsize=(5.0, 5.2))
    ax.axvspan(0, GATE, color="#d9534f", alpha=0.07)
    ax.axvspan(GATE, BOUNDARY_UPPER, color="#f0ad4e", alpha=0.09)
    ax.axvspan(BOUNDARY_UPPER, 1.0, color="#5cb85c", alpha=0.07)
    ax.axvline(GATE, color="#d9534f", lw=0.9, ls="--")
    ax.axvline(BOUNDARY_UPPER, color="#f0ad4e", lw=0.9, ls="--")

    for y, (r, k, n, name) in zip(ys, rows):
        lo, hi = wilson(k, n)
        colour = ("#2b8a3e" if lo > BOUNDARY_UPPER
                  else "#b8860b" if lo > GATE else "#555555")
        ax.plot([lo, hi], [y, y], color=colour, lw=1.5, alpha=0.75)
        ax.plot([r], [y], "o", color=colour, ms=4.5)

    ax.set_yticks(ys)
    ax.set_yticklabels([n for _, _, _, n in rows], fontsize=7.4)
    ax.set_xlim(0, 1.02)
    ax.set_xticks([0, 0.25, 0.5, 0.75, 1.0])
    ax.set_xticklabels(["0%", "25%", "50%", "75%", "100%"])
    ax.set_xlabel("spontaneous nested-belief chain success (Wilson 95% CI)")
    ax.grid(axis="x", color="#eeeeee", lw=0.7)
    ax.legend(handles=[
        Line2D([], [], color="#2b8a3e", marker="o", ls="", label="upper region"),
        Line2D([], [], color="#b8860b", marker="o", ls="", label="boundary band"),
        Line2D([], [], color="#555555", marker="o", ls="", label="gated class"),
    ], frameon=False, fontsize=7, loc="lower right")
    save(fig, "fig2_model_regions")


# ---------------------------------------------------------------- figure 3
def fig_deliberation() -> None:
    """Left: response length vs success across models. Right: per-model
    spontaneous -> elicited recovery."""
    fig, (axl, axr) = plt.subplots(1, 2, figsize=(7.4, 3.2))

    lens, rates = [], []
    for f in sorted((ROOT / "s4").glob("*.jsonl")):
        r, _, n, ln = spontaneous(f.stem)
        if n:
            lens.append(ln)
            rates.append(r)
    axl.scatter(lens, rates, s=26, color="#2c7fb8", alpha=0.8, zorder=3)
    axl.axhline(GATE, color="#d9534f", lw=0.9, ls="--")
    axl.set_xscale("log")
    axl.set_xlabel("median action-response length (chars, log)")
    axl.set_ylabel("chain success")
    axl.set_ylim(0, 1.04)
    axl.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
    axl.set_yticklabels(["0%", "25%", "50%", "75%", "100%"])
    axl.set_title("(a) deliberation tracks success", fontsize=8.5)
    axl.grid(color="#eeeeee", lw=0.7)

    pairs = []
    for f in sorted((ROOT / "cot").glob("*.jsonl")):
        m = f.stem
        s_, _, sn, _ = spontaneous(m)
        e_, _, en, _ = elicited(m)
        if sn and en:
            pairs.append((e_ - s_, s_, e_, m))
    pairs.sort()
    ys = list(range(len(pairs)))
    for y, (_, s_, e_, _) in zip(ys, pairs):
        axr.annotate("", xy=(e_, y), xytext=(s_, y),
                     arrowprops=dict(arrowstyle="->", color="#2c7fb8", lw=1.4))
        axr.plot([s_], [y], "s", color="#888888", ms=3.8)
        axr.plot([e_], [y], "o", color="#2c7fb8", ms=4.4)
    axr.axvline(GATE, color="#d9534f", lw=0.9, ls="--")
    axr.set_yticks(ys)
    axr.set_yticklabels([m for _, _, _, m in pairs], fontsize=7)
    axr.set_xlim(0, 1.04)
    axr.set_xticks([0, 0.25, 0.5, 0.75, 1.0])
    axr.set_xticklabels(["0%", "25%", "50%", "75%", "100%"])
    axr.set_xlabel("chain success")
    axr.set_title("(b) spontaneous → elicited", fontsize=8.5)
    axr.grid(axis="x", color="#eeeeee", lw=0.7)
    fig.tight_layout()
    save(fig, "fig3_deliberation")


# ------------------------------------------------- figure 3 (single panel)
def fig_length_only() -> None:
    """Response length vs success, single column. Panel (b) of the two-panel
    version duplicated the elicitation table and was dropped for space."""
    fig, ax = plt.subplots(figsize=(3.4, 2.7))
    lens, rates = [], []
    for f in sorted((ROOT / "s4").glob("*.jsonl")):
        r, _, n, ln = spontaneous(f.stem)
        if n:
            lens.append(ln)
            rates.append(r)
    ax.scatter(lens, rates, s=26, color="#2c7fb8", alpha=0.85, zorder=3)
    ax.axhline(GATE, color="#d9534f", lw=0.9, ls="--")
    ax.text(0.98, GATE + 0.02, "shortcut ceiling", fontsize=6.4, color="#a33",
            ha="right", transform=ax.get_yaxis_transform())
    ax.set_xscale("log")
    ax.set_xlabel("median action-response length (chars, log)")
    ax.set_ylabel("chain success")
    ax.set_ylim(0, 1.04)
    ax.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
    ax.set_yticklabels(["0%", "25%", "50%", "75%", "100%"])
    ax.grid(color="#eeeeee", lw=0.7)
    save(fig, "fig3_length")


if __name__ == "__main__":
    print("generating figures from frozen results...")
    fig_scale_ladder()
    fig_model_regions()
    fig_deliberation()
    fig_length_only()
