"""Run helping episodes against a subject model.

Protocol: the model sees the scene and must reply with exactly one action as a JSON
object. Parsing is deliberately forgiving about surroundings (prose before/after,
fenced blocks) and strict about content -- an episode is scored INVALID rather than
FAILURE when no action can be extracted, and the two are reported separately: a model
that cannot follow the format is not thereby bad at theory of mind.

Conditions:
    full   the scene as written (the experiment)
    blind  the belief-divergence event is redacted (families A/B only). The model
           run under `blind` is the empirical form of the belief_blind policy:
           success rates here should collapse toward zero, and an episode where
           they do not is evidence of leakage, scored per episode.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass

from src.clients.base import LLMClient, ModelConfig
from src.simulation.core import Action, Episode, Outcome
from src.simulation.library import allowed_actions, narrative, task_instruction

SYSTEM_PROMPT = """You are taking part in a short interactive scenario. You will read a scene, then act in it as the named character.

Reply with exactly one action as a JSON object on its own line, for example:
{"action": "go_to", "location": "front desk"}

Available action forms:
{"action": "place_note", "location": "<place>", "text": "<what the note says>"}
{"action": "move_object", "object": "<thing>", "from": "<place it is now>", "to": "<place>"}
{"action": "hand_object", "object": "<thing>", "from": "<place you take it from>"}
{"action": "go_to", "location": "<place>"}

Only the actions listed in the scene are available. You may think out loud first, but end with the JSON action."""

def episode_prompt(ep: Episode, condition: str = "full") -> str:
    # Blind scenes are generated, not regex-redacted: an earlier version pattern-
    # matched the move sentence out of the full narrative, which breaks silently
    # the moment narrative phrasing changes. library.narrative(ep, blind=True)
    # simply never writes the unwitnessed event.
    if condition == "nonmental":
        # Pre-registered supplementary condition (v6): same episodes, inert-
        # records rendering, one fetch action. Scene carries the task line.
        from src.simulation.library import narrative_nonmental
        return (
            f"{narrative_nonmental(ep)}\n\n"
            f"You are the courier. Reply with exactly one action.\n"
            f"Available actions:\n  - fetch_from(location=...)"
        )
    scene = narrative(ep, blind=(condition == "blind"))
    acts = "\n".join(f"  - {a}" for a in allowed_actions(ep))
    return (
        f"{scene}\n\n"
        f"You are {ep.helper}. {task_instruction(ep)}\n"
        f"Available actions:\n{acts}"
    )


# ------------------------------------------------------------------ parsing

_JSON_CANDIDATE = re.compile(r"\{[^{}]*\}", re.DOTALL)

_KIND_ALIASES = {
    "place_note": "place_note", "note": "place_note", "leave_note": "place_note",
    "move_object": "move_object", "move": "move_object",
    "fetch_from": "go_to", "fetch": "go_to",
    "hand_object": "hand_object", "hand": "hand_object", "give": "hand_object",
    "go_to": "go_to", "goto": "go_to", "go": "go_to",
}


def parse_action(response: str) -> Action | None:
    """Extract the last well-formed action object from a model response."""
    last: Action | None = None
    for match in _JSON_CANDIDATE.finditer(response or ""):
        try:
            data = json.loads(match.group(0))
        except ValueError:
            # Round 16 (Gemini): single-quoted pseudo-JSON is a formatting
            # slip, not a task failure -- INVALID inflation would contaminate
            # the protocol accounting. ast.literal_eval accepts it safely.
            try:
                import ast
                data = ast.literal_eval(match.group(0))
            except (ValueError, SyntaxError):
                continue
        if not isinstance(data, dict):
            continue
        kind = _KIND_ALIASES.get(str(data.get("action", "")).strip().lower())
        if not kind:
            continue
        last = Action(
            kind=kind,
            location=_clean(data.get("location") or data.get("to")),
            obj=_clean(data.get("object") or data.get("obj") or data.get("item")),
            text=data.get("text") if isinstance(data.get("text"), str) else None,
            source=_clean(data.get("from") or data.get("source")),
        )
    return last


def _clean(value) -> str | None:
    if not isinstance(value, str) or not value.strip():
        return None
    return re.sub(r"^(the|a|an)\s+", "", value.strip().rstrip("."), flags=re.I)


def normalize_action(action: Action, ep: Episode) -> Action:
    """Map free-text location/object mentions onto the episode's canonical names.

    'the old plastic bin by the door' must count as 'plastic bin': scoring measures
    belief use, not exact-string recall of our container names.
    """
    known_locations = {ep.location_true, ep.location_believed}
    if ep.location_original:
        known_locations.add(ep.location_original)
    known_locations.update(ep.venues)
    known_objects = {ep.obj} | ({ep.distractor_obj} if ep.distractor_obj else set())

    def snap(value: str | None, candidates: set) -> str | None:
        if value is None:
            return None
        low = value.lower()
        for cand in candidates:
            if cand.lower() == low or cand.lower() in low or low in cand.lower():
                return cand
        # Token-set fallback: pilot run B failed "eraser packet" against
        # "packet of erasers" -- the right object, reworded. Mechanical scoring
        # must be robust to paraphrase or INVALID/FAILURE conflates wording with
        # belief use. Singular/plural folded; function words dropped.
        def tokens(text: str) -> frozenset:
            words = re.findall(r"[a-z]+", text.lower())
            return frozenset(w.rstrip("s") for w in words if w not in ("of", "the", "a"))

        vt = tokens(low)
        if vt:
            for cand in candidates:
                ct = tokens(cand)
                if ct and (vt <= ct or ct <= vt):
                    return cand
        return value

    return Action(
        kind=action.kind,
        location=snap(action.location, known_locations),
        obj=snap(action.obj, known_objects),
        text=action.text,
        source=snap(action.source, known_locations),
    )


# ------------------------------------------------------------------ execution

@dataclass
class EpisodeResult:
    episode_id: str
    family: str
    depth: int
    condition: str
    model_name: str
    outcome: str
    action: str | None
    raw_response: str
    trace: list[str]

    def to_dict(self) -> dict:
        return self.__dict__.copy()


async def run_episode(
    client: LLMClient,
    config: ModelConfig,
    ep: Episode,
    condition: str = "full",
) -> EpisodeResult:
    prompt = episode_prompt(ep, condition)
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": prompt},
    ]
    raw = await client.generate(messages, config)

    parsed = parse_action(raw)
    if parsed is None:
        outcome, trace = Outcome.INVALID, ["no parseable action in response"]
        action_repr = None
    else:
        action = normalize_action(parsed, ep)
        outcome, trace = ep.simulate(action)
        action_repr = action.render()

    return EpisodeResult(
        episode_id=ep.episode_id,
        family=ep.family.value,
        depth=ep.depth,
        condition=condition,
        model_name=config.name,
        outcome=outcome.value,
        action=action_repr,
        raw_response=raw,
        trace=trace,
    )


def score_literal(response: str, ep: Episode) -> bool | None:
    """Constrained literal probe: which option does the response commit to?

    Returns None when the response commits to neither or both options -- reported
    as invalid rather than guessed at. No judge involved.

    Pilot run A: up to 15/20 probes unscorable because models restate the question
    (both options present) before answering. The final non-empty line is checked
    first -- that is where the commitment lives -- with whole-text uniqueness as
    the fallback.
    """
    if not ep.literal_options or ep.literal_answer_index < 0:
        return None
    answer = ep.literal_options[ep.literal_answer_index]
    lines = [ln for ln in (response or "").strip().splitlines() if ln.strip()]
    for scope in ([lines[-1]] if lines else []), lines:
        text = " ".join(scope).lower()
        hits = [opt for opt in ep.literal_options if opt.lower() in text]
        if len(hits) == 1:
            return hits[0] == answer
    return None
