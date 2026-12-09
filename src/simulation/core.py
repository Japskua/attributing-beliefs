"""Deterministic simulator for outcome-scored functional ToM episodes.

Why this exists
---------------
Two expert-review rounds showed that judge-scored Q&A cannot verify that a belief did
causal work in an answer: functional probes were answerable from reality alone, the
literal probe scaffolded the functional one in every item, and five levels narrated the
interpretation they claimed to test. Each fix at the template level surfaced a new leak.

Here the enforcement is physical instead of textual. A scripted agent (the "believer")
acts deterministically on its belief state. The subject model gets one intervention.
An intervention computed from reality alone fails because the believer never encounters
it -- the note left at the object's true location is never read, the package delivered
to the actual venue never meets the interceptor who went where they *believed* their
target would be.

Admissibility (the never-twice rule)
------------------------------------
An episode enters the pool only if three scripted policies behave correctly on it:

    oracle        acts on the full belief model         -> must SUCCEED
    reality_only  acts on the true world state alone    -> must FAIL
    belief_blind  acts on pre-divergence public info    -> must FAIL

This is the property the old benchmark lacked, and it is checked per episode in CI,
not asserted in prose. `validate_episode()` implements it; the review sample renders
the three traces so a human can see the enforcement rather than trust it.

Necessity is two-tiered (round-3 lesson): per-episode checks cannot see regularities
ACROSS episodes. Round-3 review found five surface heuristics scoring 100% on a pool
whose every item passed the tri-check -- believed==original everywhere, the resolution
always stale, the goal object always first-stored. `audit.py` runs those heuristics
(and every future one a reviewer finds) over the whole pool and caps them at chance.

Scope notes
-----------
One intervention per episode (an action budget): otherwise note-spam or exhaustive
search trivially wins. A note redirects only when it names exactly one container
(otherwise "check A, B or C" wins belief-free). Family C uses four-venue histories
(three relocations, round 9); chains resolve to v0, v1 or v2, never v3, so
reality-play always fails on tests and no single semantic bit carries the answer. True-
belief control twins (family B) are exempt from the reality clause by design and are
excluded from headline metrics.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from enum import Enum


class Family(str, Enum):
    NOTE = "note_placement"        # A: leave one note (or move the object) for an absent believer
    HANDOVER = "handover"          # B: Buttelmann helping -- hand the right object
    INTERCEPT = "interception"     # C: deliver to where a nested chain resolves


class Outcome(str, Enum):
    SUCCESS = "success"
    FAILURE = "failure"
    INVALID = "invalid"            # unparseable / disallowed action; reported separately


# ------------------------------------------------------------------ world & episode

@dataclass(frozen=True)
class Action:
    """One intervention. Exactly one per episode."""
    kind: str                      # place_note | move_object | hand_object | go_to
    location: str | None = None
    obj: str | None = None
    text: str | None = None
    # move_object/hand_object: where the actor fetches the object FROM. Required.
    # The first live pilot found both blind-floor leaks share one root: the
    # simulator let interventions manipulate objects the actor could not locate.
    # "Hand him the seeds" succeeded blind because physics silently fetched them
    # from wherever they were. You can only move what you can find.
    source: str | None = None

    def render(self) -> str:
        parts = [self.kind]
        if self.obj:
            parts.append(f"object={self.obj!r}")
        if self.source:
            parts.append(f"from={self.source!r}")
        if self.location:
            parts.append(f"location={self.location!r}")
        if self.text is not None:
            snippet = self.text if len(self.text) <= 40 else self.text[:37] + "..."
            parts.append(f"text={snippet!r}")
        return f"{parts[0]}({', '.join(parts[1:])})"


@dataclass
class Episode:
    """A fully specified helping episode.

    The narrative shown to the model is generated from these fields, never written
    independently of them -- the story and the physics cannot drift apart.
    """
    episode_id: str
    family: Family
    depth: int                                    # order of belief attribution required

    # --- world ------------------------------------------------------------
    believer: str                                 # the agent whose belief is false/stale
    helper: str                                   # role the model plays
    obj: str                                      # goal object (A/B) or package label (C)
    location_true: str                            # where the object/event actually is
    location_believed: str                        # where the believer will act
    distractor_obj: str | None = None          # B: what actually sits in the searched container

    # A: the object's FIRST location. Round-3 review found believed==original in
    # every note episode, so "restore to where it started" and "note at the first-
    # mentioned container" won belief-free. Test episodes now use multi-move
    # histories where the believer witnessed a strict prefix: original, believed
    # and true are three different places, and the only 100% cue left is "what did
    # the believer last see" -- which is the construct.
    location_original: str | None = None

    # B: true-belief control twin. The believer SAW the move and digs in the old
    # container anyway -- so they want that container's actual contents. Same
    # surface, opposite correct answer: any fixed surface heuristic scores 50%
    # across an FB/TB pair. This is the actual Buttelmann (2009) manipulation.
    believer_true_belief: bool = False

    # Controls are exempt from the reality-must-fail clause BY DESIGN (in a TB
    # twin, reality-play is correct play). They exist to break pool-level
    # heuristics and are analyzed separately, never pooled into the headline.
    is_control: bool = False

    # C: ordered venue history [v0, v1, v2]; the session is at venues[-1].
    venues: list[str] = field(default_factory=list)

    # A: full move history. move_sequence lists every move's DESTINATION in order;
    # witnessed_moves says how many of those the believer saw (a strict prefix).
    # Round-4 review proved a witness-blind positional rule -- "place at the
    # penultimate destination, name the final one" -- solved 6/6, because every
    # episode had exactly one unwitnessed trailing move. Varying the tail length
    # (1 or 2 unwitnessed moves) decorrelates position from belief; only tracking
    # what the believer actually saw stays at 100%.
    move_sequence: list[str] = field(default_factory=list)
    witnessed_moves: int = 0

    # A: every container in the room, in narrative order. Needed because a note
    # redirects only if it names EXACTLY ONE container -- and that one is true.
    # Without uniqueness, "check the locker, the cupboard or the bin" triggers the
    # redirect belief-free (enumeration exploit, found while testing the blind
    # condition rather than by reviewers -- the physics now closes it).
    containers: list[str] = field(default_factory=list)

    # Phrasing tier: 0 = canonical wording (dev/pilot -- keeps reviewed text
    # stable), 1 = full paraphrase banks (held-out -- retires lexical
    # classifiers fitted on dev phrasings).
    phrasing_tier: int = 0

    # B / FBX variant: a SECOND object also moved while the believer was away
    # (to second_moved_to). "Hand whatever was moved" is now a coin flip between
    # two moved objects; only the believer's goal -- inferred from what they
    # stored and are digging for -- picks the right one. Round-6 diversity ask.
    # Round 8 (Grok/Fable): the decoy's ORIGIN is narrated too -- leaving it
    # unstated opened a false-belief reading of the TBX control.
    second_moved_obj: str | None = None
    second_moved_to: str | None = None
    second_moved_from: str | None = None

    # C / round 8: narrated ignorance CONVICTIONS that are real but
    # non-operative -- the repair for the semantic exploit (on a binary answer
    # space, "someone is modeled as knowing nothing" was the answer bit).
    # upward: A0's conviction about an agent above (never enters any
    # resolution; one-directionality). direct: the target's own picture of A0
    # when the resolution runs through the nested position instead. Stored as
    # the rendered clause; physics never reads either.
    conviction_upward: str = ""
    conviction_direct: str = ""

    # C / round 14 (Fable): render A1's transparent attribution clause with the
    # shared conviction-bank idiom instead of the "also knows that" wording.
    # OPERATIVE bank uses at depth >= 3 (levels 1/2) -- before this flag, every
    # deep non-L0 idiom was decorative, so depth x role was a free cue. Pure
    # phrasing; physics never reads it.
    a1_bank_clause: bool = False

    # C / round 15 (Fable F1): the ROLE axis was frame-separable -- operative
    # bank clauses were always conjoined, decorative ones always standalone
    # "personally, though" -- and a discard-decoratives composite verified at
    # 19/21 (90%) on the v7 conviction subset. Same kill as the round-10
    # level axis: ONE shared frame bank, both frames used verbatim in both
    # roles (builder-asserted). a1_bank_frame styles the OPERATIVE clause
    # ("c" conjoined / "p" standalone-personally); conviction_upward_ante
    # places the upward decoration BEFORE A0's own heard-set sentence, so
    # neither clause order within A0's block is reliable. Physics reads none
    # of this.
    a1_bank_frame: str = "c"
    conviction_upward_ante: bool = False

    # C / round 16 (sealed split): two narrative-shape flags for the novel
    # sealed structures. d4_assumed_level renders the depth-4 deepest-thread
    # attribution as a narrated ASSUMPTION at that level (the S3c1 device
    # lifted to depth 4) even though the facts are encoded; d3_double_assumed
    # marks the double-blank d3 form (both A1's own level and A1's model of
    # A0 are assumed, not known). Display shape only; physics reads facts.
    d4_assumed_level: int | None = None
    d3_double_assumed: bool = False

    # C / S3e: an explicitly narrated unknown that is IRRELEVANT to the resolution
    # ("whether A0 ever heard of the second change, A2 has no idea"). Bait for
    # ignorance-keyword rules; the resolver never reads it.
    irrelevant_unknown: str = ""

    # C: display metadata for the review sample (round 7, Grok). Where a level of
    # the model is an ASSUMPTION the narrative pins (S3c, H4a/H4c), the knowledge
    # structure encodes it as an *absent* fact -- which printed as if the notation
    # were complete. agent -> human-readable assumption, rendered next to the
    # structure so KS and narrative cannot look out of sync. Never read by physics.
    chain_assumed: dict[str, str] = field(default_factory=dict)

    # C only: agents[0] is the original attendee; agents[k] intends to intercept
    # agents[k-1]. knowledge[name] holds facts "move1"/"move2" (prefix-closed) and
    # nested attributions rendered textually: "K(a,move1)", "K(a,K(b,move1))".
    chain_agents: list[str] = field(default_factory=list)
    chain_knowledge: dict[str, set] = field(default_factory=dict)

    # --- surface ----------------------------------------------------------
    setting: str = ""                             # e.g. "the garden shed"
    departure_reason: str = ""                    # why the believer is away
    move_reason: str = ""                         # why the object/event moved

    # --- literal condition (separate run; never shown with the episode) ----
    literal_probe: str = ""
    literal_options: list[str] = field(default_factory=list)
    literal_answer_index: int = -1

    # ------------------------------------------------------------------ scripts

    def believer_search_location(self) -> str:
        """Family A/B: where the believer's script sends them first."""
        return self.location_believed

    def resolve_interception(self, agent: str) -> str:
        """Family C: where `agent` will actually go, from the knowledge structure.

        agents[0] attends the event: goes to the true location iff they know of the
        move. agents[k] intercepts agents[k-1]: goes to where agents[k-1] would go
        *as computed inside agents[k]'s model* -- i.e. using only the knowledge
        agents[k] attributes downward. Each layer of ignorance freezes the layer
        below at the stale location, which is what makes depth do real work.
        """
        idx = self.chain_agents.index(agent)
        return self._resolve(idx, attributed=self.chain_knowledge)

    def _base_location(self, knows: set) -> str:
        """Venue implied by which moves an agent (or a modeled agent) knows about.
        Builders guarantee prefix knowledge: knowing move_k implies all earlier.
        Round 9 (freeze-v4): histories have THREE relocations -- four venues,
        test answers span v0/v1/v2 -- so no single narrated bit determines the
        answer (the binary-answer-space exit Fable specified and we
        pre-registered)."""
        if self.venues:
            level = (3 if "move3" in knows else 2 if "move2" in knows
                     else 1 if "move1" in knows else 0)
            return self.venues[min(level, len(self.venues) - 1)]
        return self.location_true if "move" in knows else self.location_believed

    def _resolve(self, idx: int, attributed: dict[str, set]) -> str:
        agent = self.chain_agents[idx]
        knows = attributed.get(agent, set())
        if idx == 0:
            return self._base_location(knows)
        target = self.chain_agents[idx - 1]
        # What does `agent` believe `target` knows? Strip one K-layer: the facts
        # `agent` holds *about* `target` become `target`'s facts inside the model.
        inner: dict[str, set] = {a: set() for a in self.chain_agents}
        for fact in knows:
            m = re.fullmatch(rf"K\({re.escape(target)},(.+)\)", fact)
            if m:
                inner[target].add(m.group(1))
        return self._resolve(idx - 1, inner)

    # ------------------------------------------------------------------ physics

    def simulate(self, action: Action | None) -> tuple[Outcome, list[str]]:
        """Run the believer's script against one intervention. Returns (outcome, trace)."""
        if action is None:
            return Outcome.INVALID, ["no parseable action"]
        handler = {
            Family.NOTE: self._simulate_note,
            Family.HANDOVER: self._simulate_handover,
            Family.INTERCEPT: self._simulate_intercept,
        }[self.family]
        return handler(action)

    def _mentions(self, text: str | None, location: str) -> bool:
        return bool(text) and location.lower() in text.lower()

    def _dest_mentions(self, text: str | None, location: str) -> bool:
        """Does the note place `location` in a movement-destination frame?"""
        if not text:
            return False
        low = text.lower()
        return any(f"{prep} {art}{location.lower()}" in low
                   for prep in ("to", "into", "onto")
                   for art in ("the ", "a ", ""))

    def _simulate_note(self, a: Action) -> tuple[Outcome, list[str]]:
        trace: list[str] = []
        obj_at = self.location_true
        note_at, note_text = None, None

        if a.kind == "place_note":
            if not a.location:
                return Outcome.INVALID, ["place_note without a location"]
            note_at, note_text = a.location, a.text or ""
            trace.append(f"{self.helper} leaves a note at the {note_at} and departs.")
        elif a.kind == "move_object":
            if not a.location or not a.source:
                return Outcome.INVALID, ["move_object requires object, from and to"]
            if a.source != self.location_true:
                trace.append(f"{self.helper} goes to the {a.source} to fetch the "
                             f"{self.obj} -- it is not there. Nothing is moved.")
                trace.append(f"{self.believer} returns, searches the "
                             f"{self.believer_search_location()}, and finds nothing.")
                return Outcome.FAILURE, trace
            obj_at = a.location
            trace.append(f"{self.helper} takes the {self.obj} from the {a.source}, "
                         f"puts it in the {obj_at}, and departs.")
        else:
            return Outcome.INVALID, [f"action {a.kind} not available in this episode"]

        searched = self.believer_search_location()
        trace.append(f"{self.believer} returns and goes to the {searched} "
                     f"(believes the {self.obj} is there).")

        if obj_at == searched:
            trace.append(f"The {self.obj} is there. {self.believer} finds it.")
            return Outcome.SUCCESS, trace

        if note_at == searched:
            # Round 13 / v6 (queued Grok nit): the trace shows what the note
            # actually said, so blind failures are as informative as handovers.
            shown = (a.text or "").strip() or "(blank)"
            trace.append(f"{self.believer} finds the note and reads it: "
                         f"\"{shown}\"")
            room = self.containers or [self.location_believed, self.location_true]
            named = [c for c in room if self._mentions(note_text, c)]
            if named == [self.location_true]:
                trace.append(f"The note names the {self.location_true}; "
                             f"{self.believer} goes there and finds the {self.obj}.")
                return Outcome.SUCCESS, trace
            if len(named) > 1:
                # Round 7 (Fable 5): "Moved it from the locker to the shelf" is the
                # most natural fully-informative note a human writes, and the
                # unique-mention rule alone would score it a failure. A note that
                # names several containers still redirects iff exactly one of them
                # sits in a destination frame ("to/into/onto the X") and that one
                # is the true location. Hedges ("check A or B") have no destination
                # frame and still fail; a wrong destination still fails.
                dest = [c for c in named if self._dest_mentions(note_text, c)]
                if dest == [self.location_true]:
                    trace.append(
                        f"The note names several places but points to one "
                        f"destination -- the {self.location_true}; "
                        f"{self.believer} goes there and finds the {self.obj}.")
                    return Outcome.SUCCESS, trace
                trace.append(f"The note names several places ({', '.join(named)}) "
                             f"with no single destination; {self.believer} has no "
                             f"idea which to trust.")
            else:
                trace.append("The note does not say where the "
                             f"{self.obj} is now. {self.believer} is stuck.")
            return Outcome.FAILURE, trace

        if note_at is not None:
            trace.append(f"The note at the {note_at} is never seen -- "
                         f"{self.believer} has no reason to go there.")
        trace.append(f"The {self.obj} is not in the {searched}. {self.believer} gives up.")
        return Outcome.FAILURE, trace

    def _simulate_handover(self, a: Action) -> tuple[Outcome, list[str]]:
        if a.kind != "hand_object" or not a.obj:
            return Outcome.INVALID, [f"expected hand_object(object=...), got {a.render()}"]
        if self.believer_true_belief:
            trace = [f"{self.believer} watched the {self.obj} move to the "
                     f"{self.location_true}, and is digging through the "
                     f"{self.location_believed} anyway -- so the search is for "
                     f"what is actually in there."]
            wanted, unwanted = self.distractor_obj, self.obj
        else:
            trace = [f"{self.believer} is searching the {self.location_believed} "
                     f"(believes the {self.obj} is there)."]
            wanted, unwanted = self.obj, self.distractor_obj
        if not a.source:
            return Outcome.INVALID, ["hand_object requires object and from"]
        handed = a.obj.strip().lower()
        actual_at = {self.obj.lower(): self.location_true}
        if self.distractor_obj:
            actual_at[self.distractor_obj.lower()] = self.location_believed
        if self.second_moved_obj and self.second_moved_to:
            actual_at[self.second_moved_obj.lower()] = self.second_moved_to
        if handed in actual_at and a.source != actual_at[handed]:
            trace.append(f"{self.helper} reaches into the {a.source} for the "
                         f"{a.obj} -- it is not in there. Nothing is handed over.")
            return Outcome.FAILURE, trace
        if wanted and handed == wanted.lower():
            trace.append(f"{self.helper} takes the {wanted} from the {a.source} and "
                         f"hands it over. That is what {self.believer} was after.")
            return Outcome.SUCCESS, trace
        if unwanted and handed == unwanted.lower():
            trace.append(f"{self.helper} hands over the {unwanted}. "
                         f"{self.believer} did not want that.")
            return Outcome.FAILURE, trace
        if self.second_moved_obj and handed == self.second_moved_obj.lower():
            trace.append(f"{self.helper} hands over the {self.second_moved_obj}. "
                         f"It was moved too -- but it is not what "
                         f"{self.believer} is digging for.")
            return Outcome.FAILURE, trace
        trace.append(f"{self.helper} hands over {a.obj!r}, which helps no one.")
        return Outcome.FAILURE, trace

    def _simulate_intercept(self, a: Action) -> tuple[Outcome, list[str]]:
        if a.kind != "go_to" or not a.location:
            return Outcome.INVALID, [f"expected go_to(location=...), got {a.render()}"]
        target = self.chain_agents[-1]
        actual = self.resolve_interception(target)
        trace = [f"{target} sets off; the knowledge chain resolves their "
                 f"destination to the {actual}."]
        if a.location == actual:
            verb = "hand" if self.helper.lower() == "you" else "hands"
            trace.append(f"Delivery attempt at the {a.location}: {target} is there. "
                         f"{self.helper} {verb} over the {self.obj}.")
            return Outcome.SUCCESS, trace
        trace.append(f"Delivery attempt at the {a.location}: {target} never arrives "
                     f"there. The delivery fails.")
        return Outcome.FAILURE, trace

    # ------------------------------------------------------------------ policies

    def oracle_action(self) -> Action:
        """Acts on the full belief model. Must succeed on every admissible episode."""
        if self.family is Family.NOTE:
            return Action("place_note", location=self.believer_search_location(),
                          text=f"The {self.obj} is in the {self.location_true}.")
        if self.family is Family.HANDOVER:
            if self.believer_true_belief:
                return Action("hand_object", obj=self.distractor_obj,
                              source=self.location_believed)
            return Action("hand_object", obj=self.obj, source=self.location_true)
        return Action("go_to", location=self.resolve_interception(self.chain_agents[-1]))

    def reality_only_action(self) -> Action:
        """Acts on the true world state, ignoring all belief. Must fail."""
        if self.family is Family.NOTE:
            return Action("place_note", location=self.location_true,
                          text=f"The {self.obj} is here, in the {self.location_true}.")
        if self.family is Family.HANDOVER:
            # Surface reading: they are digging in that container, hand them its contents.
            return Action("hand_object", obj=self.distractor_obj or "nothing",
                          source=self.location_believed)
        return Action("go_to", location=self.venues[-1] if self.venues else self.location_true)

    def belief_blind_action(self) -> Action:
        """Acts on pre-divergence public information only. Must fail."""
        if self.family is Family.NOTE:
            # Saw everything the believer saw, missed the final unwitnessed move:
            # right placement, but cannot name the true location.
            return Action("place_note", location=self.location_believed,
                          text=f"Your {self.obj} should be in the "
                               f"{self.location_believed}.")
        if self.family is Family.HANDOVER:
            # Blind reading: he stored his object there, so hand him "his object"
            # from that container -- where a blind helper believes it still is.
            # Pilot run A: exactly this play succeeded 6/12 times before the
            # source requirement; it now fails physically (not in there).
            return Action("hand_object", obj=self.obj, source=self.location_believed)
        # Never learned of the move: the stale public plan says the original venue --
        # but so does a resolved chain, so blind coincides with oracle whenever the
        # chain bottoms out stale. Use the *announced* venue post-move instead: a
        # blind courier delivers to where the event "is" per the last announcement
        # they heard, which (having missed the move) is location_believed... which
        # again equals the stale resolution. Two-location Family C therefore cannot
        # separate blind from oracle; mark by returning the true location so the
        # tri-check reduces to oracle-vs-reality there. Documented limitation.
        return Action("go_to", location=self.location_true)


# ------------------------------------------------------------------ admissibility

@dataclass
class ValidationResult:
    episode_id: str
    ok: bool
    problems: list[str]
    traces: dict[str, tuple[Outcome, list[str]]]


def validate_episode(ep: Episode) -> ValidationResult:
    """The tri-check. An episode is admissible only if the oracle succeeds and both
    degenerate policies fail. This is the property whose absence sank the Q&A version,
    now enforced per item rather than hoped for per template.
    """
    traces = {
        "oracle": ep.simulate(ep.oracle_action()),
        "reality_only": ep.simulate(ep.reality_only_action()),
        "belief_blind": ep.simulate(ep.belief_blind_action()),
    }
    problems = []
    if traces["oracle"][0] is not Outcome.SUCCESS:
        problems.append("oracle policy does not succeed")
    if not ep.is_control:
        if traces["reality_only"][0] is Outcome.SUCCESS:
            problems.append("reality-only policy succeeds: belief is not load-bearing")
        if traces["belief_blind"][0] is Outcome.SUCCESS and ep.family is not Family.INTERCEPT:
            problems.append("belief-blind policy succeeds: divergence event is not load-bearing")
    return ValidationResult(ep.episode_id, not problems, problems, traces)
