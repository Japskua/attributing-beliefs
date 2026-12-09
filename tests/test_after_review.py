"""ADDENDUM §A12 scripts: request parity with S4, scoring, budget and the
analysis helpers. No network; the frozen results are read only to check the
roster guards."""

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import httpx
import openai
import pytest
from openai.types.chat import ChatCompletion

from scripts.analysis import after_review as an
from scripts import run_after_review as ra
from scripts.run_study import COT_SUFFIX, TERSE_MODELS
from src.clients.base import ModelConfig
from src.clients.openrouter import OpenRouterClient
from src.simulation.core import Action, Family
from src.simulation.library import build_heldout_pool
from src.simulation.runner import SYSTEM_PROMPT, episode_prompt, run_episode

HELD = build_heldout_pool()
CHAIN = next(e for e in HELD if e.family is Family.INTERCEPT and not e.is_control)


def completion(content="", finish="stop", reasoning=None, cost=0.002,
               reasoning_tokens=None, provider="SomeProvider"):
    message = {"role": "assistant", "content": content}
    if reasoning is not None:
        message["reasoning"] = reasoning
    usage = {"prompt_tokens": 500, "completion_tokens": 40, "total_tokens": 540,
             "cost": cost}
    if reasoning_tokens is not None:
        usage["completion_tokens_details"] = {"reasoning_tokens": reasoning_tokens}
    return ChatCompletion.model_validate({
        "id": "gen-1", "object": "chat.completion", "created": 0,
        "model": "vendor/model", "provider": provider,
        "choices": [{"index": 0, "finish_reason": finish, "message": message}],
        "usage": usage})


class FakeRaw:
    """What with_raw_response.create returns: the parsed body, plus how many
    times the client re-sent the request."""

    def __init__(self, resp, retries_taken=0):
        self._resp, self.retries_taken = resp, retries_taken

    def parse(self):
        return self._resp


def client_with(*responses, retries_taken=0):
    """A real OpenRouterClient whose transport is mocked. Responses may be
    exceptions. with_options (used for think, which turns client retries off)
    returns the same client. `.create` serves the S4 client's generate()."""
    client = OpenRouterClient(api_key="test-key")
    comp = client.client.chat.completions
    comp.create = AsyncMock(side_effect=list(responses))
    comp.with_raw_response.create = AsyncMock(side_effect=[
        r if isinstance(r, Exception) else FakeRaw(r, retries_taken)
        for r in responses])
    client.client.with_options = MagicMock(return_value=client.client)
    return client


def sent(client):
    """The mock the driver's calls go through."""
    return client.client.chat.completions.with_raw_response.create


def http_error(cls, status):
    req = httpx.Request("POST", "https://openrouter.ai/api/v1/chat/completions")
    return cls("refused", response=httpx.Response(status, request=req), body=None)


# ------------------------------------------------------------------ requests

async def test_cot_request_matches_the_s4_client():
    """§A12.9 must send what OpenRouterClient.generate sent for §A7, plus
    only the usage-accounting flag."""
    messages = ra.cot_messages(CHAIN)
    s4_client = client_with(completion('{"action": "go_to", "location": "x"}'))
    cfg = ModelConfig(name="m", provider="openrouter", model_id="vendor/model",
                      max_tokens=2048, temperature=0.0, seed=42,
                      enable_thinking=False)
    await s4_client.generate(messages, cfg)
    s4_kwargs = s4_client.client.chat.completions.create.call_args.kwargs

    ours = ra.build_params("vendor/model", messages, ra.COT_SETTINGS,
                           s4_client._get_extra_headers())
    assert ours["extra_body"].pop("usage") == {"include": True}
    assert ours == s4_kwargs


def test_think_request_has_the_declared_settings():
    p = ra.build_params("vendor/model", ra.full_messages(CHAIN),
                        ra.THINK_SETTINGS, {})
    assert p["temperature"] == 0.6 and p["top_p"] == 0.95
    assert p["max_tokens"] == 16384 and p["seed"] == 42
    assert p["extra_body"]["reasoning"] == {"enabled": True}
    assert p["extra_body"]["provider"] == {"require_parameters": True}
    assert p["timeout"] == 1800.0
    assert not ra.THINK_SETTINGS.escalate


def test_cot_messages_are_the_run_study_write_suffix_path():
    assert ra.cot_messages(CHAIN) == [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": episode_prompt(CHAIN, "full") + COT_SUFFIX}]


async def test_think_rows_go_through_run_episode_byte_identically():
    seen = {}

    async def fake(messages):
        seen["messages"] = messages
        return ra.CallResult(content='{"action": "go_to", "location": "nowhere"}',
                             reasoning="r", meta={})

    rec = ra._Recorder(fake)
    cfg = ModelConfig(name="m", provider="openrouter", model_id="vendor/model")
    result = await run_episode(rec, cfg, CHAIN, "full")
    assert seen["messages"] == ra.full_messages(CHAIN)
    assert result.outcome == "failure"


# ------------------------------------------------------------------ responses

def test_extract_reads_openrouter_extras():
    res = ra.extract(completion("answer", reasoning="because", cost=0.01,
                                reasoning_tokens=321, provider="P"), True)
    assert res.content == "answer" and res.reasoning == "because"
    assert res.meta["reasoning_tokens"] == 321
    assert res.meta["cost"] == 0.01 and res.meta["provider"] == "P"
    assert res.meta["finish_reason"] == "stop"
    assert ra.reasoning_shown({"meta": res.meta})


def test_inline_think_counts_as_reasoning():
    res = ra.extract(completion('<think>hm</think>{"action": "go_to"}'), True)
    assert res.meta["inline_think"] and ra.reasoning_shown({"meta": res.meta})
    assert not ra.reasoning_shown({"meta": ra.extract(completion("x"), True).meta})


def test_inline_reasoning_is_never_scored():
    """A draft action inside think tags must not be what gets scored."""
    v = CHAIN.venues
    draft = f'{{"action": "go_to", "location": "{v[1]}"}}'
    final = f'{{"action": "go_to", "location": "{v[2]}"}}'
    res = ra.extract(completion(f"<think>maybe {draft}</think>\n{final}"), True)
    assert res.content == "\n" + final and draft in res.reasoning
    prefilled = ra.extract(completion(f"so {draft}</think>{final}"), True)
    assert prefilled.content == final and prefilled.meta["inline_think"]
    assert draft in prefilled.reasoning and prefilled.raw_content.startswith("so")


def test_inline_reasoning_is_left_alone_with_reasoning_off():
    """cot7 parses content exactly as §A7 did."""
    raw = '<think>x</think>{"action": "go_to", "location": "y"}'
    res = ra.extract(completion(raw), False)
    assert res.content == raw and not res.meta["inline_think"]


async def test_unclosed_think_at_the_limit_is_truncated_invalid():
    v = CHAIN.venues
    raw = f'<think>{{"action": "go_to", "location": "{v[2]}"}} but wait'
    res = await ra.call(client_with(completion(raw, finish="length")),
                        "vendor/model", [], ra.THINK_SETTINGS)
    assert res.content == "" and res.meta["truncated"]
    rec = ra._Recorder(lambda m: asyncio.sleep(0, res))
    cfg = ModelConfig(name="m", provider="openrouter", model_id="vendor/model")
    assert (await run_episode(rec, cfg, CHAIN, "full")).outcome == "invalid"


async def test_a_reopened_think_block_is_reasoning_too():
    """A closed block followed by one that never closes: nothing is scored."""
    v = CHAIN.venues
    raw = (f'<think>a</think>\n<think>maybe '
           f'{{"action": "go_to", "location": "{v[2]}"}} hmm')
    res = await ra.call(client_with(completion(raw, finish="length")),
                        "vendor/model", [], ra.THINK_SETTINGS)
    assert res.content.strip() == "" and res.meta["truncated"]
    assert v[2] in res.reasoning


async def test_unclosed_think_without_the_limit_is_retried():
    with pytest.raises(ra.CallError):
        await ra.call(client_with(completion("<think>never closed", finish="stop")),
                      "vendor/model", [], ra.THINK_SETTINGS)


async def test_think_cut_off_is_truncated_invalid_not_an_error():
    client = client_with(completion("", finish="length"))
    res = await ra.call(client, "vendor/model", [], ra.THINK_SETTINGS)
    assert res.meta["truncated"] and res.content == ""
    assert sent(client).await_count == 1
    client.client.with_options.assert_called_once_with(max_retries=0)

    rec = ra._Recorder(lambda m: asyncio.sleep(0, res))
    cfg = ModelConfig(name="m", provider="openrouter", model_id="vendor/model")
    assert (await run_episode(rec, cfg, CHAIN, "full")).outcome == "invalid"


async def test_empty_reply_for_another_reason_raises_for_retry():
    client = client_with(completion("", finish="stop"))
    with pytest.raises(ra.CallError):
        await ra.call(client, "vendor/model", [], ra.THINK_SETTINGS)


async def test_cot_escalates_then_refuses_like_the_s4_client():
    ok = completion('{"action": "go_to", "location": "x"}')
    client = client_with(completion("", finish="length"), ok)
    res = await ra.call(client, "vendor/model", [], ra.COT_SETTINGS)
    assert len(res.meta["attempts"]) == 2 and res.meta["max_tokens_final"] == 4096
    client.client.with_options.assert_not_called()      # S4's client, retries and all

    empty = [completion("", finish="length")] * 3
    with pytest.raises(RuntimeError):
        await ra.call(client_with(*empty), "vendor/model", [], ra.COT_SETTINGS)


# ------------------------------------------------------------------ whole rows

async def test_cot7_row_is_scored_and_checkpointed(tmp_path):
    ep = CHAIN
    answer = f'Thinking...\n{{"action": "go_to", "location": "{ep.venues[-1]}"}}'
    client = client_with(completion(answer, cost=0.003))
    r = await ra.run_model("llama-4-scout", "cot7", [ep], tmp_path, client,
                           (1e-7, 3e-7), ra.Budget(5.0), 1)
    assert r["tally"] == {"failure": 1}           # the true venue never wins a test
    rows = ra.JsonlCheckpoint(tmp_path / "after_review_cot" / "llama-4-scout.jsonl").load()
    (got,) = rows
    assert got["_key"] == f"llama-4-scout|heldout_cot|full_cot|{ep.episode_id}"
    assert got["outcome"] == "failure" and got["raw_response"] == answer
    assert got["meta"]["cost_charged"] == 0.003
    assert got["settings"] == ra.COT_SETTINGS.as_dict()
    assert sent(client).call_args.kwargs["messages"] == ra.cot_messages(ep)

    again = await ra.run_model("llama-4-scout", "cot7", [ep], tmp_path, client,
                               (1e-7, 3e-7), ra.Budget(5.0), 1)
    assert again["tally"] == {"already done": 1}  # resume never repeats a row


async def test_think_row_keeps_reasoning_out_of_the_scored_text(tmp_path):
    ep = CHAIN
    content = '{"action": "go_to", "location": "nowhere"}'
    client = client_with(completion(content, reasoning="long thoughts",
                                    reasoning_tokens=900, cost=0.01))
    await ra.run_model("qwen3.5-9b", "think", [ep], tmp_path, client,
                       (1e-7, 2.5e-7), ra.Budget(5.0), 1)
    (got,) = ra.JsonlCheckpoint(tmp_path / "after_review_think" / "qwen3.5-9b.jsonl").load()
    assert got["condition"] == "full_think" and got["pool"] == "heldout_think"
    assert got["raw_response"] == content and got["reasoning"] == "long thoughts"
    assert got["outcome"] == "failure" and got["meta"]["reasoning_tokens"] == 900
    assert got["model_name"] == "qwen3.5-9b"


async def test_budget_refusal_leaves_no_row(tmp_path):
    client = client_with(completion('{"action": "go_to", "location": "x"}'))
    r = await ra.run_model("kimi-k3", "think", [CHAIN], tmp_path, client,
                           (1e-6, 2e-5), ra.Budget(0.01), 1)
    assert r["tally"] == {"refused by budget": 1}
    assert not (tmp_path / "after_review_think" / "kimi-k3.jsonl").exists() or not \
        ra.JsonlCheckpoint(tmp_path / "after_review_think" / "kimi-k3.jsonl").load()
    sent(client).assert_not_awaited()


# ------------------------------------------------------------------ budget

async def test_budget_never_commits_past_the_cap():
    b = ra.Budget(1.0)
    assert await b.reserve(0.6)
    assert not await b.reserve(0.6)        # 0.6 in flight + 0.6 > 1.0
    await b.settle(0.6, 0.1)
    assert await b.reserve(0.6)            # 0.1 spent + 0.6 <= 1.0
    assert b.refused == 1


def test_worst_case_covers_escalation():
    price = (1e-6, 1e-5)
    assert ra.worst_case(price, ra.COT_SETTINGS) == pytest.approx(
        (3 * 1500e-6 + 2048 * 7 * 1e-5) * 3)             # escalation x client retries
    assert ra.worst_case(price, ra.THINK_SETTINGS) == pytest.approx(
        1500e-6 + 16384 * 1e-5)


def test_price_ceiling_takes_the_dearest_eligible_provider(monkeypatch):
    endpoints = {"data": {"endpoints": [
        {"pricing": {"prompt": "1e-7", "completion": "1e-6"},
         "supported_parameters": sorted(ra.THINK_PARAMS)},
        {"pricing": {"prompt": "2e-7", "completion": "9e-6"},
         "supported_parameters": ["temperature", "max_tokens"]},   # no reasoning
        {"pricing": {"prompt": "3e-7", "completion": "4e-6"},
         "supported_parameters": sorted(ra.THINK_PARAMS)}]}}
    monkeypatch.setattr(ra, "_get", lambda path, key=None: endpoints)
    assert ra.price_ceiling("m", ra.THINK_PARAMS) == (3e-7, 4e-6)
    assert ra.price_ceiling("m", None) == (3e-7, 9e-6)
    with pytest.raises(SystemExit):
        ra.price_ceiling("m", {"something unsupported"})


def test_actual_cost_sums_every_attempt():
    meta = {"attempts": [{"cost": 0.01}, {"cost": 0.02},
                         {"cost": None, "prompt_tokens": 10, "completion_tokens": 20}]}
    assert ra.actual_cost(meta, (0.5, 1.0)) == pytest.approx(25.03)
    assert meta["cost_source"] == "estimated+reported"


async def test_escalation_is_charged_in_full(tmp_path):
    ok = completion('{"action": "go_to", "location": "x"}', cost=0.02)
    client = client_with(completion("", finish="length", cost=0.01), ok)
    budget = ra.Budget(5.0)
    await ra.run_model("llama-4-scout", "cot7", [CHAIN], tmp_path, client,
                       (1e-7, 3e-7), budget, 1, {"commit": "c", "dirty": False})
    (got,) = ra.JsonlCheckpoint(tmp_path / "after_review_cot" / "llama-4-scout.jsonl").load()
    assert got["meta"]["cost_charged"] == pytest.approx(0.03)
    assert budget.spent == pytest.approx(0.03) and budget.reserved == 0


async def test_a_failed_call_is_charged_its_reservation(tmp_path):
    client = client_with(completion("", finish="stop", cost=0.30))
    budget = ra.Budget(5.0)
    price = (1e-6, 2e-5)
    r = await ra.run_model("kimi-k3", "think", [CHAIN], tmp_path, client,
                           price, budget, 1, {"commit": "c", "dirty": False})
    assert r["tally"] == {"error (retry on re-run)": 1}
    assert budget.spent == pytest.approx(ra.worst_case(price, ra.THINK_SETTINGS))
    assert not ra.JsonlCheckpoint(tmp_path / "after_review_think" / "kimi-k3.jsonl").load()


# ------------------------------------------------------------------ guards

def test_cot7_is_exactly_the_unelicited_scored_roster():
    ra.check_roster()
    assert set(ra.COT7_MODELS).isdisjoint(TERSE_MODELS)


def test_no_cot7_model_already_has_full_cot_rows():
    assert ra.existing_cot_models().isdisjoint(ra.COT7_MODELS)
    assert "qwen3-235b" in ra.existing_cot_models()   # the guard sees §A7


def test_plan_refuses_a_model_that_already_ran_cot(monkeypatch):
    monkeypatch.setattr(ra, "COT7_MODELS", ra.COT7_MODELS + ["qwen3-235b"])
    monkeypatch.setitem(ra.CONDITIONS, "cot7",
                        ra.CONDITIONS["cot7"][:4] + (ra.COT7_MODELS,))
    cat = {ra.model_id("qwen3-235b"): {"pricing": {"prompt": "0", "completion": "0"}}}
    with pytest.raises(SystemExit):
        ra.plan_models("cot7", ["qwen3-235b"], cat, ra.RESULTS)


def test_plan_rejects_undeclared_models():
    with pytest.raises(SystemExit):
        ra.plan_models("think", ["llama-3.1-8b"], {}, ra.RESULTS)


def test_think_needs_a_passed_check(tmp_path):
    name = "qwen3.5-9b"
    mid = ra.model_id(name)
    cat = {mid: {"pricing": {"prompt": "1e-7", "completion": "2e-7"},
                 "supported_parameters": ["reasoning"]}}
    runnable, blocked = ra.plan_models("think", [name], cat, tmp_path)
    assert not runnable and "check" in blocked[0][1]

    cp = ra.JsonlCheckpoint(tmp_path / "after_review_dev" / f"{name}.jsonl")
    for i in range(ra.CHECK_EPISODES):
        cp.append(f"k{i}", {"meta": {"reasoning_tokens": 0, "reasoning_chars": 0}})
    cp.close()
    assert ra.check_status(tmp_path)[name] == "reasoning not honoured"

    cp.append("k9", {"meta": {"reasoning_tokens": 12}})
    cp.close()
    runnable, _ = ra.plan_models("think", [name], cat, tmp_path)
    assert [n for n, _ in runnable] == [name]


def test_models_run_cheapest_first(tmp_path):
    cat = {}
    for name, out in (("deepseek-v3.2", "9e-6"), ("gemma-4-31b", "1e-6"),
                      ("kimi-k3", "5e-6")):
        cat[ra.model_id(name)] = {"pricing": {"prompt": "0", "completion": out}}
    runnable, _ = ra.plan_models("cot7", ["deepseek-v3.2", "gemma-4-31b",
                                          "kimi-k3"], cat, tmp_path)
    assert [n for n, _ in runnable] == ["gemma-4-31b", "kimi-k3", "deepseek-v3.2"]


def test_check_uses_dev_episodes_only():
    """The dev pool reuses some held-out ids with different stories, so the
    property that matters is the text: no check prompt is a held-out prompt."""
    eps = ra.episodes_for("check", None)
    held_prompts = {episode_prompt(e, "full") for e in HELD}
    assert len(eps) == ra.CHECK_EPISODES
    assert all(e.family is Family.INTERCEPT and not e.is_control for e in eps)
    assert not held_prompts & {episode_prompt(e, "full") for e in eps}
    assert len(ra.episodes_for("think", None)) == 52


# ------------------------------------------------------------------ analysis helpers

def row(eid, outcome, model="m", pool="heldout", condition="full", action=None):
    return {"episode_id": eid, "outcome": outcome, "model_name": model,
            "pool": pool, "condition": condition, "action": action}


def test_paired_drops_invalid_pairs_only_when_scorable():
    a = [row("e1", "success"), row("e2", "success"), row("e3", "invalid")]
    b = [row("e1", "failure"), row("e2", "invalid"), row("e3", "success")]
    e2e = an.paired(a, b, scorable_only=False)
    cor = an.paired(a, b, scorable_only=True)
    assert (e2e["n"], e2e["b"], e2e["c"]) == (3, 2, 1)
    assert (cor["n"], cor["b"], cor["c"]) == (1, 1, 0)


def test_location_parser_reads_every_quoting():
    for loc in ("walled garden", "Petri's location", 'the "blue" court'):
        assert an.location_of(Action(kind="go_to", location=loc).render()) == loc
    assert an.location_of(Action(kind="hand_object", obj="x", source="y").render()) is None


def test_submitted_classifier_misses_double_quoted_arguments():
    ep = CHAIN
    act = Action(kind="go_to", location=ep.venues[-1] + "'s door").render()
    assert an.classify_submitted(act, ep) == "unparseable"
    true = Action(kind="go_to", location=ep.venues[-1]).render()
    assert an.classify_submitted(true, ep) == an.classify_corrected(true, ep) == "true venue"


def test_twins_pair_by_content_pack():
    pairs = an.twin_pairs()
    assert len(pairs) == 12
    for t, w in pairs:
        assert (t.believer, t.obj) == (w.believer, w.obj)
        assert not t.is_control and w.is_control
    ids = {t.episode_id: w.episode_id for t, w in pairs}
    assert ids["EP_HAND_FBX_06"] == "EP_HAND_TBX_12"


def test_handed_object_reads_any_quoting():
    act = Action(kind="hand_object", obj="Noor's logbook", source="bag").render()
    assert an.handed_object(act) == "Noor's logbook"


def test_bootstrap_is_deterministic_and_brackets_the_estimate():
    chains = [e for e in HELD if e.family is Family.INTERCEPT and not e.is_control]
    rows = [row(e.episode_id, "success" if i % 3 else "failure")
            for i, e in enumerate(chains)]
    one = an.cluster_bootstrap(rows, an.structure_of, "s", b=500)
    two = an.cluster_bootstrap(rows, an.structure_of, "s", b=500)
    assert one == two and one[2] == 31
    k = sum(r["outcome"] == "success" for r in rows)
    assert one[0] <= k / len(rows) <= one[1]
    perfect = an.cluster_bootstrap([row(e.episode_id, "success") for e in chains],
                                   an.setting_of, "s", b=200)
    assert perfect[:2] == (1.0, 1.0) and perfect[2] == 12


def test_region_from_bounds_agrees_with_the_registered_rule():
    for n in (12, 45, 52):
        for k in range(n + 1):
            assert an.region_from_bounds(*an.wilson(k, n)) == an.short_region(k, n)


def test_cross_served_models_are_the_local_default_rows():
    from scripts.run_study import LOCAL_MODELS
    local_think = set(LOCAL_MODELS) & set(ra.THINK_MODELS)
    assert local_think == an.CROSS_SERVED


def test_think_models_have_openrouter_ids():
    for name in ra.THINK_MODELS + ra.COT7_MODELS:
        assert "/" in ra.model_id(name)


def test_settings_are_recorded_with_every_row():
    d = ra.THINK_SETTINGS.as_dict()
    assert d == {"temperature": 0.6, "top_p": 0.95, "max_tokens": 16384,
                 "seed": 42, "reasoning_on": True, "escalate": False,
                 "timeout": 1800.0, "sdk_retries": 0, "require_parameters": True}
    assert ra.COT_SETTINGS.as_dict()["sdk_retries"] == 2


async def test_rate_limits_are_retried_and_never_charged(tmp_path, monkeypatch):
    monkeypatch.setattr(ra, "RATE_LIMIT_DELAYS", (0.0, 0.0))
    ok = completion('{"action": "go_to", "location": "x"}', cost=0.01)
    client = client_with(http_error(openai.RateLimitError, 429), ok)
    budget = ra.Budget(5.0)
    r = await ra.run_model("qwen3.5-9b", "think", [CHAIN], tmp_path, client,
                           (1e-7, 2.5e-7), budget, 1, {"commit": "c", "dirty": False})
    assert r["tally"] == {"failure": 1} and budget.spent == pytest.approx(0.01)


async def test_a_refusal_is_not_charged(tmp_path, monkeypatch):
    monkeypatch.setattr(ra, "RATE_LIMIT_DELAYS", ())
    client = client_with(http_error(openai.RateLimitError, 429))
    budget = ra.Budget(5.0)
    r = await ra.run_model("kimi-k3", "think", [CHAIN], tmp_path, client,
                           (1e-6, 2e-5), budget, 1, {"commit": "c", "dirty": False})
    assert r["tally"] == {"refused by provider (retry on re-run)": 1}
    assert budget.spent == 0 and budget.reserved == 0


async def test_a_server_error_is_charged_its_reservation(tmp_path):
    client = client_with(http_error(openai.InternalServerError, 502))
    budget, price = ra.Budget(5.0), (1e-6, 2e-5)
    await ra.run_model("kimi-k3", "think", [CHAIN], tmp_path, client, price,
                       budget, 1, {"commit": "c", "dirty": False})
    assert budget.spent == pytest.approx(ra.worst_case(price, ra.THINK_SETTINGS))


async def test_a_silent_client_retry_is_charged(tmp_path):
    ok = completion('{"action": "go_to", "location": "x"}', cost=0.02)
    client = client_with(ok, retries_taken=1)
    price = (1e-6, 3e-6)
    await ra.run_model("llama-4-scout", "cot7", [CHAIN], tmp_path, client,
                       price, ra.Budget(5.0), 1, {"commit": "c", "dirty": False})
    (got,) = ra.JsonlCheckpoint(tmp_path / "after_review_cot" / "llama-4-scout.jsonl").load()
    assert got["meta"]["cost_charged"] == pytest.approx(
        0.02 + 1500 * 1e-6 + 2048 * 3e-6)


def test_the_lock_lives_in_the_results_root(tmp_path):
    held = ra.acquire_run_lock(tmp_path)
    assert (tmp_path / ra.LOCK_NAME).exists()
    held.close()


def test_untracked_files_make_the_tree_dirty(monkeypatch):
    calls = []

    def fake_run(args, **kw):
        calls.append(args)
        out = "?? scripts/new.py" if "status" in args else "abc123"
        return SimpleNamespace(stdout=out)
    monkeypatch.setattr(ra.subprocess, "run", fake_run)
    assert ra.provenance() == {"commit": "abc123", "dirty": True}
    assert any("--untracked-files=all" in a for a in calls)


async def test_resume_refuses_changed_settings(tmp_path):
    cp = ra.JsonlCheckpoint(tmp_path / "after_review_think" / "qwen3.5-9b.jsonl")
    cp.append("old", {"settings": ra.THINK_SETTINGS.as_dict() | {"temperature": 0.0}})
    cp.close()
    with pytest.raises(SystemExit):
        await ra.run_model("qwen3.5-9b", "think", [CHAIN], tmp_path,
                           client_with(), (1e-7, 2e-7), ra.Budget(1.0), 1)


def test_duplicate_models_are_planned_once(tmp_path):
    mid = ra.model_id("gemma-4-31b")
    cat = {mid: {"pricing": {"prompt": "0", "completion": "1e-6"}}}
    runnable, _ = ra.plan_models("cot7", ["gemma-4-31b", "gemma-4-31b"], cat, tmp_path)
    assert [n for n, _ in runnable] == ["gemma-4-31b"]


def test_only_one_run_at_a_time(tmp_path):
    held = ra.acquire_run_lock(tmp_path)
    with pytest.raises(SystemExit):
        ra.acquire_run_lock(tmp_path)
    held.close()
    ra.acquire_run_lock(tmp_path).close()


async def test_limit_refuses_to_write_held_out_rows_into_the_study(monkeypatch):
    monkeypatch.setattr("sys.argv", ["run_after_review.py", "--condition", "think",
                                     "--limit", "1"])
    with pytest.raises(SystemExit, match="--limit"):
        await ra.main()


def test_rows_record_the_request_without_the_text():
    p = ra.build_params("vendor/model", ra.full_messages(CHAIN),
                        ra.THINK_SETTINGS, {"X-Title": "t"})
    rec = ra.request_record(p)
    assert "messages" not in rec and "extra_headers" not in rec
    assert rec["extra_body"]["provider"] == {"require_parameters": True}
