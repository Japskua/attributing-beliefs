"""S3/S4 driver for the outcome-scored study — the pre-registered runs.

Stages
  s3   protocol check: every study model x a 6-episode dev slice (2 per
       family) x {full, literal} (+ blind where defined). Gate: INVALID
       < 10% per model. Dev episodes only — held-out stays untouched, so
       S3 findings can still be repaired with zero discard.
  s4   the run (docs/PREREGISTRATION.md §4 + ADDENDUM_S3):
         held-out 104 x {full, literal}          all models
         blind    36 non-control note/handover   all models
         nonmental 56 chain mirrors              all models
         sealed   12 (ADDENDUM §A3)              only AFTER a model's
                                                 primary held-out rows are
                                                 complete; spent once
       Resume-safe: JSONL checkpoints keyed by model|pool|condition|episode.

Costs nothing locally (oMLX); cloud models run through OpenRouter at
temperature 0. --dry-run prints the exact call plan and exits.

Usage:
    uv run python scripts/run_study.py --stage s3 --dry-run
    uv run python scripts/run_study.py --stage s3
    uv run python scripts/run_study.py --stage s4 --models qwen3.5-4b glm-5.2
"""

import argparse
import asyncio
import json
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.clients.base import ModelConfig  # noqa: E402
from src.clients.ollama import create_local_client  # noqa: E402
from src.clients.openrouter import OPENROUTER_MODEL_CONFIGS, OpenRouterClient  # noqa: E402
from src.simulation.core import Family  # noqa: E402
from src.simulation.library import (  # noqa: E402
    build_dev_pool,
    build_heldout_pool,
    build_nonmental_pool,
    build_sealed_pool,
    narrative,
)
from src.simulation.runner import (  # noqa: E402
    episode_prompt,
    run_episode,
    score_literal,
)
from src.utils.checkpoint import JsonlCheckpoint  # noqa: E402

# The fixed study roster: 5 local (oMLX) + 5 cloud (OpenRouter).
# oMLX values: (model directory, enable_thinking flag). Thinking stays OFF
# everywhere per the pre-registration.
LOCAL_MODELS = {
    "qwen3.5-4b": ("Qwen3.5-4B-4bit", False),
    "qwen3.5-9b": ("Qwen3.5-9B-4bit", False),
    "qwen3.5-27b": ("Qwen3.5-27B-4bit", False),
    "gemma-4-e4b": ("gemma-4-e4b-it-4bit", None),
    "granite-4.1-8b": ("granite-4.1-8b-4bit", None),
}
# Pre-registered PRIMARY cloud roster (S4, run 2026-07-24, results locked).
CLOUD_PRIMARY = ["qwen3.5-122b-a10b", "qwen3.5-397b-a17b", "gemma-4-31b",
                 "glm-5.2", "deepseek-v4-pro"]
# Pre-registered OPEN-MODELS EXPANSION (ADDENDUM §A6, committed before its run,
# blind to per-model outcomes). Reasoning: strengthen the two thin claims --
#   * "not scale": a second clean dense ladder (Llama 1b->3b->8b->70b) plus the
#     extreme-scale open endpoint (Nemotron 550B);
#   * bimodal split: frontier-open reps from untested families.
# Every model here is reported; any that FAILS the protocol gate (INVALID
# >=10%, or a dead/uncallable id) is dropped and DISCLOSED -- never dropped
# for a low score.
CLOUD_EXPANSION = [
    "llama-3.2-1b", "llama-3.2-3b", "llama-3.1-8b", "llama-3.3-70b",  # dense ladder
    "llama-4-scout", "llama-4-maverick",                              # Llama-4 MoE
    "nemotron-3-ultra",                                               # 550B extreme point
    "deepseek-v3.2", "kimi-k3", "mixtral-8x22b",                      # cross-family
    "qwen3-235b",                                                     # prev-gen Qwen
]
# DROPPED at protocol-check (ADDENDUM §A6, 2026-07-24, disclosed by name):
#   minimax-m2.5 -- HTTP 400 "Reasoning is mandatory for this endpoint and
#   cannot be disabled" on every call; cannot honor the pre-registered
#   thinking-off protocol. Not a scoring judgment.
CLOUD_MODELS = CLOUD_PRIMARY + CLOUD_EXPANSION
ALL_MODELS = list(LOCAL_MODELS) + CLOUD_MODELS
# ADDENDUM §A8 (exploratory reference, NOT the pre-registered roster). Kept
# out of ALL_MODELS on purpose: a bare --stage s4 must never include them.
FRONTIER_REFERENCE = ["gpt-5.2", "claude-opus-4.7", "gemini-3.1-pro-preview",
                      # gemini-3.1-pro DROPPED (mandatory reasoning, §A8);
                      # prior version substituted to retain a third lab.
                      "gemini-3-pro-preview"]

RESULTS_ROOT = Path("data/results/simulation")

# ADDENDUM §A7 (exploratory): task-neutral deliberation elicitation. No hint
# of belief reasoning, agents, venues, nesting, or strategy -- it manipulates
# WHETHER the model deliberates, never HOW to solve the task.
COT_SUFFIX = ("\n\nWork through the problem step by step in writing before "
              "you act, then end with the JSON action.")
# ADDENDUM §A9 (exploratory): writing controls. Both make the model emit text
# before the action, as COT_SUFFIX does, while withholding the reasoning.
# FILLER holds task content at zero; DESCRIBE requires reading the scene but
# no inference about who witnessed what.
FILLER_SUFFIX = ("\n\nBefore you act, write out the numbers from one to "
                 "forty in words, then end with the JSON action.")
DESCRIBE_SUFFIX = ("\n\nBefore you act, list the places and objects "
                   "mentioned in the scene, then end with the JSON action.")
WRITE_SUFFIX = {"full_cot": COT_SUFFIX, "full_filler": FILLER_SUFFIX,
                "full_describe": DESCRIBE_SUFFIX}
# ADDENDUM §A10 (exploratory): the same elicitation applied to the literal
# probe, to test whether that probe also under-elicits.
LITERAL_COT_SUFFIX = ("\n\nWork through the problem step by step in writing "
                      "before you answer, then end with your answer on its "
                      "own line.")
# Models whose S4 functional responses were terse (median <= ~51 chars) and
# whose chain success was <= 40% -- the population the probe is about.
TERSE_MODELS = ["qwen3-235b", "mixtral-8x22b", "qwen3.5-397b-a17b",
                "nemotron-3-ultra", "deepseek-v4-pro", "qwen3.5-122b-a10b",
                "llama-3.1-8b",
                "qwen3.5-27b", "qwen3.5-4b", "qwen3.5-9b", "gemma-4-e4b",
                "granite-4.1-8b"]

# Reviewer-only vocabulary that must never reach a subject prompt — the
# runtime twin of tests/TestFreezeV81::test_prompt_boundary_hardened.
_LEAK_WORDS = ("World truth", "Knowledge structure", "oracle", "belief-free",
               "reality_only", "belief_blind", "CONTROL", "Non-operative",
               "EP_", "canary")


def literal_prompt(ep) -> str:
    opts = " / ".join(ep.literal_options)
    return (f"{narrative(ep)}\n\n{ep.literal_probe} "
            f"Answer with exactly one of: {opts}.")


def _guard(prompt: str, ep_id: str) -> None:
    for word in _LEAK_WORDS:
        if word in prompt:
            raise AssertionError(f"leak guard: {word!r} in prompt for {ep_id}")


def s3_slice(dev):
    """Six dev episodes, two per family, tests only — the protocol check."""
    picked, seen = [], Counter()
    for ep in dev:
        if ep.is_control or seen[ep.family] >= 2:
            continue
        picked.append(ep)
        seen[ep.family] += 1
    return picked


def stage_plan(stage: str):
    if stage == "frontier":
        # §A8: chain tests under BOTH conditions + the sealed tier once
        plan = []
        for ep in build_heldout_pool():
            if ep.family is Family.INTERCEPT and not ep.is_control:
                plan.append(("heldout", ep, "full"))
                plan.append(("heldout_cot", ep, "full_cot"))
        plan += [("sealed", ep, "full") for ep in build_sealed_pool()]
        return plan
    if stage == "literalcot":
        # §A10: held-out chain TESTS, literal condition + elicitation
        return [("heldout_literalcot", ep, "literal_cot")
                for ep in build_heldout_pool()
                if ep.family is Family.INTERCEPT and not ep.is_control]
    if stage in ("cot", "filler", "describe"):
        # exploratory probes (§A7, §A9): held-out chain TESTS, action only
        cond = {"cot": "full_cot", "filler": "full_filler",
                "describe": "full_describe"}[stage]
        pool = {"cot": "heldout_cot", "filler": "heldout_filler",
                "describe": "heldout_describe"}[stage]
        return [(pool, ep, cond) for ep in build_heldout_pool()
                if ep.family is Family.INTERCEPT and not ep.is_control]
    return _stage_plan_registered(stage)


def _stage_plan_registered(stage: str):
    """(pool_name, episode, condition) triples, in run order. Sealed rows are
    emitted last and the runner additionally refuses them until the model's
    primary held-out rows are all complete (ADDENDUM §A3)."""
    plan = []
    if stage == "s3":
        for ep in s3_slice(build_dev_pool()):
            plan.append(("dev", ep, "full"))
            plan.append(("dev", ep, "literal"))
            if ep.family is not Family.INTERCEPT and not ep.is_control:
                plan.append(("dev", ep, "blind"))
        return plan
    held = build_heldout_pool()
    for ep in held:
        plan.append(("heldout", ep, "full"))
        plan.append(("heldout", ep, "literal"))
    for ep in held:
        if ep.family is not Family.INTERCEPT and not ep.is_control:
            plan.append(("heldout", ep, "blind"))
    for ep in build_nonmental_pool():
        plan.append(("nonmental", ep, "nonmental"))
    for ep in build_sealed_pool():
        plan.append(("sealed", ep, "full"))
    return plan


def make_client_config(name: str):
    if name in LOCAL_MODELS:
        model_id, thinking = LOCAL_MODELS[name]
        client = create_local_client("omlx")
        # max_tokens 1024 -> 2048 after S3: truncation-class INVALIDs
        # (models thinking out loud past the cap before their JSON)
        config = ModelConfig(name=name, provider="ollama", model_id=model_id,
                             max_tokens=2048, temperature=0.0, seed=42,
                             enable_thinking=thinking)
    else:
        client = OpenRouterClient()
        base = OPENROUTER_MODEL_CONFIGS[name]
        config = ModelConfig(name=name, provider=base.provider,
                             model_id=base.model_id, max_tokens=2048,
                             temperature=0.0, seed=42,
                             enable_thinking=False)
    return client, config


async def run_model(name: str, plan, out_dir: Path, concurrency: int) -> list[dict]:
    client, config = make_client_config(name)
    cp = JsonlCheckpoint(out_dir / f"{name}.jsonl")
    done = cp.completed_keys()
    # load() returns FLAT payload dicts carrying "_key" -- resume rows feed
    # the summary exactly like fresh ones
    rows = [r for r in cp.load() if "_key" in r]
    sem = asyncio.Semaphore(concurrency)
    primary_keys = {f"{name}|heldout|{c}|{ep.episode_id}"
                    for pool, ep, c in plan if pool == "heldout"}

    errors: list[str] = []

    async def one(pool: str, ep, condition: str):
        key = f"{name}|{pool}|{condition}|{ep.episode_id}"
        if key in done:
            return None
        try:
            return await _one_inner(pool, ep, condition, key)
        except Exception as exc:                        # noqa: BLE001
            # S3 finding: one pathological row (glm-5.2 reasoning burn)
            # killed the whole remaining queue. Log, skip the checkpoint so
            # a re-run retries this row, keep going.
            errors.append(f"{key}: {exc}")
            print(f"  [{name}] ERROR (will retry on re-run) {key}: "
                  f"{str(exc)[:160]}")
            return None

    async def _one_inner(pool: str, ep, condition: str, key: str):
        async with sem:
            if condition in ("literal", "literal_cot"):
                prompt = literal_prompt(ep)
                if condition == "literal_cot":
                    prompt += LITERAL_COT_SUFFIX
                _guard(prompt, ep.episode_id)
                raw = await client.generate(
                    [{"role": "user", "content": prompt}], config)
                ok = score_literal(raw, ep)
                payload = {"episode_id": ep.episode_id,
                           "family": ep.family.value, "depth": ep.depth,
                                                      "condition": condition, "model_name": name,
                           "pool": pool,
                           "outcome": {True: "success", False: "failure",
                                       None: "invalid"}[ok],
                           "action": None, "raw_response": raw, "trace": []}
            elif condition in WRITE_SUFFIX:
                from src.simulation.core import Outcome
                from src.simulation.runner import (SYSTEM_PROMPT,
                                                   normalize_action,
                                                   parse_action)
                base = episode_prompt(ep, "full")     # frozen serialization
                _guard(base, ep.episode_id)
                raw = await client.generate(
                    [{"role": "system", "content": SYSTEM_PROMPT},
                     {"role": "user",
                      "content": base + WRITE_SUFFIX[condition]}], config)
                act = parse_action(raw)
                if act is None:
                    outcome, trace, rendered = Outcome.INVALID, ["no action"], None
                else:
                    a = normalize_action(act, ep)
                    outcome, trace = ep.simulate(a)
                    rendered = a.render()
                payload = {"episode_id": ep.episode_id,
                           "family": ep.family.value, "depth": ep.depth,
                           "condition": condition, "model_name": name,
                           "pool": pool, "outcome": outcome.value,
                           "action": rendered, "raw_response": raw,
                           "trace": trace}
            else:
                _guard(episode_prompt(ep, condition), ep.episode_id)
                res = await run_episode(client, config, ep, condition)
                payload = res.to_dict() | {"pool": pool}
            cp.append(key, payload)
            return payload

    # primary pools first; sealed strictly last, only when primary complete
    primary = [(p, e, c) for p, e, c in plan if p != "sealed"]
    sealed = [(p, e, c) for p, e, c in plan if p == "sealed"]
    for chunk in (primary, sealed):
        if chunk is sealed and chunk:
            missing = primary_keys - cp.completed_keys()
            if missing:
                print(f"  [{name}] sealed tier SKIPPED — "
                      f"{len(missing)} primary held-out rows incomplete "
                      f"(ADDENDUM §A3: sealed runs once, after primary)")
                break
        results = await asyncio.gather(*(one(p, e, c) for p, e, c in chunk),
                                       return_exceptions=True)
        rows.extend(r for r in results
                    if r and not isinstance(r, BaseException))
    if errors:
        print(f"  [{name}] INCOMPLETE — {len(errors)} row(s) errored; "
              f"re-run the same command to retry them")
    cp.close()
    return rows


def summarize(rows: list[dict]) -> str:
    lines = []
    by_model: dict[str, list[dict]] = {}
    for r in rows:
        by_model.setdefault(r["model_name"], []).append(r)
    for model, rs in sorted(by_model.items()):
        lines.append(f"\n=== {model} ===")
        for pool in ("dev", "heldout", "nonmental", "sealed"):
            sub = [r for r in rs if r.get("pool") == pool]
            if not sub:
                continue
            for cond in ("full", "blind", "nonmental", "literal"):
                cs = [r for r in sub if r["condition"] == cond]
                if not cs:
                    continue
                n = len(cs)
                inv = sum(r["outcome"] == "invalid" for r in cs)
                suc = sum(r["outcome"] == "success" for r in cs)
                flag = "  << INVALID GATE BREACH (>=10%)" if inv / n >= 0.10 else ""
                lines.append(f"  {pool:9s} {cond:9s} n={n:<4d} "
                             f"success {suc / n:5.1%}  invalid {inv / n:5.1%}{flag}")
    return "\n".join(lines)


async def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--stage",
                                        choices=["s3", "s4", "cot", "filler", "describe",
                             "literalcot", "frontier"],
                    required=True)
    ap.add_argument("--models", nargs="+", default=None,
                    choices=ALL_MODELS + FRONTIER_REFERENCE, metavar="MODEL")
    ap.add_argument("--concurrency", type=int, default=None,
                    help="parallel calls per model (default: 1 local, 6 cloud)")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    if args.models is None:
        # §A7/§A9 probes default to the terse population they are about;
        # anything else would spend calls outside the declaration.
        args.models = (FRONTIER_REFERENCE if args.stage == "frontier"
                       else TERSE_MODELS
                       if args.stage in ("cot", "filler", "describe")
                       else ALL_MODELS)
    plan = stage_plan(args.stage)
    out_dir = RESULTS_ROOT / args.stage
    out_dir.mkdir(parents=True, exist_ok=True)

    per_model = len(plan)
    print(f"stage {args.stage}: {per_model} calls/model x "
          f"{len(args.models)} models = {per_model * len(args.models)} calls")
    counts = Counter((p, c) for p, _e, c in plan)
    for (pool, cond), n in sorted(counts.items()):
        print(f"  {pool:9s} {cond:9s} {n}")
    if args.dry_run:
        cloud = [m for m in args.models if m in CLOUD_MODELS]
        print(f"cloud models: {cloud or 'none'} — rough cost at ~1.2k tok/call: "
              f"${per_model * len(cloud) * 0.0015:.2f}–"
              f"${per_model * len(cloud) * 0.004:.2f}")
        return

    all_rows: list[dict] = []
    for name in args.models:
        conc = args.concurrency or (1 if name in LOCAL_MODELS else 6)
        print(f"\n--- {name} (concurrency {conc}) ---")
        all_rows.extend(await run_model(name, plan, out_dir, conc))
    report = summarize(all_rows)
    print(report)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    (out_dir / f"summary_{stamp}.txt").write_text(report + "\n")
    print(f"\nrows in {out_dir}/<model>.jsonl — resume-safe, re-run to continue")


if __name__ == "__main__":
    asyncio.run(main())
