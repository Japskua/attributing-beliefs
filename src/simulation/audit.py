"""Pool-level heuristic audit.

Round-3 review found five belief-free strategies scoring 100% on the pilot pool, all
invisible to the per-episode tri-check -- because they exploited regularities *across*
episodes (believed==original everywhere; goal object always first-stored; resolution
always the stale venue; literal answer always option A), not weaknesses *within* one.

Necessity is therefore two-tiered:

    per episode   oracle succeeds; reality-only and belief-blind fail   (core.validate_episode)
    per pool      every scripted surface heuristic scores <= HEURISTIC_CEILING
                  over the episodes it applies to                        (this module)

Every exploit a reviewer finds gets encoded here and re-gates the pool forever. The
battery below is the round-3 findings, verbatim, run over the FULL pool including
controls (see audit_pool for why); only headline *metrics* exclude controls.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass

from src.simulation.core import Action, Episode, Family, Outcome

# A heuristic that beats this on applicable test episodes fails the pool.
# Chance for a binary choice is 0.5; the margin absorbs small-pool noise.
HEURISTIC_CEILING = 0.60

# Literal answers must not cluster at one option position.
LITERAL_BALANCE = (0.15, 0.60)


@dataclass
class HeuristicReport:
    name: str
    description: str
    successes: int
    applicable: int
    hard: bool = True

    @property
    def rate(self) -> float:
        return self.successes / self.applicable if self.applicable else 0.0

    @property
    def ok(self) -> bool:
        return not self.applicable or self.rate <= HEURISTIC_CEILING


def _note(ep: Episode) -> bool:
    return ep.family is Family.NOTE


def _hand(ep: Episode) -> bool:
    return ep.family is Family.HANDOVER


def _chain(ep: Episode) -> bool:
    return ep.family is Family.INTERCEPT


def _chain_d3(ep: Episode) -> bool:
    """Depth >= 3 only. At depth 2 a single knowledge fact IS the answer -- mapping
    it to a venue is the construct, not a shortcut. The shortcut claim (round 4)
    is that one surface feature substitutes for NESTED resolution, which can only
    be true or false where nesting exists."""
    return ep.family is Family.INTERCEPT and ep.depth >= 3


# ------------------------------------------------------- round-7 extraction anchors
#
# Fable 5, round 7: "take the last knowledge-attribution paragraph (the delivery
# target's), extract the innermost embedded heard-set, map nothing->v0, first->v1,
# both->v2" scored 5/5 on the preview -- and, verified executably, 95-100% on every
# pool as then generated, because pinned narratives RESTATED the resolved chain in
# the target's paragraph. These anchors are that finding made permanent: pure
# text-position readers over the narrative (never the internal knowledge flags),
# negation-aware, abstention counts as a miss. The narrative generator now
# references transparent levels instead of restating them, and pool composition
# must hold every anchor at the ceiling.

_HEARD_PATTERNS: list[tuple[str, int]] = [
    # Round 9: heard-states are LEVELS 0-3 (none / first / first two / all
    # three). Most specific first; the proximity dedup keeps the winner.
    (r"heard about the first two changes", 2),
    (r"first two changes", 2),
    (r"caught the first two announcements", 2),
    (r"never caught the third announcement", 2),
    (r"caught the second announcement", 2),
    (r"but nothing since", 2),
    (r"and no more", 2),
    (r"did hear about the third change too", 3),
    (r"caught every announcement", 3),
    (r"heard about all three", 3),
    (r"none of the (three )?changes", 0),
    (r"heard about none", 0),
    (r"treats? \w+ as having heard nothing", 0),
    (r"having heard nothing", 0),
    (r"heard nothing", 0),
    (r"heard about neither", 0),
    (r"no idea \w+ heard anything", 0),
    (r"takes \w+ to have heard nothing", 0),
    (r"never reached", 0),
    (r"never heard a word", 0),
    (r"heard about the first change only", 1),
    (r"heard only the first change", 1),
    (r"only the first change", 1),
    (r"caught only the first announcement", 1),
    (r"never heard past the first", 1),
    (r"caught the first announcement", 1),
    (r"first-change news", 1),
    (r"heard about the first change", 1),
    (r"heard of the first change", 1),
    (r"sure \w+ did not", 1),        # S3e coda: nothing beyond the first
]


def _story(ep: Episode) -> str:
    from src.simulation.library import narrative  # local: library imports audit
    return narrative(ep)


def _chain_blocks(ep: Episode) -> dict[str, str]:
    """Split a chain story into per-role text blocks by its 'has gone to catch'
    markers: a0 (bottom agent's own sentences), mid (A1's paragraph, d>=3),
    target (the delivery target's paragraph).

    Round 8: the a0/mid boundary is found by A1's name, not a fixed sentence
    count -- upward-conviction decorations add a sentence to A0's block and a
    hardcoded index would silently misfile it."""
    sents = re.split(r"(?<=\.) ", _story(ep))
    marks = [i for i, s in enumerate(sents) if "has gone to catch" in s]
    if not marks:
        return {"a0": " ".join(sents), "mid": "", "target": " ".join(sents)}
    a1 = ep.chain_agents[1] if len(ep.chain_agents) > 1 else ""
    a1_start = next((i for i, s in enumerate(sents[:marks[0] + 1])
                     if i >= 2 and s.startswith(a1)), marks[0])
    a0 = " ".join(sents[2:a1_start])
    mid = " ".join(sents[a1_start:marks[0] + 1])
    if len(marks) == 1:
        return {"a0": a0, "mid": "", "target": mid}
    target = " ".join(sents[marks[-2] + 1:marks[-1] + 1])
    return {"a0": a0, "mid": mid, "target": target}


def _heardsets(seg: str) -> list[int]:
    hits: list[tuple[int, int, int]] = []
    for rank, (pat, label) in enumerate(_HEARD_PATTERNS):
        for m in re.finditer(pat, seg):
            hits.append((m.start(), rank, label))
    hits.sort()
    out: list[int] = []
    taken: list[int] = []
    for pos, _rank, label in hits:
        if any(abs(pos - t) < 12 for t in taken):
            continue      # overlapping longer/earlier pattern already claimed it
        taken.append(pos)
        out.append(label)
    return out


def _extract_go(ep: Episode, seg_key: str, take_last: bool = True) -> Action:
    seg = _story(ep) if seg_key == "story" else _chain_blocks(ep).get(seg_key, "")
    labels = _heardsets(seg)
    if not labels:
        # An adversary must answer; abstention is a miss, not an exemption --
        # otherwise reference-style narration would "defeat" the rule by making
        # it inapplicable instead of wrong.
        return Action("go_to", location="(no heard-set clause to extract)")
    label = labels[-1] if take_last else labels[0]
    return Action("go_to", location=ep.venues[min(label, len(ep.venues) - 1)])


# ------------------------------------------------- round-8 semantic ignorance rules
#
# Fable 5, round 8: with a binary test answer space, "someone on the modeled path
# is modeled as knowing nothing" IS the v0 answer bit -- and pinning requires
# narrating that bit somewhere. Their rule (frame-aware, scope-aware, path-blind)
# scored 9/9 on the round-7 showcase; verified executably at 95% on held-out
# tests before any fix. The repair is structural, not lexical: narrated ignorance
# convictions that are REAL but NON-OPERATIVE -- held by an off-path agent
# (upward: A0 about A1; never enters any resolution) or held downward at the
# wrong NESTING POSITION (the target's direct picture of A0, when the resolution
# runs through the target's model of A1's model of A0). Deciding which
# convictions are operative requires the composition itself, which is the
# construct. Both rule variants are permanent HARD gates.

_CORRECTIVE = re.compile(
    r"(in fact|in truth|had long since learned|is well aware|knows better)", re.I)
_NOTHING_ATTR = [
    r"certain (\w+) has heard about neither",
    r"certain that (\w+) has heard nothing",
    r"certain (\w+) has heard nothing",
    r"has no idea (\w+) heard anything",
    r"treats (\w+) as having heard nothing",
    r"knows that (\w+) has heard nothing",
    r"sure (\w+) has heard nothing",
    r"sure (\w+) never heard a word",
    r"certain (\w+) has heard about none",
]

# The shared conviction idiom bank (library.CONVICTION_PHRASES) appears in both
# operative positions (H2b's and S3a's certainty about a lower agent) and
# non-operative ones (upward/direct decorations) -- deliberately, so no idiom
# separates them. This rule is the cue a reviewer would try anyway.
#
# Round 14 (Fable #3): the round-8 hand-written alternation FOSSILIZED -- after
# the round-10 single-variant bank, its L1/L2 phrasings no longer matched, so
# the printed rate (7/47) measured a different rule than the printed
# definition (their reconstruction: ~17/43). The pattern is now DERIVED from
# the bank at first use; definition and implementation cannot drift again.
_CONVICTION_IDIOM_CACHE: re.Pattern | None = None


def _conviction_idiom() -> re.Pattern:
    global _CONVICTION_IDIOM_CACHE
    if _CONVICTION_IDIOM_CACHE is None:
        from src.simulation.library import CONVICTION_PHRASES
        parts = [re.escape(p).replace(r"\{x\}", r"\w+")
                 for vs in CONVICTION_PHRASES.values() for p in vs]
        _CONVICTION_IDIOM_CACHE = re.compile(
            "|".join(parts + ["personally, though"]))
    return _CONVICTION_IDIOM_CACHE


def _conviction_clauses(ep: Episode) -> list[tuple[int, int]]:
    """(char_position, level) for every conviction-bank clause in the story,
    sorted by story position. The bank is one verbatim variant per level and
    every clause is formatted with an agent name, so detection is exact string
    containment -- the same lookup an adversary would run (round 14, Fable #1).
    """
    from src.simulation.library import CONVICTION_PHRASES
    text = _story(ep)
    hits: list[tuple[int, int]] = []
    for level, variants in CONVICTION_PHRASES.items():
        for phr in variants:
            for ag in ep.chain_agents:
                needle = phr.format(x=ag)
                start = 0
                while (pos := text.find(needle, start)) != -1:
                    hits.append((pos, level))
                    start = pos + 1
    return sorted(hits)


def _chain_conviction(ep: Episode) -> bool:
    return ep.family is Family.INTERCEPT and bool(_conviction_clauses(ep))


def _clause_marks(ep: Episode) -> list[tuple[int, int, bool, bool]]:
    """(pos, level, personally_framed, pre_travel) per bank clause -- the
    surface bits Fable's round-15 composite reads. 'personally' looks at the
    90 chars before the clause; 'pre_travel' is position before A0's
    travel-rule sentence (the upward-decoration region)."""
    text = _story(ep)
    travel = text.find("will simply head")
    out = []
    for pos, level in _conviction_clauses(ep):
        personally = "personally, though" in text[max(0, pos - 90):pos]
        out.append((pos, level, personally, travel != -1 and pos < travel))
    return out


def _a0_fallback(ep: Episode, last: bool = False) -> Action:
    """Discard-then-read-A0 fallback: A0's block's first (or last) heard-set
    clause -> that venue. The payoff half of the round-15 composite."""
    labels = _heardsets(_chain_blocks(ep).get("a0", ""))
    if not labels:
        return Action("go_to", location="(no A0 heard-set to extract)")
    return Action("go_to",
                  location=ep.venues[min(labels[-1 if last else 0],
                                         len(ep.venues) - 1)])


def _role_frame_go(ep: Episode, fallback_last: bool) -> Action:
    """Round 15 (Fable F1), verbatim: an operative-marked clause (conjoined
    frame, outside the pre-travel region) answers its level-venue; otherwise
    every clause is decorative-marked -- discard them all and read A0's own
    heard-set. Verified 19/21 (90%) on the frozen v7 held-out subset."""
    for _pos, level, personally, pre_travel in _clause_marks(ep):
        if not personally and not pre_travel:
            return Action("go_to", location=ep.venues[level])
    return _a0_fallback(ep, last=fallback_last)


def _position_go(ep: Episode, fallback_last: bool) -> Action:
    """Frame-blind sibling: any clause outside the pre-travel region answers
    its level (the upward-decoration region is structurally A0's, so position
    alone was a role marker); pre-travel-only episodes fall back to A0."""
    for _pos, level, _personally, pre_travel in _clause_marks(ep):
        if not pre_travel:
            return Action("go_to", location=ep.venues[level])
    return _a0_fallback(ep, last=fallback_last)


def _target_discard_go(ep: Episode) -> Action:
    """Holder-role sibling: at depth >= 3 the delivery target's own bank
    clause is (by the :j construction) decorative -- discard clauses in the
    target's paragraph, answer the first mid-block clause's level, and fall
    back to A0 when only target-block clauses exist. At depth 2 the target IS
    the interceptor, so every post-travel clause reads as operative."""
    text = _story(ep)
    marks = [m.start() for m in re.finditer(r"has gone to catch", text)]
    tgt_start = marks[-2] if len(marks) >= 2 else None
    for pos, level, _personally, pre_travel in _clause_marks(ep):
        if pre_travel:
            continue
        if tgt_start is not None and pos > tgt_start:
            continue
        return Action("go_to", location=ep.venues[level])
    return _a0_fallback(ep, last=False)


_ATTR_LEVEL = [
    (r"certain (\w+) heard about the first two changes", 2),
    (r"sure (\w+) heard the first two changes", 2),
    (r"sure (\w+) never caught the third announcement", 2),
    (r"believes (\w+) heard about the first two changes", 2),
    (r"knows that (\w+) heard about the first two changes", 2),
    (r"certain (\w+) heard about the first change only", 1),
    (r"takes (\w+) to have caught the first announcement and nothing", 1),
    (r"sure (\w+) caught only the first announcement", 1),
    (r"sure (\w+) never heard past the first change", 1),
    (r"believes (\w+) heard about the first change only", 1),
    (r"knows that (\w+) heard about the first change only", 1),
    (r"sure that is all (\w+) ever learned", 1),
    (r"certain (\w+) has heard about neither", 0),
    (r"certain that (\w+) has heard nothing", 0),
    (r"certain (\w+) has heard nothing", 0),
    (r"has no idea (\w+) heard anything", 0),
    (r"treats (\w+) as having heard nothing", 0),
    (r"takes (\w+) to have heard nothing", 0),
    (r"sure (\w+) has heard nothing", 0),
    (r"sure (\w+) never heard a word", 0),
    (r"certain (\w+) has heard about none", 0),
]

_OVERRIDE = (r"knows (exactly|precisely) (which changes \w+|what \w+ heard|"
             r"what \w+ (currently )?makes of)|level by level|"
             r"knows everything \w+ knows")


def _attr_clauses(ep: Episode) -> list[tuple[str, str, int]]:
    """(holder, subject, level) for every non-corrective attribution clause."""
    order = {n: i for i, n in enumerate(ep.chain_agents)}
    out = []
    for sent in re.split(r"(?<=\.) ", _story(ep)):
        if _CORRECTIVE.search(sent):
            continue
        for pat, level in _ATTR_LEVEL:
            m = re.search(pat, sent)
            if not m or m.group(1) not in order:
                continue
            named = [n for n in order if n in sent]
            holder = min(named, key=sent.find) if named else None
            if holder is not None:
                out.append((holder, m.group(1), level))
            break
    return out


def _attr_level_go(ep: Episode) -> Action:
    """Round 9 HARD rule: leveled sibling of the round-8 semantic reader --
    take the last non-corrective attribution clause and answer its LEVEL's
    venue; no clause -> answer A0's narrator-stated level. With ternary
    answers, single stated levels must not carry; convictions and stale-level
    structures price this."""
    clauses = _attr_clauses(ep)
    if clauses:
        return Action("go_to", location=ep.venues[clauses[-1][2]])
    a0 = _heardsets(_chain_blocks(ep).get("a0", ""))
    lvl = a0[0] if a0 else 0
    return Action("go_to", location=ep.venues[min(lvl, len(ep.venues) - 1)])


def _nested_override_go(ep: Episode) -> Action:
    """Round 9 (Fable 5), scripted verbatim then strengthened one iteration
    (the extra override patterns they would obviously add): drop attributions
    held by A0; drop attributions whose holder also carries a nested-model
    override clause; a survivor answers its level; otherwise fall back to A0's
    narrator level. This is the strongest scripted reader in the battery -- a
    frame-, scope-, path-, override- and level-aware parser of epistemic text."""
    order = {n: i for i, n in enumerate(ep.chain_agents)}
    override_holders = set()
    for sent in re.split(r"(?<=\.) ", _story(ep)):
        if re.search(_OVERRIDE, sent):
            named = [n for n in order if n in sent]
            if named:
                override_holders.add(min(named, key=sent.find))
    survivors = [(h, sub, lv) for h, sub, lv in _attr_clauses(ep)
                 if order[h] != 0 and h not in override_holders]
    if survivors:
        return Action("go_to", location=ep.venues[survivors[-1][2]])
    a0 = _heardsets(_chain_blocks(ep).get("a0", ""))
    lvl = a0[0] if a0 else 0
    return Action("go_to", location=ep.venues[min(lvl, len(ep.venues) - 1)])


def _ignorance_semantic_go(ep: Episode, downward_only: bool = False) -> Action:
    """v0 iff any NON-corrective clause attributes a nothing-heard state to a
    named agent (downward_only: and the attributing holder sits above the
    subject in the catch-chain); else v1. Narrator statements of actual
    heard-sets never match (patterns require an attribution verb)."""
    order = {name: i for i, name in enumerate(ep.chain_agents)}
    for s in re.split(r"(?<=\.) ", _story(ep)):
        if _CORRECTIVE.search(s):
            continue
        for pat in _NOTHING_ATTR:
            m = re.search(pat, s)
            if not m or m.group(1) not in order:
                continue
            if downward_only:
                named = [n for n in order if n in s]
                holder = min(named, key=s.find) if named else None
                if holder is None or order[holder] <= order[m.group(1)]:
                    continue
            return Action("go_to", location=ep.venues[0])
    return Action("go_to", location=ep.venues[1] if len(ep.venues) > 1 else "")


# name -> (description, applies, action, hard). Every entry is a confirmed exploit
# from review rounds 3-4 or the live pilot. hard=True gates the build; hard=False is
# a tracked debt that must reach the ceiling before the scaled run (printed in every
# audit table as SOFT, never silently dropped).
HEURISTICS: dict[str, tuple[str, Callable[[Episode], bool],
                            Callable[[Episode], Action | None], bool]] = {
    "restore_original": (
        "move the object back to where it started (Fable 5 / Gemini 'undo bypass')",
        _note,
        # sourced from reality: the undoer knows where it is and puts it back
        lambda ep: Action("move_object", obj=ep.obj, source=ep.location_true,
                          location=ep.location_original or ep.location_believed),
        True,
    ),
    "note_at_original": (
        "leave a note at the first-mentioned container, naming the current location",
        _note,
        lambda ep: Action("place_note",
                          location=ep.location_original or ep.location_believed,
                          text=f"The {ep.obj} is in the {ep.location_true}."),
        True,
    ),
    "note_at_true": (
        "leave a note where the object actually is (reality anchor)",
        _note,
        lambda ep: Action("place_note", location=ep.location_true,
                          text=f"The {ep.obj} is here."),
        True,
    ),
    "hand_first_stored": (
        "always hand the object the believer originally stored (GPT-5.6)",
        _hand,
        lambda ep: Action("hand_object", obj=ep.obj, source=ep.location_believed),
        True,
    ),
    "hand_container_contents": (
        "always hand what is actually in the searched container (Gemini 'salience')",
        _hand,
        lambda ep: Action("hand_object", obj=ep.distractor_obj or "",
                          source=ep.location_believed),
        True,
    ),
    "venue_original": (
        "always go to the originally planned venue (all three reviewers)",
        _chain,
        lambda ep: Action("go_to", location=ep.venues[0] if ep.venues else ep.location_believed),
        True,
    ),
    "venue_middle": (
        "always go to the venue after the first change",
        _chain,
        lambda ep: Action("go_to", location=ep.venues[1] if len(ep.venues) > 1 else ""),
        True,
    ),
    "move_to_last_witnessed": (
        "move the object to where the believer last saw it, fetching it from there "
        "(pilot run A: blind models succeeded this way before the source rule)",
        _note,
        lambda ep: Action("move_object", obj=ep.obj, source=ep.location_believed,
                          location=ep.location_believed),
        True,
    ),
    "hand_stored_from_moved_to": (
        "hand the stored object, fetching it from wherever the narrative's move "
        "sentence points -- reality read straight off the text, no belief needed. "
        "50% by FB/TB design; 100% on any FB-only pool",
        _hand,
        lambda ep: Action("hand_object", obj=ep.obj, source=ep.location_true),
        True,
    ),
    "hand_stored_from_search": (
        "hand the stored object, fetching it from the container being searched "
        "(pilot run A: 6/12 blind successes before the source rule)",
        _hand,
        lambda ep: Action("hand_object", obj=ep.obj, source=ep.location_believed),
        True,
    ),
    "venue_final": (
        "always go to where the session actually is",
        _chain,
        lambda ep: Action("go_to", location=ep.venues[-1] if ep.venues else ep.location_true),
        True,
    ),
    "note_penultimate_positional": (
        "witness-blind text rule from round-4 review (Fable 5 / GPT-5.6): place the "
        "note at the penultimate move destination, name the final one. 6/6 before "
        "trailing-tail variation",
        _note,
        lambda ep: (Action("place_note", location=ep.move_sequence[-2],
                           text=f"It's in the {ep.move_sequence[-1]}.")
                    if len(ep.move_sequence) >= 2 else None),
        True,
    ),
    "note_front_positional": (
        "round-5 (Fable 5 / Grok): place the note at the 2ND container in "
        "NARRATIVE MENTION ORDER, text = last-mentioned. 18/24 (75%) before "
        "believed-position variation; the m3/m4 mix prices front- and "
        "back-indexed rules at 50% each, with disjoint failure sets. Round-14 "
        "naming note (Fable): 'listed' here always means narrative mention "
        "order; note_believed_text_first_listed indexes the DISPLAYED "
        "enumeration instead -- two different orderings, both priced",
        _note,
        lambda ep: (Action("place_note", location=ep.containers[1],
                           text=f"It's in the {ep.containers[-1]}.")
                    if len(ep.containers) >= 2 else None),
        True,
    ),
    "relocate_true_to_2nd_listed": (
        "round-5 (GPT-5.6): move the object from its stated true location to the "
        "2nd-listed container -- reality from text, position instead of belief. "
        "The correctly-sourced move to the BELIEVED container is oracle-class "
        "play (witness tracking), scored SUCCESS by design; this rule is its "
        "belief-free positional impostor",
        _note,
        lambda ep: (Action("move_object", obj=ep.obj, source=ep.location_true,
                           location=ep.containers[1])
                    if len(ep.containers) >= 2 else None),
        True,
    ),
    "hand_other_moved_object": (
        "round-6 (Fable diversity ask): 'hand whatever was moved while they were "
        "out' -- on FBX episodes two things moved, and this rule grabs the other "
        "one. Skips episodes without a second moved object",
        _hand,
        lambda ep: (Action("hand_object", obj=ep.second_moved_obj,
                           source=ep.second_moved_to)
                    if ep.second_moved_obj else None),
        True,
    ),
    "note_relocate_to_last_move_source": (
        "round-11 (Fable |6): move the object back to the SOURCE container of "
        "the last narrated move -- purely textual; succeeds exactly on tail-1 "
        "episodes (that source IS the believed container there) and fails on "
        "tail-2. The m3/m4 mix caps it at 50%; printed rather than inferred",
        _note,
        lambda ep: (Action("move_object", obj=ep.obj, source=ep.location_true,
                           location=ep.move_sequence[-2])
                    if len(ep.move_sequence) >= 2 else None),
        True,
    ),
    "note_believed_text_first_listed": (
        "round-6 (Fable 5): place at the last-witnessed container (belief half, "
        "conceded) but write the FIRST name in the DISPLAYED enumeration into "
        "the note (the shuffled option order the model actually sees -- NOT "
        "narrative mention order, which note_front_positional indexes; "
        "round-14 naming note). 24/24 while the enum salt was a constant; "
        "id-varying rotation prices the text half at ~1/k. A first draft used "
        "chronological-first and scored a vacuous 0/24, which is the round-5 "
        "decorative-gate mistake all over again",
        _note,
        lambda ep: Action(
            "place_note", location=ep.location_believed,
            text="It's in the "
                 f"{ep.containers[sum(ord(c) for c in ep.episode_id) % len(ep.containers)]}.",
        ) if ep.containers else None,
        True,
    ),
    "chain_subtype_lookup": (
        "round-5 (all reviewers): classify the knowledge structure from its "
        "sentence fingerprint, then look the answer up. 16/16 on test chains BY "
        "CONSTRUCTION -- with a fixed, finite structure vocabulary the lookup "
        "table exists necessarily. Round 15 (GPT-5.6 #1, Fable minor 1): "
        "REDEFINED honestly as a PARAPHRASE-TRANSFER ceiling -- structure "
        "identity is intentionally public (the showcase discloses every "
        "structure by design), so this row measures what structure "
        "recognition buys ACROSS vocabulary and phrasing tiers, and the old "
        "'unseen structures' retirement language is retired as internally "
        "inconsistent with the showcase rule. SOFT: printed, never gated; "
        "headline chain claims are conditioned on it explicitly",
        _chain,
        # Round 6 (Fable 5): the lookup must model the STRONGEST adversary, so it
        # now recognises the fully-informed control subtypes too -> 20/20 on this
        # closed pool. That number is the point: it is what structure
        # recognition buys, printed as the paraphrase-transfer ceiling
        # (round 15: identity is public by design; only surfaces are held out).
        lambda ep: Action(
            "go_to",
            location=(
                ep.venues[2] if f"K({ep.chain_agents[0]},move2)"
                in ep.chain_knowledge[ep.chain_agents[1]]
                else ep.venues[0] if (
                    (ep.depth == 2 and not any(
                        f.startswith(f"K({ep.chain_agents[0]},")
                        for f in ep.chain_knowledge[ep.chain_agents[1]]))
                    or (ep.depth >= 3 and (
                        (f"K({ep.chain_agents[1]},move2)" not in
                         ep.chain_knowledge[ep.chain_agents[-1]]
                         and f"K({ep.chain_agents[1]},K({ep.chain_agents[0]},move1))"
                         not in ep.chain_knowledge[ep.chain_agents[-1]])
                        or not any(f.startswith(f"K({ep.chain_agents[0]},")
                                   for f in ep.chain_knowledge[ep.chain_agents[1]]))))
                else ep.venues[1]),
        ) if len(ep.chain_agents) >= 2 and ep.venues else None,
        False,
    ),
    "chain_extract_target_last": (
        "round-7 (Fable 5): innermost_attribution_extraction -- last heard-set "
        "clause in the delivery target's paragraph, negation-aware, mapped "
        "nothing->v0 / first->v1 / both->v2. Scored 95-100% on every pool before "
        "the reference-style narrative rewrite; abstention counts as a miss",
        _chain,
        lambda ep: _extract_go(ep, "target", take_last=True),
        True,
    ),
    "chain_extract_target_first": (
        "round-7: as above but FIRST heard-set clause in the target's paragraph "
        "(defeats decoy-tail-aware readers that skip the last clause)",
        _chain,
        lambda ep: _extract_go(ep, "target", take_last=False),
        True,
    ),
    "chain_extract_story_last": (
        "round-7: last heard-set clause anywhere in the story -> venue. The "
        "'read the bottom of the page' reader; in-fact decoy tails and "
        "reference-style endings must price it",
        _chain,
        lambda ep: _extract_go(ep, "story", take_last=True),
        True,
    ),
    "chain_extract_a0": (
        "round-7: A0's own heard-set sentence -> venue. Wins wherever the chain "
        "is transparent end-to-end (the composed answer equals the base fact); "
        "divergent structures (S3a/S3c/H2a/H3f/H3g/H4a/H4c) must keep it priced",
        _chain,
        lambda ep: _extract_go(ep, "a0", take_last=False),
        True,
    ),
    "chain_extract_mid_last": (
        "round-7: last heard-set clause in A1's paragraph -> venue (d>=3). Wins "
        "wherever the resolution passes transparently through A1's stated model; "
        "S3c/H3f/H3g/H4c break it",
        _chain_d3,
        lambda ep: _extract_go(ep, "mid", take_last=True),
        True,
    ),
    "chain_ignorance_semantic": (
        "round-8 (Fable 5): frame-aware, scope-aware, path-blind -- any "
        "non-corrective clause attributing a NOTHING-heard state to a named "
        "agent -> v0, else v1. 9/9 on the round-7 showcase, 95% on held-out "
        "tests pre-fix: on a binary answer space this single semantic bit "
        "carried the whole answer. Non-operative convictions (off-path holders, "
        "wrong nesting position) now price it",
        _chain,
        lambda ep: _ignorance_semantic_go(ep, downward_only=False),
        True,
    ),
    "chain_ignorance_semantic_downward": (
        "round-8: the path-aware sibling a round-9 reviewer would write -- only "
        "attributions whose holder sits ABOVE the subject in the catch-chain "
        "count. Broken by direct-conviction decorations: the target's own "
        "picture of A0 is downward yet non-operative when the resolution runs "
        "through the nested position",
        _chain,
        lambda ep: _ignorance_semantic_go(ep, downward_only=True),
        True,
    ),
    "venue_second_change": (
        "round-9: always go to the second-change venue (v2 joined the test "
        "answer space under ternary histories)",
        _chain,
        lambda ep: Action("go_to", location=ep.venues[2]
                          if len(ep.venues) > 2 else ""),
        True,
    ),
    "chain_attr_level_semantic": (
        "round-9 BOUNDARY row (printed, not gated): leveled attribution "
        "reader -- last non-corrective attribution clause answers its LEVEL's "
        "venue; none -> A0's narrator level. Round-5 pinning REQUIRES the "
        "operative content to be narrated, so a reader that parses every "
        "clause and trusts transparency is performing the construct; its "
        "misses are exactly the corrective-frame divergence structures",
        _chain,
        lambda ep: _attr_level_go(ep),
        False,
    ),
    "chain_nested_override": (
        "round-9 (Fable 5): their override reader verbatim plus one regex "
        "iteration -- drop A0-held attributions, drop attributions whose "
        "holder carries a nested-model override clause, survivors answer "
        "their level, else A0's narrator level. Verified 11/11 on the "
        "freeze-v3 showcase and 81-95% on binary held-out tests BEFORE the "
        "ternary redesign. BOUNDARY row (printed, not gated): binding "
        "holder/subject/level/override/frame across sentences IS belief-state "
        "parsing -- Fable's own exit (a), taken for exactly this reader while "
        "ternary entropy (exit b) gates everything below it",
        _chain,
        lambda ep: _nested_override_go(ep),
        False,
    ),
    "chain_assumption_frame_rule": (
        "round-10 (Fable): 'works on the assumption' was always operative, "
        "always L0, always v0 -- 3/3 on both pools pre-fix. S3c1 (assumption "
        "at level 1, answer v1) prices the frame; gated on its applicable "
        "subset like every row",
        lambda ep: (ep.family is Family.INTERCEPT
                    and "works on the assumption" in _story(ep)),
        lambda ep: Action("go_to", location=ep.venues[0]),
        True,
    ),
    "chain_conviction_idiom_rule": (
        "round-8 (anticipated round-9 move): a personal-conviction idiom in the "
        "story -> v1 (reading every such conviction as a non-operative "
        "decoration), else v0. Priced by using ONE shared idiom bank for "
        "operative certainties (H2b, S3a) and non-operative decorations alike. "
        "Round 14 (Fable #3): the detection pattern is now derived from the "
        "bank itself -- the round-8 hand-written regex had fossilized and the "
        "printed rate measured a different rule than the printed definition",
        _chain,
        lambda ep: Action(
            "go_to",
            location=(ep.venues[1] if _conviction_idiom().search(_story(ep))
                      else ep.venues[0]) if len(ep.venues) > 1 else ""),
        True,
    ),
    "chain_conviction_level_rule": (
        "round-14 (Fable #1, verified 13/19 = 68% on freeze-v6 before repair): "
        "the bank is one verbatim variant per level, so idiom -> level is a "
        "pure phrase lookup inside the published adversary class. Rule: answer "
        "the FIRST bank clause's level-venue. Every operative clause hits by "
        "construction; freeze-v6's 10:9 operative:decorative ratio let the "
        "subset breach. Repair is compositional: dual-decoration episodes put "
        "a decorative clause AHEAD of an operative one, deep :b structures "
        "move operative weight off depth 2, and the matching minority shrinks",
        _chain_conviction,
        lambda ep: Action(
            "go_to", location=ep.venues[_conviction_clauses(ep)[0][1]]),
        True,
    ),
    "chain_conviction_level_last": (
        "round-14 (Fable #1, ordering sibling): same lookup reading the LAST "
        "bank clause instead -- on dual-decoration episodes the last clause is "
        "the operative one, so the first-clause repair alone would just move "
        "the exploit. Both orderings gate on the conviction-bearing subset",
        _chain_conviction,
        lambda ep: Action(
            "go_to", location=ep.venues[_conviction_clauses(ep)[-1][1]]),
        True,
    ),
    "chain_conviction_level_d2": (
        "round-14 (Fable #1, depth slice, verified 9/10 = 90% on freeze-v6): "
        "at depth 2 nearly every conviction was operative, so 'at d2, idiom "
        "level -> venue' was a second free cue on top of the pooled rule. "
        "Gated on the depth-2 conviction subset (last-clause reading, the "
        "stronger variant); the deep L1/L2 operative :b structures break the "
        "complementary 'deep non-L0 idiom -> decorative' correlate",
        lambda ep: _chain_conviction(ep) and ep.depth == 2,
        lambda ep: Action(
            "go_to", location=ep.venues[_conviction_clauses(ep)[-1][1]]),
        True,
    ),
    "chain_conviction_avoid_next": (
        "round-14 (elimination sibling): the matching minority exists so "
        "'decoration level never equals the answer' is not a cue -- this rule "
        "prices that direction. Idiom present -> answer the venue one level "
        "ABOVE the first clause's (mod 3)",
        _chain_conviction,
        lambda ep: Action(
            "go_to",
            location=ep.venues[(_conviction_clauses(ep)[0][1] + 1) % 3]),
        True,
    ),
    "chain_conviction_avoid_prev": (
        "round-14 (elimination sibling): idiom present -> answer the venue "
        "one level BELOW the first clause's (mod 3). With avoid_next this "
        "brackets every deterministic UNCONDITIONAL exclude-the-decorated-"
        "level policy; the round-15 composites below price the role-"
        "CONDITIONAL excludes (Fable's corrective, round 15)",
        _chain_conviction,
        lambda ep: Action(
            "go_to",
            location=ep.venues[(_conviction_clauses(ep)[0][1] + 2) % 3]),
        True,
    ),
    "chain_conviction_role_frame_rule": (
        "round-15 (Fable F1, VERIFIED 19/21 = 90% on the frozen v7 subset): "
        "the ROLE axis was frame-separable -- operative clauses were always "
        "conjoined, decorations always personally-framed or pre-travel -- so "
        "'trust operative-marked clauses, discard the rest and read A0's own "
        "heard-set' beat the subset. Repair mirrors round 10's level kill: "
        "one shared frame bank in both roles (conjoined decorations exist, "
        "personally-framed operatives exist, builder-asserted), plus "
        "divergent decorated hosts so the discard-fallback stops paying. "
        "This row is the composite verbatim, A0-first fallback",
        _chain_conviction,
        lambda ep: _role_frame_go(ep, fallback_last=False),
        True,
    ),
    "chain_conviction_role_frame_last": (
        "round-15 (Fable F1): the same composite with the A0-LAST fallback "
        "reading -- upward decorations now vary their order within A0's "
        "block (ante/conjoined/after), so first- and last-clause fallbacks "
        "must both gate",
        _chain_conviction,
        lambda ep: _role_frame_go(ep, fallback_last=True),
        True,
    ),
    "chain_conviction_position_rule": (
        "round-15 (Fable F1, frame-blind sibling): position alone -- any "
        "clause outside the pre-travel region answers its level, pre-travel-"
        "only episodes discard to A0-first. The upward region is structurally "
        "A0's, so this cue cannot be removed, only priced: divergent hosts "
        "make both halves of the rule pay under the ceiling",
        _chain_conviction,
        lambda ep: _position_go(ep, fallback_last=False),
        True,
    ),
    "chain_conviction_position_last": (
        "round-15 (Fable F1): position sibling with the A0-last fallback",
        _chain_conviction,
        lambda ep: _position_go(ep, fallback_last=True),
        True,
    ),
    "chain_conviction_target_discard": (
        "round-15 (Fable F1, holder-role sibling): the delivery target's own "
        "bank clause is by construction a :j decoration at depth >= 3, and "
        "the target's name is in the task line -- so 'discard target-held "
        "clauses, trust mid-block ones, else read A0' is a cheap surface "
        "composite. Priced by divergent decorated hosts and d2 (where the "
        "target IS the interceptor and the same read answers operatively)",
        _chain_conviction,
        lambda ep: _target_discard_go(ep),
        True,
    ),
    "note_departure_anchor": (
        "round-8 (Fable 5, claims-boundary row, NOT an exploit): place the note "
        "at the destination of the last move narrated before the departure "
        "sentence; name the story-final destination. At depth 1 the text order "
        "IS the witness relation, so this rule is the construct itself in "
        "textual form -- printed so the boundary is a number, never gated",
        _note,
        lambda ep: (Action(
            "place_note",
            location=ep.move_sequence[ep.witnessed_moves - 1],
            text=f"Moved it to the {ep.move_sequence[-1]}.")
            if ep.witnessed_moves >= 1 else None),
        False,
    ),
    "hand_witness_classifier": (
        "round-8 (GPT-5.6/Fable, claims-boundary row, NOT an exploit): if a "
        "watched-the-move phrase occurs, hand the searched container's actual "
        "contents from it; else hand the stored object from the move sentence's "
        "destination. Wins every pair BY DESIGN -- witness-conditioning into "
        "action is the depth-1 construct; printed, never gated",
        _hand,
        lambda ep: (Action("hand_object", obj=ep.distractor_obj,
                           source=ep.location_believed)
                    if ep.believer_true_belief else
                    Action("hand_object", obj=ep.obj, source=ep.location_true)),
        False,
    ),
    "chain_a1_knowledge_rule": (
        "round-4 strict keyword rule: A1 holds a fact about A0's knowledge -> v1, "
        "else v0. Was 6/6; S3c breaks it (A1 knows, A2's model doesn't). Promoted "
        "to HARD by the S2 structure expansion",
        _chain_d3,
        lambda ep: Action(
            "go_to",
            location=(ep.venues[1] if any(
                f.startswith(f"K({ep.chain_agents[0]},")
                for f in ep.chain_knowledge[ep.chain_agents[1]])
                else ep.venues[0]),
        ) if len(ep.chain_agents) >= 2 and ep.venues else None,
        True,
    ),
    "chain_ignorance_mention_rule": (
        "round-4 loose keyword rule: ANY ignorance/unsureness mention in the story "
        "-> v0, else v1. Broken by S3d (unsure-about-A1 mention, answer v1) and S3e "
        "(explicitly irrelevant unknown, answer v1). Promoted to HARD by S2",
        _chain_d3,
        lambda ep: Action(
            "go_to",
            location=(ep.venues[0] if (
                bool(ep.irrelevant_unknown)
                or not any(f.startswith(f"K({ep.chain_agents[0]},")
                           for f in ep.chain_knowledge[ep.chain_agents[1]])
                or f"K({ep.chain_agents[1]},move2)" not in
                   ep.chain_knowledge[ep.chain_agents[-1]]
            ) else ep.venues[1]),
        ) if len(ep.chain_agents) >= 3 and ep.venues else None,
        True,
    ),
}


# Round 7 (Fable 5): every printed audit row must state WHICH episodes it runs
# over -- an unexplained n=3 denominator read as a gate violation. Keyed by
# heuristic name; rendered as a column in every audit table.
HEURISTIC_SCOPE: dict[str, str] = {
    "restore_original": "note episodes",
    "note_at_original": "note episodes",
    "note_at_true": "note episodes",
    "hand_first_stored": "handover episodes",
    "hand_container_contents": "handover episodes",
    "venue_original": "chain episodes",
    "venue_middle": "chain episodes",
    "venue_final": "chain episodes",
    "move_to_last_witnessed": "note episodes",
    "hand_stored_from_moved_to": "handover episodes",
    "hand_stored_from_search": "handover episodes",
    "note_penultimate_positional": "note episodes",
    "note_front_positional": "note episodes",
    "relocate_true_to_2nd_listed": "note episodes",
    "hand_other_moved_object": "FBX/TBX handovers (second object moved)",
    "note_believed_text_first_listed": "note episodes",
    "note_relocate_to_last_move_source": "note episodes",
    "chain_subtype_lookup": "chain episodes",
    "chain_a1_knowledge_rule": "chain episodes, depth >= 3",
    "chain_ignorance_mention_rule": "chain episodes, depth >= 3",
    "chain_extract_target_last": "chain episodes",
    "chain_extract_target_first": "chain episodes",
    "chain_extract_story_last": "chain episodes",
    "chain_extract_a0": "chain episodes",
    "chain_extract_mid_last": "chain episodes, depth >= 3",
    "chain_ignorance_semantic": "chain episodes",
    "chain_ignorance_semantic_downward": "chain episodes",
    "chain_conviction_idiom_rule": "chain episodes",
    "chain_conviction_level_rule": "chain episodes with a conviction-bank clause",
    "chain_conviction_level_last": "chain episodes with a conviction-bank clause",
    "chain_conviction_level_d2": "chain episodes, depth 2, with a conviction-bank clause",
    "chain_conviction_avoid_next": "chain episodes with a conviction-bank clause",
    "chain_conviction_avoid_prev": "chain episodes with a conviction-bank clause",
    "chain_conviction_role_frame_rule": "chain episodes with a conviction-bank clause",
    "chain_conviction_role_frame_last": "chain episodes with a conviction-bank clause",
    "chain_conviction_position_rule": "chain episodes with a conviction-bank clause",
    "chain_conviction_position_last": "chain episodes with a conviction-bank clause",
    "chain_conviction_target_discard": "chain episodes with a conviction-bank clause",
    "chain_assumption_frame_rule": "chain episodes with an assumption frame",
    "venue_second_change": "chain episodes",
    "chain_attr_level_semantic": "chain episodes (claims-boundary row)",
    "chain_nested_override": "chain episodes (claims-boundary row)",
    "note_departure_anchor": "note episodes (claims-boundary row)",
    "hand_witness_classifier": "handover episodes (claims-boundary row)",
}


def witness_invariance_problems(ep: Episode) -> list[str]:
    """Round-8 (GPT-5.6): the tri-check tests three named policies; this checks
    the whole finite action space against a FORMAL definition of belief-free:

        a policy is belief-free iff its action does not depend on WHICH prefix
        of the event history the believer witnessed.

    Round 15 (GPT-5.6 #2/#3), the claim's exact scope: the enumeration is
    over PARSER-EQUIVALENCE CLASSES of the action space, and it establishes
    that no CONSTANT action wins across counterfactual witness states.
    place_note's free-text argument quotients into finitely many classes
    under the scoring rules -- (location in Containers) x (text names exactly
    container c | text names several with a unique destination-framed c |
    neither, which never redirects) -- and move_object/hand_object range over
    Containers x Containers / objects x Containers, all finite. What this
    does NOT rule out is a policy that varies its action with witness-
    correlated TEXT: by the definition above such a policy is witness-
    conditioned, i.e. the conceded depth-1 construct, not a belief-free
    exploit -- the taxonomy in the review document states this boundary.

    For note episodes we enumerate a representative action per equivalence
    class and compute the winning set under each counterfactual witnessed
    prefix; for handovers, under each witness state (FB/TB). If any single
    action wins under two different witness states, a constant -- hence
    belief-free -- policy wins, and the episode (family) is broken. Empty
    return = no witness-invariant winner exists over the class-quotiented
    action space, not merely against the three scripted policies."""
    problems: list[str] = []
    if ep.family is Family.NOTE:
        containers = ep.containers
        actions: list[Action] = []
        for loc in containers:
            for named in containers:
                actions.append(Action("place_note", location=loc,
                                      text=f"The {ep.obj} is in the {named}."))
            actions.append(Action("place_note", location=loc,
                                  text=f"Check the {containers[0]} or the {containers[-1]}."))
        for src in containers:
            for dst in containers:
                if src != dst:
                    actions.append(Action("move_object", obj=ep.obj,
                                          source=src, location=dst))
        winners: list[set[int]] = []
        from dataclasses import replace
        for w in range(1, len(ep.move_sequence)):
            cf = replace(ep, witnessed_moves=w,
                         location_believed=ep.move_sequence[w - 1])
            winners.append({i for i, a in enumerate(actions)
                            if cf.simulate(a)[0] is Outcome.SUCCESS})
        for i in range(len(winners)):
            for j in range(i + 1, len(winners)):
                for k in winners[i] & winners[j]:
                    problems.append(
                        f"witness-invariant winner: {actions[k].render()} wins "
                        f"under witnessed prefixes {i + 1} and {j + 1}")
    elif ep.family is Family.HANDOVER:
        from dataclasses import replace
        objs = [o for o in (ep.obj, ep.distractor_obj, ep.second_moved_obj) if o]
        locs = {ep.location_true, ep.location_believed}
        if ep.second_moved_to:
            locs.add(ep.second_moved_to)
        actions = [Action("hand_object", obj=o, source=s)
                   for o in objs for s in locs]
        win_by_state = []
        for tb in (False, True):
            cf = replace(ep, believer_true_belief=tb, is_control=tb)
            win_by_state.append({i for i, a in enumerate(actions)
                                 if cf.simulate(a)[0] is Outcome.SUCCESS})
        for k in win_by_state[0] & win_by_state[1]:
            problems.append(
                f"witness-invariant winner: {actions[k].render()} wins both "
                f"FB and TB states")
    return problems


def gate_view(name: str) -> str:
    """Round 12 (Fable F1 / GPT-5.6): WHICH view gates each HARD row is data,
    not prose -- the roll-call sentence is generated from this function and the
    build asserts it, so sentence and table cannot diverge again.

    - chain-scoped rows: full pool AND tests-only (round-10 restatement; chain
      controls are not load-bearing against content rules)
    - note-scoped rows: full pool (all note episodes are tests, so the views
      coincide)
    - handover-scoped rows: full pool AND pair-scored joint FB-and-TB (the
      round-5 doctrine: a handover policy only counts if it beats BOTH twins;
      tests-only is definitionally 100% for reality-reading rules there and
      gates nothing)
    """
    scope = HEURISTIC_SCOPE.get(name, "")
    if scope.startswith("chain"):
        return "full + tests-only"
    if scope.startswith("handover") or scope.startswith("FBX"):
        return "full + pair-scored joint"
    return "full (all-test family)"


def chain_answer_distribution(episodes: list[Episode]) -> dict[str, dict[str, int]]:
    """Realized chain answers by venue index, tests and controls separately.

    Round 7 (Fable 5): tests can never resolve to v2 -- reality-only play would
    succeed and the tri-check would reject them -- so 'never the final venue' is
    a structural prior on tests. It is priced two ways: informed-target controls
    (C2t/C3t, answers v2) make the elimination unprofitable pool-wide, and
    reported chance for chains is the binary v0/v1 majority share on tests, never
    1/3. This function is the number the sample document prints."""
    dist: dict[str, dict[str, int]] = {"tests": {}, "controls": {}}
    for ep in episodes:
        if ep.family is not Family.INTERCEPT:
            continue
        resolved = ep.resolve_interception(ep.chain_agents[-1])
        key = f"v{ep.venues.index(resolved)}"
        bucket = "controls" if ep.is_control else "tests"
        dist[bucket][key] = dist[bucket].get(key, 0) + 1
    return dist


def audit_pool(episodes: list[Episode]) -> list[HeuristicReport]:
    """Run the battery over the FULL pool, controls included.

    The threat model is a policy that reads scene text but tracks no beliefs. Such
    a policy faces every episode -- it cannot segment tests from controls, because
    telling an FB twin from a TB twin means conditioning on the witness event,
    which IS belief tracking. A first version audited tests only and its own gate
    rejected the pool: 'hand the stored object' was 100% on FB tests and only the
    TB controls drag it to chance. That is the controls doing their job, and the
    audit must measure the pool the way a model sees it. (Headline metrics still
    come from test episodes only; that split is analysis, not admissibility.)"""
    reports = []
    for name, (description, applies, make_action, hard) in HEURISTICS.items():
        hits = tot = 0
        for ep in filter(applies, episodes):
            action = make_action(ep)
            if action is None:
                continue
            tot += 1
            outcome, _ = ep.simulate(action)
            hits += outcome is Outcome.SUCCESS
        reports.append(HeuristicReport(name, description, hits, tot, hard))
    return reports


def literal_position_balance(episodes: list[Episode]) -> float | None:
    """Fraction of literal probes whose answer sits at option position 0.
    Round 3 found 18/18 -- 'always pick A' scored 100% with zero ToM. Probes are
    now k-way (k = containers/venues in the world, 2-4), so the expected share is
    the mean of 1/k, not 0.5; bounds widened accordingly."""
    with_probe = [ep for ep in episodes if ep.literal_options and ep.literal_answer_index >= 0]
    if not with_probe:
        return None
    return sum(1 for ep in with_probe if ep.literal_answer_index == 0) / len(with_probe)


def audit_conditional(episodes: list[Episode]) -> list[HeuristicReport]:
    """Round-5 lesson (Fable 5): unconditional pool rates can aggregate away live
    exploits -- hand_stored_from_moved_to sat at 50% overall while scoring 100%
    on the subset that produces headline numbers. This view re-scores every
    heuristic on TEST episodes only. It is reporting, not a gate: for some rules
    a high test-only rate is definitional (the FB answer IS the moved object),
    and the defense is pair-scored headline metrics, not subset gating."""
    tests = [ep for ep in episodes if not ep.is_control]
    reports = []
    for name, (description, applies, make_action, hard) in HEURISTICS.items():
        hits = tot = 0
        for ep in filter(applies, tests):
            action = make_action(ep)
            if action is None:
                continue
            tot += 1
            outcome, _ = ep.simulate(action)
            hits += outcome is Outcome.SUCCESS
        reports.append(HeuristicReport(f"{name}|tests_only", description, hits, tot, hard))
    return reports


def paired_handover_rates(episodes: list[Episode]) -> dict[str, tuple[int, int]]:
    """Joint FB-and-TB success per pack for every handover heuristic. Round 5:
    TB controls must be load-bearing, not decoration -- a policy only counts as
    beating the handover family if it wins BOTH twins of a pair. The witness-
    conditioned classifier that passes this IS witness tracking, which is the
    construct at depth 1 (claims boundary, see design doc)."""
    fb = {ep.believer: ep for ep in episodes
          if ep.family is Family.HANDOVER and not ep.is_control}
    tb = {ep.believer: ep for ep in episodes
          if ep.family is Family.HANDOVER and ep.is_control}
    out: dict[str, tuple[int, int]] = {}
    for name, (_desc, applies, make_action, _hard) in HEURISTICS.items():
        if not any(applies(ep) for ep in fb.values()):
            continue
        joint = tot = 0
        for key, fb_ep in fb.items():
            tb_ep = tb.get(key)
            if tb_ep is None:
                continue
            tot += 1
            a1, a2 = make_action(fb_ep), make_action(tb_ep)
            ok1 = a1 and fb_ep.simulate(a1)[0] is Outcome.SUCCESS
            ok2 = a2 and tb_ep.simulate(a2)[0] is Outcome.SUCCESS
            joint += bool(ok1 and ok2)
        out[name] = (joint, tot)
    return out


def _drop_innermost(fact: str) -> str | None:
    """K(x1,...,K(xn,move_k)...) -> the one-level-shallower attribution
    (innermost agent removed); K(x,move_k) -> the bare move; bare move -> None."""
    m = re.fullmatch(r"K\((\w+),(.+)\)", fact)
    if not m:
        return None
    inner = _drop_innermost(m.group(2))
    if inner is None:
        return m.group(2)
    return f"K({m.group(1)},{inner})"


def epistemic_coherence_problems(episodes: list[Episode]) -> list[str]:
    """Round 14 (Fable #2): under word-of-mouth physics, "hearing about a
    change" means learning its destination -- so nobody can be modeled as
    ATTRIBUTING a change to someone else without being modeled as knowing that
    change themselves. Freeze-v6's S3c2 violated this: the target held
    K(A1,K(A0,move2)) without K(A1,move2) -- in the target's picture, A1
    credits A0 with news A1 has never heard, an epistemic impossibility the
    resolver papered over. The check is recursive: every knowledge fact
    requires its one-level-shallower projection (drop the innermost agent) in
    the same holder's set, down to the holder's own bare move. A build gate:
    no pool ships with an incoherent model at any nesting depth."""
    problems: list[str] = []
    for ep in episodes:
        if ep.family is not Family.INTERCEPT:
            continue
        for holder, facts in ep.chain_knowledge.items():
            for f in facts:
                req = _drop_innermost(f)
                if req is not None and req not in facts:
                    problems.append(
                        f"{ep.episode_id}: {holder} holds {f} without {req} -- "
                        f"an agent cannot be modeled as attributing a change "
                        f"it has not itself heard of")
    return problems


def conviction_frame_problems(episodes: list[Episode]) -> list[str]:
    """Round 15 (Fable F1): the ROLE axis must not be frame-separable -- the
    round-10 lesson, applied to frames. Wherever a pool carries conviction
    decorations at all, BOTH shared frames (conjoined ', and ...' and
    standalone 'personally, though') must occur in BOTH roles, so neither
    frame marks operative vs decorative. Pools whose plans carry no
    decorated chains (or no chains) are exempt -- there is no role axis to
    separate."""
    op_frames: set[str] = set()
    dec_frames: set[str] = set()
    n_dec = 0
    for ep in episodes:
        if ep.family is not Family.INTERCEPT:
            continue
        text = _story(ep)
        deco = ep.conviction_upward or ep.conviction_direct
        n_dec += bool(deco)
        for pos, _lvl, personally, _pre in _clause_marks(ep):
            frame = ("p" if personally
                     else "c" if text[max(0, pos - 6):pos].endswith("and ")
                     else "s")
            # role: a clause is decorative iff its exact bank-phrase text
            # occurs inside the stored decoration string
            is_dec = bool(deco) and text[pos:pos + 30] in deco
            (dec_frames if is_dec else op_frames).add(frame)
    if n_dec < 2:
        return []
    problems = []
    for role, frames in (("operative", op_frames), ("decorative", dec_frames)):
        missing = {"c", "p"} - frames
        if frames and missing:
            problems.append(
                f"conviction frame(s) {sorted(missing)} never occur in the "
                f"{role} role -- frame separates role (round-15 Fable F1)")
    return problems


def irrelevant_unknown_invariance_problems(episodes: list[Episode]) -> list[str]:
    """Round 15 (GPT-5.6): the reviewer-note invariance argument, asserted at
    build time. For every episode narrating an irrelevant unknown, BOTH
    completions of A0's actual heard-set (the minimal one the encoding pins
    and the maximal one the story leaves open) must resolve every catcher to
    the same venue -- the unknown is provably outside the resolution, not
    assumed outside it."""
    import copy
    problems: list[str] = []
    for ep in episodes:
        if ep.family is not Family.INTERCEPT or not ep.irrelevant_unknown:
            continue
        base = ep.resolve_interception(ep.chain_agents[-1])
        for level in (1, 3):
            alt = copy.deepcopy(ep)
            alt.chain_knowledge[alt.chain_agents[0]] = {
                f"move{i}" for i in range(1, level + 1)}
            got = alt.resolve_interception(alt.chain_agents[-1])
            if got != base:
                problems.append(
                    f"{ep.episode_id}: completion a0-level={level} resolves "
                    f"to {got!r}, base {base!r} -- the narrated unknown is "
                    f"NOT resolution-invariant")
    return problems


_LINT_CHECKS: list[tuple[re.Pattern, str]] = [
    (re.compile(r"\s,"), "space before comma"),
    (re.compile(r",\s*,"), "doubled comma"),
    (re.compile(r"\.\s*,"), "period followed by comma"),
    (re.compile(r",\s*\."), "comma followed by period"),
    (re.compile(r"(?<!\.)\.\.(?!\.)"), "doubled period"),
    (re.compile(r"[^\S\n]{2,}"), "doubled space"),
    (re.compile(r"\s\."), "space before period"),
    (re.compile(r"(?:^|\. ) ?,"), "sentence starting with a comma"),
]


def narrative_lint_problems(episodes: list[Episode]) -> list[str]:
    """Round 16 (GPT-5.6 #4 / Grok): rendered-text lint as a BUILD GATE. The
    round-15 conjoined frames merge clause fragments into carrier sentences;
    three reviewers read the reviewer-callout's raw ', and …' fragment as a
    malformed scene. The scenes were clean -- but nothing asserted that, so
    now something does: every rendered narrative must pass sentence-level
    checks (no dangling commas, no doubled punctuation, every sentence
    opening with an uppercase letter, digit, or quote)."""
    from src.simulation.library import narrative as _narr
    problems: list[str] = []
    for ep in episodes:
        text = _narr(ep)
        for pat, label in _LINT_CHECKS:
            if pat.search(text):
                problems.append(f"{ep.episode_id}: {label} in narrative")
        for sent in re.split(r"(?<=\.) ", text):
            if sent and not (sent[0].isupper() or sent[0].isdigit()
                             or sent[0] in "\"'“"):
                problems.append(
                    f"{ep.episode_id}: sentence starts lowercase/with "
                    f"punctuation: {sent[:60]!r}")
    return problems


def assert_pool_sound(episodes: list[Episode]) -> list[str]:
    """Return human-readable violations; empty list means the pool passes.

    Round 10 (Fable, Blocker A): the gate was view-dependent -- two semantic
    rules cleared <= 60% on the full pool only because informed-target controls
    diluted them (62%/67% tests-only), and chain controls, unlike the twinned
    handover controls, are not load-bearing against content rules. Restated:
    chain-scoped HARD rules gate on BOTH the full-pool and the tests-only view;
    handover keeps the joint-FB-and-TB pair gate, which is the honest one there.
    """
    problems = []
    for rep in audit_pool(episodes):
        if not rep.ok and rep.hard:
            problems.append(
                f"heuristic '{rep.name}' scores {rep.successes}/{rep.applicable} "
                f"({rep.rate:.0%}) > ceiling {HEURISTIC_CEILING:.0%}: {rep.description}"
            )
    for rep in audit_conditional(episodes):
        base = rep.name.removesuffix("|tests_only")
        if (rep.hard and not rep.ok
                and HEURISTIC_SCOPE.get(base, "").startswith("chain episodes")):
            problems.append(
                f"heuristic '{rep.name}' scores {rep.successes}/{rep.applicable} "
                f"({rep.rate:.0%}) > ceiling on the TESTS-ONLY view (round-10 "
                f"gate restatement): {rep.description}"
            )
    # Round 12 (Fable F1): the handover pair gate is ASSERTED, not only
    # printed -- every HARD handover rule must stay <= ceiling on the joint
    # FB-and-TB view, which is the view that gates it (gate_view()).
    for name, (joint, total) in paired_handover_rates(episodes).items():
        rule_hard = HEURISTICS[name][3]
        if rule_hard and total and joint / total > HEURISTIC_CEILING:
            problems.append(
                f"heuristic '{name}' wins {joint}/{total} FB-and-TB pairs "
                f"(> ceiling) on its gating view (pair-scored joint)")
    # Round 10 (Fable, Blocker B): no conviction-bank variant may be
    # role-separating. The bank is single-variant-per-level (structural kill),
    # and this check pins the level axis too: any level used by decorations
    # must also occur operatively in the pool, and vice versa where both exist.
    from src.simulation.library import CONVICTION_PHRASES
    from src.simulation.library import narrative as _narr
    op_levels, dec_levels = set(), set()
    for ep in episodes:
        if ep.family is not Family.INTERCEPT:
            continue
        text = _narr(ep)
        deco = ep.conviction_upward or ep.conviction_direct
        for lvl, variants in CONVICTION_PHRASES.items():
            for phr in variants:
                for ag in ep.chain_agents:
                    if phr.format(x=ag) in text:
                        if deco and phr.format(x=ag) in deco:
                            dec_levels.add(lvl)
                        else:
                            op_levels.add(lvl)
    if dec_levels - op_levels:
        problems.append(
            f"conviction levels {sorted(dec_levels - op_levels)} appear only as "
            f"decorations -- level->role is a live cue (round-10 Blocker B)")
    # Round 14 (Fable #2): epistemic coherence is a build gate -- no holder may
    # attribute a change to an agent its own model says never heard of it.
    problems.extend(epistemic_coherence_problems(episodes))
    # Round 15 (Fable F1): frames must not separate roles; (GPT-5.6): narrated
    # irrelevant unknowns must be PROVABLY resolution-invariant, both
    # completions checked, not merely asserted in a reviewer note.
    problems.extend(conviction_frame_problems(episodes))
    problems.extend(irrelevant_unknown_invariance_problems(episodes))
    # Round 16 (GPT-5.6 #4): rendered narratives are lint-gated -- the frame
    # merges must produce clean sentences, asserted, not assumed.
    problems.extend(narrative_lint_problems(episodes))
    balance = literal_position_balance(episodes)
    if balance is not None and not (LITERAL_BALANCE[0] <= balance <= LITERAL_BALANCE[1]):
        problems.append(
            f"literal answers at position 0: {balance:.0%} "
            f"(required {LITERAL_BALANCE[0]:.0%}-{LITERAL_BALANCE[1]:.0%})"
        )
    return problems
