"""The two collections made after peer review (addendum section A12).

Conditions
  check   §A12.10 protocol check: every think model answers two dev-pool
          chain tests under full_think. Dev episodes only, so no held-out row
          is spent. Writes after_review_dev/.
  cot7    §A12.9: the §A7 elicitation on the seven scored models §A7 did not
          cover, with §A7's protocol unchanged (temperature 0, seed 42,
          reasoning off, 2048 tokens, the same budget escalation, the same
          client retries). Writes after_review_cot/.
  think   §A12.10: the frozen full prompt, byte-identical, with the
          provider's reasoning switch on, temperature 0.6, top-p 0.95,
          16384 tokens, no budget escalation and no client retries. Only
          models whose check showed reasoning. Writes after_review_think/.

Every call goes through OpenRouter and records the cost OpenRouter reports.
A shared budget refuses to start a call once spend plus the worst case of the
calls in flight would pass --budget, which defaults to the live balance minus
$1. A call that fails is charged its full reservation, since it may have been
billed. Only one run_after_review process may run per results root.

Resume-safe, with the same JSONL checkpoint keys as run_study.py
(model|pool|condition|episode). Re-running a command fills in missing rows,
never repeats a finished one, and refuses to resume under changed settings.
--dry-run makes no generation call: it prints the plan, the live balance, the
exact request of the first call and the cost estimate.

Usage:
    uv run python scripts/run_after_review.py --condition check --dry-run
    uv run python scripts/run_after_review.py --condition check
    uv run python scripts/run_after_review.py --condition cot7
    uv run python scripts/run_after_review.py --condition think
"""

import argparse
import asyncio
import fcntl
import hashlib
import json
import os
import subprocess
import sys
import urllib.request
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

import openai

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.run_study import COT_SUFFIX, TERSE_MODELS, _guard  # noqa: E402
from src.clients.base import ModelConfig  # noqa: E402
from src.clients.openrouter import OPENROUTER_MODEL_CONFIGS, OpenRouterClient  # noqa: E402
from src.simulation.core import Family, Outcome  # noqa: E402
from src.simulation.library import build_dev_pool, build_heldout_pool  # noqa: E402
from src.simulation.runner import (  # noqa: E402
    SYSTEM_PROMPT,
    episode_prompt,
    normalize_action,
    parse_action,
    run_episode,
)
from src.utils.checkpoint import JsonlCheckpoint  # noqa: E402

RESULTS = ROOT / "data" / "results" / "simulation"
API = "https://openrouter.ai/api/v1"

# §A12.9: the scored models outside §A7's terse population. Checked at start
# against the S4 roster, so this list cannot drift from what was scored.
COT7_MODELS = ["deepseek-v3.2", "gemma-4-31b", "glm-5.2", "kimi-k3",
               "llama-3.3-70b", "llama-4-maverick", "llama-4-scout"]
# §A12.10: scored models whose OpenRouter endpoint advertises reasoning.
THINK_MODELS = ["qwen3.5-9b", "qwen3.5-27b", "qwen3.5-122b-a10b",
                "qwen3.5-397b-a17b", "gemma-4-31b", "deepseek-v3.2",
                "deepseek-v4-pro", "nemotron-3-ultra", "glm-5.2", "kimi-k3"]
SDK_DEFAULT_RETRIES = 2            # openai.AsyncOpenAI's default, used at S4


@dataclass(frozen=True)
class Settings:
    temperature: float
    max_tokens: int
    seed: int
    reasoning_on: bool
    top_p: float | None = None
    escalate: bool = False          # double max_tokens on an empty, cut-off reply
    timeout: float | None = None    # None keeps the client default, as at S4
    sdk_retries: int | None = None  # None keeps the client default, as at S4

    @property
    def retries(self) -> int:
        return SDK_DEFAULT_RETRIES if self.sdk_retries is None else self.sdk_retries

    def as_dict(self) -> dict:
        return {"temperature": self.temperature, "top_p": self.top_p,
                "max_tokens": self.max_tokens, "seed": self.seed,
                "reasoning_on": self.reasoning_on, "escalate": self.escalate,
                "timeout": self.timeout, "sdk_retries": self.retries,
                "require_parameters": self.reasoning_on}


# §A7, unchanged: OpenRouterClient.generate with enable_thinking=False.
COT_SETTINGS = Settings(temperature=0.0, max_tokens=2048, seed=42,
                        reasoning_on=False, escalate=True)
# §A12.10. No client retries: a timed-out 16k-token request is not re-sent
# behind the budget's back; the row errors and a re-run retries it.
THINK_SETTINGS = Settings(temperature=0.6, top_p=0.95, max_tokens=16384,
                          seed=42, reasoning_on=True, timeout=1800.0,
                          sdk_retries=0)

CONDITIONS = {
    #          dir        pool            condition    settings        models
    "check": ("after_review_dev", "dev_think", "full_think", THINK_SETTINGS, THINK_MODELS),
    "cot7": ("after_review_cot", "heldout_cot", "full_cot", COT_SETTINGS, COT7_MODELS),
    "think": ("after_review_think", "heldout_think", "full_think", THINK_SETTINGS, THINK_MODELS),
}
CHECK_EPISODES = 2
# Output tokens assumed for the "expected" cost line of a dry run. A guess,
# printed as one; the budget guard uses the worst case, never this.
TYPICAL_OUTPUT_TOKENS = {"check": 5000, "cot7": 450, "think": 5000}
PROMPT_TOKENS_BOUND = 1500         # the longest chain prompt is ~600 tokens
# What full_think sends and require_parameters makes a provider honour.
THINK_PARAMS = {"reasoning", "top_p", "seed", "temperature", "max_tokens"}
LOCK_NAME = ".run_after_review.lock"        # in the results root; load_rows reads only *.jsonl


# ------------------------------------------------------------------ requests

def build_params(model_id: str, messages: list[dict], s: Settings,
                 headers: dict) -> dict:
    """The request, built in the same order and with the same fields as
    OpenRouterClient.generate. The only addition for §A7's protocol is usage
    accounting, which asks OpenRouter to report the cost and does not change
    generation."""
    params: dict = {"model": model_id, "messages": messages,
                    "temperature": s.temperature, "max_tokens": s.max_tokens,
                    "extra_headers": headers}
    params["seed"] = s.seed
    if s.top_p is not None:
        params["top_p"] = s.top_p
    params["extra_body"] = {"reasoning": {"enabled": s.reasoning_on},
                            "usage": {"include": True}}
    if s.reasoning_on:
        # §A12.10 amendment: route only to providers that honour every
        # parameter sent, so reasoning and top-p cannot be silently dropped.
        params["extra_body"]["provider"] = {"require_parameters": True}
    if s.timeout is not None:
        params["timeout"] = s.timeout
    return params


def request_record(params: dict) -> dict:
    """The request as stored with each row: everything but the text."""
    return {k: v for k, v in params.items()
            if k not in ("messages", "extra_headers")}


@dataclass
class CallResult:
    content: str                      # the answer: the only text ever scored
    reasoning: str
    meta: dict = field(default_factory=dict)
    raw_content: str = ""             # content exactly as the provider sent it


def split_inline_think(content: str) -> tuple[str, str, bool]:
    """(answer, inline reasoning, tagged). Some providers write reasoning into
    the content between think tags, or emit only the closing tag after a
    prefilled opening one. Everything up to the last closing tag is reasoning,
    and so is any block opened after it that never closes; only the text
    outside every think block is the answer."""
    if "</think>" in content:
        head, _, tail = content.rpartition("</think>")
        reasoning = head + "</think>"
    elif "<think>" in content:
        tail, reasoning = content, ""
    else:
        return content, "", False
    if "<think>" in tail:
        i = tail.index("<think>")
        return tail[:i], reasoning + tail[i:], True
    return tail, reasoning, True


def extract(resp, reasoning_on: bool) -> CallResult:
    """Read the answer, the reasoning and OpenRouter's accounting fields.
    OpenRouter's extras (reasoning, provider, cost) arrive as pydantic extra
    attributes on the OpenAI response objects."""
    choice = resp.choices[0]
    msg = choice.message
    raw = msg.content or ""
    reasoning = getattr(msg, "reasoning", None) or ""
    if not isinstance(reasoning, str):
        reasoning = json.dumps(reasoning, default=str)
    answer, inline, tagged = (split_inline_think(raw) if reasoning_on
                              else (raw, "", False))
    if inline:
        reasoning = f"{reasoning}\n{inline}" if reasoning else inline
    usage = resp.usage
    details = getattr(usage, "completion_tokens_details", None) if usage else None
    meta = {
        "finish_reason": choice.finish_reason,
        "provider": getattr(resp, "provider", None),
        "served_model": getattr(resp, "model", None),
        "prompt_tokens": getattr(usage, "prompt_tokens", None),
        "completion_tokens": getattr(usage, "completion_tokens", None),
        "reasoning_tokens": getattr(details, "reasoning_tokens", None),
        "cost": getattr(usage, "cost", None),
        "content_chars": len(answer),
        "reasoning_chars": len(reasoning),
        "inline_think": tagged,
    }
    return CallResult(content=answer, reasoning=reasoning, meta=meta,
                      raw_content=raw)


class CallError(RuntimeError):
    """A call that may have been billed: charged its whole reservation."""

    def __init__(self, msg: str, attempts: list[dict] | None = None):
        super().__init__(msg)
        self.attempts = attempts or []


class CallRefusedError(CallError):
    """The provider refused the request before generating (a 4xx): charged
    only for any earlier attempt that did generate."""


# §A12.10 runs with the client's retries off, so rate limits are retried here,
# where the budget can see them. A 429 is a refusal, never billed.
RATE_LIMIT_DELAYS = (5.0, 10.0, 20.0, 40.0, 60.0, 60.0)


async def _create(api, params: dict, s: Settings) -> tuple[object, int]:
    """(response, retries the client took). The raw-response call is the same
    request; it only exposes how many times the client silently re-sent it."""
    waits = list(RATE_LIMIT_DELAYS) if s.sdk_retries == 0 else []
    while True:
        try:
            raw = await api.chat.completions.with_raw_response.create(**params)
            return raw.parse(), int(getattr(raw, "retries_taken", 0) or 0)
        except openai.RateLimitError:
            if not waits:
                raise
            await asyncio.sleep(waits.pop(0))


async def call(client: OpenRouterClient, model_id: str, messages: list[dict],
               s: Settings) -> CallResult:
    """One generation. An empty answer cut off by the token limit is returned
    (it scores INVALID); with escalation on it first doubles the limit, as
    OpenRouterClient.generate does. Any other empty answer raises, so the row
    is not checkpointed and a re-run retries it — the S4 behaviour. Every
    attempt's usage is kept, so escalation is charged in full, and so is any
    request the client re-sent behind the scenes."""
    params = build_params(model_id, messages, s, client._get_extra_headers())
    request = request_record(params)
    api = (client.client if s.sdk_retries is None
           else client.client.with_options(max_retries=s.sdk_retries))
    attempts: list[dict] = []
    while True:
        try:
            resp, retried = await _create(api, params, s)
        except openai.APIStatusError as exc:
            if 400 <= exc.status_code < 500:
                raise CallRefusedError(f"{exc.status_code} from {model_id}: {exc}",
                                   attempts) from exc
            raise CallError(f"{exc.status_code} from {model_id}: {exc}",
                            attempts) from exc
        if getattr(resp, "error", None):
            raise CallError(f"OpenRouter error: {resp.error}", attempts)
        res = extract(resp, s.reasoning_on)
        attempts.append({k: res.meta[k] for k in
                         ("cost", "prompt_tokens", "completion_tokens",
                          "finish_reason")}
                        | {"retries_taken": retried,
                           "max_tokens": params["max_tokens"]})
        res.meta |= {"attempts": attempts, "max_tokens_final": params["max_tokens"],
                     "request": request}
        if res.content.strip():
            return res
        cut_off = res.meta["finish_reason"] == "length"
        if cut_off and s.escalate:
            # OpenRouterClient.generate: double up to REASONING_BUDGET_RETRIES
            # times, then refuse to return an empty turn.
            if len(attempts) <= OpenRouterClient.REASONING_BUDGET_RETRIES:
                params["max_tokens"] *= 2
                continue
        elif cut_off:
            res.meta["truncated"] = True
            return res
        raise CallError(f"empty answer from {model_id} after {len(attempts)} "
                        f"attempt(s), finish_reason={res.meta['finish_reason']}",
                        attempts)


class _Recorder:
    """Stands in for an LLMClient so that run_episode builds, parses and scores
    the think rows exactly as it did every S4 `full` row."""

    def __init__(self, fn):
        self._fn = fn
        self.result: CallResult | None = None

    async def generate(self, messages: list[dict], config: ModelConfig) -> str:
        self.result = await self._fn(messages)
        return self.result.content


def cot_messages(ep) -> list[dict]:
    """The §A7 request: run_study.py's WRITE_SUFFIX path, verbatim."""
    base = episode_prompt(ep, "full")
    _guard(base, ep.episode_id)
    return [{"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": base + COT_SUFFIX}]


def full_messages(ep) -> list[dict]:
    """What run_episode sends for `full`; used only for dry-run display."""
    return [{"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": episode_prompt(ep, "full")}]


# ------------------------------------------------------------------ budget

class Budget:
    """Committed spend plus the worst case of in-flight calls never exceeds
    the cap. A refused call is not checkpointed, so a re-run after a top-up
    completes it."""

    def __init__(self, cap: float):
        self.cap = cap
        self.spent = 0.0
        self.reserved = 0.0
        self.refused = 0
        self._lock = asyncio.Lock()

    async def reserve(self, amount: float) -> bool:
        async with self._lock:
            if self.spent + self.reserved + amount > self.cap:
                self.refused += 1
                return False
            self.reserved += amount
            return True

    async def settle(self, reserved: float, actual: float) -> None:
        async with self._lock:
            self.reserved -= reserved
            self.spent += actual


def worst_case(price: tuple[float, float], s: Settings) -> float:
    """Most one call can cost: every escalation step and every client retry
    billed at the token limit."""
    pin, pout = price
    steps = 3 if s.escalate else 1
    out = s.max_tokens * (1 + 2 + 4 if s.escalate else 1)
    return (steps * PROMPT_TOKENS_BOUND * pin + out * pout) * (1 + s.retries)


def actual_cost(meta: dict, price: tuple[float, float]) -> float:
    """Sum over every attempt: OpenRouter's reported cost where given,
    otherwise tokens at the ceiling price."""
    total, sources = 0.0, set()
    for a in meta.get("attempts", [meta]):
        if isinstance(a.get("cost"), (int, float)):
            total += float(a["cost"])
            sources.add("reported")
        else:
            total += ((a.get("prompt_tokens") or PROMPT_TOKENS_BOUND) * price[0]
                      + (a.get("completion_tokens") or 0) * price[1])
            sources.add("estimated")
        if a.get("retries_taken"):
            # a request the client re-sent may have been billed; charge each
            # at its worst case, since OpenRouter reports only the last one
            total += a["retries_taken"] * (PROMPT_TOKENS_BOUND * price[0]
                                           + (a.get("max_tokens") or 0) * price[1])
            sources.add("retry worst case")
    meta["cost_source"] = "+".join(sorted(sources))
    return total


# ------------------------------------------------------------------ OpenRouter facts

def _get(path: str, key: str | None = None) -> dict:
    headers = {"Authorization": f"Bearer {key}"} if key else {}
    req = urllib.request.Request(f"{API}/{path}", headers=headers)
    with urllib.request.urlopen(req, timeout=30) as fh:
        return json.load(fh)


def fetch_catalogue() -> dict[str, dict]:
    return {m["id"]: m for m in _get("models")["data"]}


def fetch_balance() -> float:
    d = _get("credits", os.environ["OPENROUTER_API_KEY"])["data"]
    return float(d["total_credits"]) - float(d["total_usage"])


def model_id(name: str) -> str:
    """Resolved exactly as run_study.py resolved it for S4."""
    resolver = OpenRouterClient.__new__(OpenRouterClient)
    return resolver._get_model_id(OPENROUTER_MODEL_CONFIGS[name])


def price_of(entry: dict) -> tuple[float, float]:
    p = entry["pricing"]
    return float(p["prompt"]), float(p["completion"])


def price_ceiling(mid: str, require: set[str] | None) -> tuple[float, float]:
    """The dearest provider that could serve the request. Providers price one
    model differently and routing picks among them, so the budget reserves at
    this ceiling rather than at the catalogue price."""
    eps = _get(f"models/{mid}/endpoints")["data"]["endpoints"]
    eligible = [e for e in eps
                if not require or require <= set(e.get("supported_parameters") or [])]
    if not eligible:
        raise SystemExit(f"{mid}: no provider supports {sorted(require or [])}")
    return (max(float(e["pricing"]["prompt"]) for e in eligible),
            max(float(e["pricing"]["completion"]) for e in eligible))


# ------------------------------------------------------------------ guards

def scored_models() -> set[str]:
    return {p.stem for p in (RESULTS / "s4").glob("*.jsonl")}


def check_roster() -> None:
    """COT7 must be exactly the scored models §A7 did not elicit."""
    unelicited = scored_models() - set(TERSE_MODELS)
    if unelicited != set(COT7_MODELS):
        raise SystemExit(f"COT7_MODELS {sorted(COT7_MODELS)} != scored minus "
                         f"§A7 {sorted(unelicited)}")


def existing_cot_models() -> set[str]:
    """Models that already have full_cot rows anywhere outside after_review_cot/."""
    found = set()
    for stage in ("cot", "frontier"):
        for f in (RESULTS / stage).glob("*.jsonl"):
            for line in f.read_text().splitlines():
                if line.strip() and json.loads(line).get("condition") == "full_cot":
                    found.add(f.stem)
                    break
    return found


def reasoning_shown(row: dict) -> bool:
    m = row.get("meta") or {}
    return bool((m.get("reasoning_tokens") or 0) > 0
                or (m.get("reasoning_chars") or 0) > 0 or m.get("inline_think"))


def check_status(out_root: Path) -> dict[str, str]:
    """§A12.10 gate: passed if either dev call showed reasoning."""
    status: dict[str, str] = {}
    for name in THINK_MODELS:
        cp = JsonlCheckpoint(out_root / "after_review_dev" / f"{name}.jsonl")
        rows = [r for r in cp.load() if "_key" in r]
        if len(rows) < CHECK_EPISODES:
            status[name] = f"check incomplete ({len(rows)}/{CHECK_EPISODES})"
        elif any(reasoning_shown(r) for r in rows):
            status[name] = "passed"
        else:
            status[name] = "reasoning not honoured"
    return status


def provenance() -> dict:
    """The commit the rows were collected at, and whether the code that
    shapes them had uncommitted changes."""
    def git(*a: str) -> str:
        return subprocess.run(["git", *a], cwd=ROOT, capture_output=True,
                              text=True, check=True).stdout.strip()
    try:
        dirty = git("status", "--porcelain", "--untracked-files=all", "--",
                    "scripts", "src", "docs", "tests")
        return {"commit": git("rev-parse", "HEAD"), "dirty": bool(dirty)}
    except (OSError, subprocess.CalledProcessError):
        return {"commit": None, "dirty": True}


def acquire_run_lock(out_root: Path):
    """One run_after_review process per results root, so two terminals cannot double a
    row or each spend the whole balance. The lock file lives in the root
    itself, so every process that writes there sees the same one."""
    out_root.mkdir(parents=True, exist_ok=True)
    # held open for the whole run: closing the file releases the lock
    fh = open(out_root / LOCK_NAME, "w")  # noqa: SIM115
    try:
        fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        raise SystemExit("another run_after_review is already running against "
                         f"{out_root}") from None
    return fh


# ------------------------------------------------------------------ plan

def episodes_for(condition: str, limit: int | None) -> list:
    if condition == "check":
        eps = [e for e in build_dev_pool()
               if e.family is Family.INTERCEPT and not e.is_control][:CHECK_EPISODES]
    else:
        eps = [e for e in build_heldout_pool()
               if e.family is Family.INTERCEPT and not e.is_control]
    return eps[:limit] if limit else eps


def row_key(name: str, pool: str, condition: str, ep_id: str) -> str:
    return f"{name}|{pool}|{condition}|{ep_id}"


async def run_model(name: str, condition: str, episodes: list, out_root: Path,
                    client: OpenRouterClient, price: tuple[float, float],
                    budget: Budget, concurrency: int,
                    prov: dict | None = None) -> dict:
    """price is the ceiling: it sizes reservations and any cost OpenRouter
    does not report."""
    stage_dir, pool, cond, s, _models = CONDITIONS[condition]
    mid = model_id(name)
    cp = JsonlCheckpoint(out_root / stage_dir / f"{name}.jsonl")
    existing = [r for r in cp.load() if "_key" in r]
    for r in existing:
        if r.get("settings") != s.as_dict():
            raise SystemExit(f"{name}: existing row {r['_key']} was collected "
                             f"under {r.get('settings')}, not {s.as_dict()}; "
                             f"refusing to mix settings")
    done = {r["_key"] for r in existing}
    sem = asyncio.Semaphore(concurrency)
    config = ModelConfig(name=name, provider="openrouter", model_id=mid,
                         max_tokens=s.max_tokens, temperature=s.temperature,
                         seed=s.seed, enable_thinking=s.reasoning_on)
    tally: Counter = Counter()
    errors: list[str] = []
    reserve = worst_case(price, s)

    async def one(ep) -> None:
        key = row_key(name, pool, cond, ep.episode_id)
        if key in done:
            tally["already done"] += 1
            return
        async with sem:
            if not await budget.reserve(reserve):
                tally["refused by budget"] += 1
                return
            spent = reserve        # a failed call may have been billed
            try:
                payload = await _one(ep)
                spent = actual_cost(payload["meta"], price)
                payload["meta"]["cost_charged"] = spent
                cp.append(key, payload)
                tally[payload["outcome"]] += 1
                if payload["meta"].get("truncated"):
                    tally["truncated"] += 1
            except CallRefusedError as exc:
                spent = actual_cost({"attempts": exc.attempts}, price)
                errors.append(f"{key}: {exc}")
                tally["refused by provider (retry on re-run)"] += 1
            except Exception as exc:                    # noqa: BLE001
                errors.append(f"{key}: {exc}")
                tally["error (retry on re-run)"] += 1
            finally:
                await budget.settle(reserve, spent)

    async def _one(ep) -> dict:
        if condition == "cot7":
            res = await call(client, mid, cot_messages(ep), s)
            act = parse_action(res.content)
            if act is None:
                outcome, trace, rendered = Outcome.INVALID, ["no action"], None
            else:
                a = normalize_action(act, ep)
                outcome, trace = ep.simulate(a)
                rendered = a.render()
            payload = {"episode_id": ep.episode_id, "family": ep.family.value,
                       "depth": ep.depth, "condition": cond, "model_name": name,
                       "pool": pool, "outcome": outcome.value,
                       "action": rendered, "raw_response": res.content,
                       "trace": trace}
        else:
            _guard(episode_prompt(ep, "full"), ep.episode_id)
            rec = _Recorder(lambda messages: call(client, mid, messages, s))
            result = await run_episode(rec, config, ep, "full")
            res = rec.result
            assert res is not None
            payload = result.to_dict() | {"condition": cond, "pool": pool,
                                          "reasoning": res.reasoning,
                                          "raw_content": res.raw_content}
        payload["meta"] = res.meta | {"model_id": mid}
        payload["settings"] = s.as_dict()
        payload["provenance"] = prov or provenance()
        return payload

    await asyncio.gather(*(one(ep) for ep in episodes))
    cp.close()
    for e in errors[:5]:
        print(f"  [{name}] ERROR {e[:200]}")
    return {"model": name, "tally": dict(tally), "errors": len(errors)}


# ------------------------------------------------------------------ main

def plan_models(condition: str, requested: list[str] | None,
                catalogue: dict[str, dict], out_root: Path,
                ignore_gate: bool = False) -> tuple[list, list]:
    """(runnable [(name, catalogue price)], blocked [(name, reason)]).
    ignore_gate lets a dry run price the think models before their check."""
    declared = CONDITIONS[condition][4]
    names = list(dict.fromkeys(requested or declared))
    blocked, runnable = [], []
    gate = check_status(out_root) if condition == "think" else {}
    already_cot = existing_cot_models() if condition == "cot7" else set()
    for name in names:
        if name not in declared:
            raise SystemExit(f"{name} is not declared for {condition} in §A12")
        mid = model_id(name)
        if mid not in catalogue:
            blocked.append((name, f"{mid} not in the OpenRouter catalogue"))
        elif condition != "cot7" and "reasoning" not in (
                catalogue[mid].get("supported_parameters") or []):
            blocked.append((name, "endpoint does not advertise reasoning"))
        elif name in already_cot:
            raise SystemExit(f"{name} already has full_cot rows; §A12.9 "
                             f"never re-runs a completed condition")
        elif (condition == "think" and not ignore_gate
              and gate.get(name) != "passed"):
            blocked.append((name, gate.get(name, "check not run")))
        else:
            runnable.append((name, price_of(catalogue[mid])))
    runnable.sort(key=lambda np: (np[1][1], np[0]))
    return runnable, blocked


async def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--condition", choices=sorted(CONDITIONS), required=True)
    ap.add_argument("--models", nargs="+", default=None, metavar="MODEL",
                    help="a subset of the condition's declared models")
    ap.add_argument("--budget", type=float, default=None,
                    help="spending cap in USD (default: live balance minus $1)")
    ap.add_argument("--concurrency", type=int, default=6,
                    help="parallel calls per model (S4 used 6)")
    ap.add_argument("--parallel-models", type=int, default=3)
    ap.add_argument("--limit", type=int, default=None,
                    help="only the first N episodes per model; held-out "
                         "conditions require a non-study --out-root")
    ap.add_argument("--out-root", type=Path, default=RESULTS,
                    help="results root (default: the study's); point it "
                         "elsewhere for a smoke test")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    study_root = args.out_root.resolve() == RESULTS.resolve()
    if args.limit and args.condition != "check" and study_root:
        raise SystemExit("--limit would write permanent held-out rows into the "
                         "study's results; use --out-root for a smoke test")
    prov = provenance()
    if not args.dry_run and study_root and prov["dirty"]:
        raise SystemExit("uncommitted changes under scripts/, src/, docs/ or "
                         "tests/; commit before collecting into the study")
    lock = None if args.dry_run else acquire_run_lock(args.out_root)

    check_roster()
    stage_dir, pool, cond, s, _ = CONDITIONS[args.condition]
    catalogue = fetch_catalogue()
    balance = fetch_balance()
    cap = args.budget if args.budget is not None else balance - 1.0
    if cap > balance:
        raise SystemExit(f"--budget ${cap:.2f} exceeds the balance ${balance:.2f}")
    runnable, blocked = plan_models(args.condition, args.models, catalogue,
                                    args.out_root, ignore_gate=args.dry_run)
    gate = check_status(args.out_root) if args.condition == "think" else {}
    episodes = episodes_for(args.condition, args.limit)
    require = THINK_PARAMS if s.reasoning_on else None
    ceilings = {name: price_ceiling(model_id(name), require)
                for name, _ in runnable}
    # cheapest worst case first, so a cap hit lands on the dearest models
    runnable.sort(key=lambda np: (ceilings[np[0]][1], np[0]))

    print(f"§A12 {args.condition}: {pool}/{cond} -> "
          f"{args.out_root / stage_dir}")
    print(f"settings: {s.as_dict()}")
    print(f"commit {prov['commit']}{' (dirty)' if prov['dirty'] else ''}")
    print(f"balance ${balance:.2f}; budget cap ${cap:.2f}")
    typical = TYPICAL_OUTPUT_TOKENS[args.condition]
    exp_total = worst_total = 0.0
    print(f"{'model':20s} {'out $/M':>8s} {'max $/M':>8s} {'todo':>5s} "
          f"{'expected':>9s} {'worst':>8s}")
    for name, price in runnable:
        cp = JsonlCheckpoint(args.out_root / stage_dir / f"{name}.jsonl")
        done = cp.completed_keys()
        todo = sum(row_key(name, pool, cond, e.episode_id) not in done
                   for e in episodes)
        exp = todo * (700 * price[0] + typical * price[1])
        worst = todo * worst_case(ceilings[name], s)
        exp_total += exp
        worst_total += worst
        print(f"{name:20s} {price[1] * 1e6:8.2f} {ceilings[name][1] * 1e6:8.2f} "
              f"{todo:5d} ${exp:8.2f} ${worst:7.2f}"
              + (f"   check: {gate.get(name)}" if gate else ""))
    print(f"{'total':20s} {'':8s} {'':8s} {'':5s} ${exp_total:8.2f} "
          f"${worst_total:7.2f}   (expected: catalogue price, ~{typical} output "
          f"tokens per call; worst: dearest eligible provider, every call and "
          f"retry at the token limit)")
    for name, why in blocked:
        print(f"  not run: {name} — {why}")

    if args.dry_run:
        if runnable and episodes:
            ep = episodes[0]
            msgs = (cot_messages(ep) if args.condition == "cot7"
                    else full_messages(ep))
            print(f"\nfirst request ({runnable[0][0]}, {ep.episode_id}): user "
                  f"prompt sha256 "
                  f"{hashlib.sha256(msgs[1]['content'].encode()).hexdigest()[:16]}")
            params = build_params(model_id(runnable[0][0]), msgs, s,
                                  {"X-Title": "<from client>"})
            print(json.dumps(request_record(params), indent=2, default=str))
        return

    if not runnable:
        raise SystemExit("nothing to run")
    client = OpenRouterClient()
    budget = Budget(cap)
    slots = asyncio.Semaphore(args.parallel_models)

    async def guarded(name: str) -> dict:
        async with slots:
            print(f"--- {name} start ({datetime.now():%H:%M:%S})")
            r = await run_model(name, args.condition, episodes, args.out_root,
                                client, ceilings[name], budget,
                                args.concurrency, prov)
            print(f"--- {name} done {r['tally']} (spent so far "
                  f"${budget.spent:.2f})")
            return r

    results = await asyncio.gather(*(guarded(n) for n, _ in runnable))
    lines = [f"§A12 {args.condition} — {datetime.now():%Y-%m-%d %H:%M}",
             f"commit {prov['commit']}",
             f"spent ${budget.spent:.2f} of cap ${cap:.2f} (failed calls "
             f"charged at their reservation); {budget.refused} call(s) "
             f"refused by the budget"]
    lines += [f"  {r['model']:20s} {r['tally']}" for r in results]
    lines += [f"  not run: {n} — {why}" for n, why in blocked]
    try:
        lines.append(f"balance now ${fetch_balance():.2f}")
    except Exception as exc:                            # noqa: BLE001
        lines.append(f"balance check failed: {exc}")
    report = "\n".join(lines)
    print("\n" + report)
    out = args.out_root / stage_dir
    out.mkdir(parents=True, exist_ok=True)
    (out / f"summary_{datetime.now():%Y%m%d_%H%M%S}.txt").write_text(report + "\n")
    del lock


if __name__ == "__main__":
    asyncio.run(main())
