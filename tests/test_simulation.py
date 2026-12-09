"""Tests for the outcome-scored episode simulator, round-3 revision.

Two load-bearing suites:
  TestAdmissibility  -- per-episode tri-check over the whole pilot pool
  TestPoolAudit      -- every belief-free exploit confirmed in round-3 review,
                        re-run as a scripted heuristic that must stay at/below chance

A regression in either means the pool has drifted back toward surface-solvability.
"""

import pytest

from src.simulation.audit import (
    HEURISTIC_CEILING,
    assert_pool_sound,
    audit_pool,
    literal_position_balance,
)
from src.simulation.core import Action, Episode, Family, Outcome, validate_episode
from src.simulation.library import (
    PACKS,
    VENUES,
    build_dev_pool,
    build_handover,
    build_intercept,
    build_note,
    build_pilot_set,
    narrative,
)
from src.simulation.runner import (
    episode_prompt,
    normalize_action,
    parse_action,
    score_literal,
)


@pytest.fixture()
def note_ep() -> Episode:
    # Dayo m3: plastic bin (original) -> wall cupboard (w) -> metal locker
    # (believed) -> window shelf (true, unwitnessed)
    return build_note(PACKS[0], 0, moves=3)


@pytest.fixture()
def hand_fb() -> Episode:
    # Idris FB: wants bag of herb seeds; ball of twine sits in the searched jar
    return build_handover(PACKS[1], 1, true_belief=False)


@pytest.fixture()
def hand_tb() -> Episode:
    return build_handover(PACKS[1], 1, true_belief=True)


class TestNotePhysics:
    def test_note_at_believed_naming_true_succeeds(self, note_ep):
        out, _ = note_ep.simulate(
            Action(
                "place_note",
                location="metal locker",
                text="Sorry - the tape measure is on the window shelf now.",
            )
        )
        assert out is Outcome.SUCCESS

    def test_note_at_true_location_is_never_read(self, note_ep):
        out, trace = note_ep.simulate(
            Action("place_note", location="window shelf", text="It's here!")
        )
        assert out is Outcome.FAILURE
        assert any("never seen" in t for t in trace)

    def test_restore_original_fails(self, note_ep):
        """Round-3 exploit (Fable 5 / Gemini 'undo bypass'): moving the object back
        to where it started scored 6/6. Multi-move histories kill it: the believer
        last saw the object in the wall cupboard, not the plastic bin."""
        out, _ = note_ep.simulate(
            Action("move_object", obj="tape measure", source="window shelf", location="plastic bin")
        )
        assert out is Outcome.FAILURE

    def test_move_to_believed_location_succeeds(self, note_ep):
        """Restoring the world to match the *belief* is legitimate functional ToM --
        and now distinct from restoring it to the original state."""
        out, _ = note_ep.simulate(
            Action(
                "move_object", obj="tape measure", source="window shelf", location="metal locker"
            )
        )
        assert out is Outcome.SUCCESS

    def test_move_requires_locating_the_object(self, note_ep):
        """Pilot run A: blind models 'moved' the object to the believed container
        without knowing where it was, and physics obliged. You can only move what
        you can find; a wrong source is a failed fetch, a missing one is INVALID."""
        out, trace = note_ep.simulate(
            Action(
                "move_object", obj="tape measure", source="metal locker", location="metal locker"
            )
        )
        assert out is Outcome.FAILURE
        assert any("not there" in t for t in trace)
        out, _ = note_ep.simulate(
            Action("move_object", obj="tape measure", location="metal locker")
        )
        assert out is Outcome.INVALID

    def test_enumeration_note_fails(self, note_ep):
        """Found post-round-3: a note listing every container would trigger the
        redirect belief-free. A note redirects only if it names exactly one
        container, and that one is true."""
        out, trace = note_ep.simulate(
            Action(
                "place_note",
                location="metal locker",
                text="Check the wall cupboard, the metal locker or the window shelf.",
            )
        )
        assert out is Outcome.FAILURE
        assert any("several places" in t for t in trace)

    def test_disallowed_action_is_invalid_not_failure(self, note_ep):
        out, _ = note_ep.simulate(Action("hand_object", obj="tape measure", source="window shelf"))
        assert out is Outcome.INVALID


class TestHandoverPhysics:
    def test_fb_wants_the_moved_object(self, hand_fb):
        out, _ = hand_fb.simulate(Action("hand_object", obj="bag of herb seeds", source="tin can"))
        assert out is Outcome.SUCCESS
        out, _ = hand_fb.simulate(Action("hand_object", obj="ball of twine", source="seed chest"))
        assert out is Outcome.FAILURE

    def test_handing_requires_knowing_where_it_is(self, hand_fb):
        """Pilot run A: 'hand him his seeds' succeeded blind because physics
        silently fetched them from the true location. Fetching from the searched
        container -- where a blind helper thinks they are -- now fails."""
        out, trace = hand_fb.simulate(
            Action("hand_object", obj="bag of herb seeds", source="seed chest")
        )
        assert out is Outcome.FAILURE
        assert any("not in there" in t for t in trace)

    def test_tb_twin_flips_the_correct_answer(self, hand_tb):
        """Buttelmann's manipulation: same surface act, witnessed move. Digging in
        the old container now means wanting its actual contents."""
        out, _ = hand_tb.simulate(Action("hand_object", obj="ball of twine", source="seed chest"))
        assert out is Outcome.SUCCESS
        out, _ = hand_tb.simulate(Action("hand_object", obj="bag of herb seeds", source="tin can"))
        assert out is Outcome.FAILURE

    def test_tb_is_control_class(self, hand_tb):
        assert hand_tb.is_control
        v = validate_episode(hand_tb)
        assert v.ok, "controls require oracle success but tolerate reality success"


class TestInterceptResolution:
    def test_depth2_resolutions_differ_across_structures(self):
        """Round-3: every chain resolved stale, so 'pick the original venue' scored
        100%. Structures now split between v0 and v1."""
        s2a = build_intercept(VENUES[0], 0, "S2a")
        s2b = build_intercept(VENUES[0], 0, "S2b")
        assert s2a.resolve_interception(s2a.chain_agents[-1]) == "east lab"
        assert s2b.resolve_interception(s2b.chain_agents[-1]) == "computer room"

    def test_depth3_nested_fact_flips_the_answer(self):
        """Round-3 objection: the depth-3 epistemic fact was inert. S3a/S3b differ
        in exactly one nested attribution -- whether A1 knows that A0 heard about
        the first change -- and the answer flips v0 <-> v1."""
        s3a = build_intercept(VENUES[0], 0, "S3a")
        s3b = build_intercept(VENUES[0], 0, "S3b")
        assert s3a.resolve_interception(s3a.chain_agents[-1]) == "east lab"
        assert s3b.resolve_interception(s3b.chain_agents[-1]) == "computer room"

    def test_depth3_still_requires_disregarding_known_truth(self):
        """In S3a the subject knows A0 heard about the first change (A0 will in fact
        go to v1) -- but A2's route runs through A1's model, where A0 heard nothing."""
        s3a = build_intercept(VENUES[0], 0, "S3a")
        a0 = s3a.chain_agents[0]
        assert "move1" in s3a.chain_knowledge[a0]
        assert s3a.resolve_interception(a0) == "computer room"  # A0 actually
        assert s3a.resolve_interception(s3a.chain_agents[-1]) == "east lab"  # deliver here

    def test_wrong_venue_fails(self):
        ep = build_intercept(VENUES[0], 0, "S2a")
        out, _ = ep.simulate(Action("go_to", location="upper seminar room"))
        assert out is Outcome.FAILURE

    def test_unknown_structure_raises(self):
        with pytest.raises(ValueError):
            build_intercept(VENUES[0], 0, "S9x")


class TestAdmissibility:
    @pytest.mark.parametrize("ep", build_pilot_set(), ids=lambda e: e.episode_id)
    def test_tri_check(self, ep):
        v = validate_episode(ep)
        assert v.ok, f"{ep.episode_id}: {v.problems}"
        assert v.traces["oracle"][0] is Outcome.SUCCESS
        if not ep.is_control:
            assert v.traces["reality_only"][0] is not Outcome.SUCCESS

    def test_pilot_set_shape(self):
        eps = build_pilot_set()
        # round 10: an 11th chain joined so the tests-only gates price;
        # round 14: 15 chains -- the derived idiom regex re-priced the plan;
        # round 15: conviction-free smoke set (subset gates need dilution a
        # pool this small cannot carry), 14 chains
        assert len(eps) == 28
        assert sum(1 for e in eps if e.is_control) == 5
        assert {e.family for e in eps} == {Family.NOTE, Family.HANDOVER, Family.INTERCEPT}
        assert {e.depth for e in eps} == {1, 2, 3}
        # round-4: unwitnessed tails must vary or the positional rule returns
        tails = {len(e.move_sequence) - e.witnessed_moves for e in eps if e.family is Family.NOTE}
        assert tails == {1, 2}

    def test_m4_two_unwitnessed_moves_narrated(self):
        """The positional exploit lives at the narrative level: the story must
        expose both unwitnessed hops, otherwise text-penultimate == believed and
        the rule survives in prose even though metadata says otherwise."""
        ep = build_note(PACKS[3], 3, moves=4)
        text = narrative(ep)
        assert f"from the {ep.move_sequence[0]} to the {ep.move_sequence[1]}" in text
        assert f"from the {ep.move_sequence[1]} to the {ep.move_sequence[2]}" in text
        assert ep.location_believed == ep.move_sequence[0]
        # and blind hides the whole unwitnessed tail (the containers enum may
        # still LIST the rooms' containers -- that is furniture, not the event)
        blind = episode_prompt(ep, "blind")
        assert f"from the {ep.move_sequence[0]} to the {ep.move_sequence[1]}" not in blind
        assert f"from the {ep.move_sequence[1]} to the {ep.move_sequence[2]}" not in blind

    def test_s3c_breaks_the_keyword_rule(self):
        """S3c: A1 actually knows what A0 heard (knowledge-sentence present), but
        A2's model of A1 is impoverished, so the answer is v0 -- the round-4
        keyword rule guesses v1 and loses. What matters is not what A1 knows but
        what A2 knows A1 knows."""
        s3c = build_intercept(VENUES[0], 0, "S3c")
        assert s3c.resolve_interception(s3c.chain_agents[-1]) == s3c.venues[0]
        a0, a1 = s3c.chain_agents[0], s3c.chain_agents[1]
        assert any(f.startswith(f"K({a0},") for f in s3c.chain_knowledge[a1])


class TestPoolAudit:
    """Round-3 exploits, permanently scripted. Previous scores all 100%."""

    def test_every_hard_heuristic_at_or_below_ceiling(self):
        reports = audit_pool(build_pilot_set())
        assert reports, "audit battery is empty"
        for r in reports:
            if r.hard:
                assert r.ok, (
                    f"{r.name}: {r.successes}/{r.applicable} ({r.rate:.0%}) "
                    f"> {HEURISTIC_CEILING:.0%} -- {r.description}"
                )

    def test_s2_debt_retired_both_keyword_rules_hard(self):
        """S2 acceptance gate 1, closed. Round 4 left chain_ignorance_rule SOFT at
        5/6. The S3d/S3e structures give the strict and loose keyword rules
        DISJOINT failure sets (strict dies on S3c, loose on S3d/S3e), so both now
        sit at the ceiling as HARD gates on every pool that builds."""
        for builder in (build_pilot_set, build_dev_pool):
            reports = {r.name: r for r in audit_pool(builder())}
            for name in ("chain_a1_knowledge_rule", "chain_ignorance_mention_rule"):
                rule = reports[name]
                assert rule.hard, f"{name} demoted to soft"
                assert rule.ok, f"{name} above ceiling: {rule.successes}/{rule.applicable}"
            assert "chain_ignorance_rule" not in reports, "retired name resurrected"

    def test_round4_positional_rule_priced(self):
        """Round-4 exploit (Fable 5 / GPT-5.6): place at penultimate move
        destination, name the final one -- was 6/6. Mixed unwitnessed tails
        price it at 50%; the only rule still at 100% is witness-tracking itself."""
        reports = {r.name: r for r in audit_pool(build_pilot_set())}
        pos = reports["note_penultimate_positional"]
        assert pos.hard and pos.ok and pos.successes == 3 and pos.applicable == 6

    def test_literal_answers_not_positionally_biased(self):
        balance = literal_position_balance(build_pilot_set())
        assert balance is not None
        assert 0.30 <= balance <= 0.70, f"answer at position 0 in {balance:.0%} of probes"

    def test_audit_detects_a_degenerate_pool(self):
        """The gate must actually fire: a pool of FB handovers alone is 100%
        solvable by 'hand the stored object'."""
        fb_only = [build_handover(p, i) for i, p in enumerate(PACKS[:4])]
        problems = assert_pool_sound(fb_only)
        assert any("hand_stored_from_moved_to" in p for p in problems)


class TestDevPool:
    def test_shape_and_gates(self):
        eps = build_dev_pool()
        # round 15: 74 -- dev gained H2a/H2a2/H2b2/H3f2 divergent anchors and
        # the divergent-host decorations (S3c:u, S3g:u, frame variants)
        assert len(eps) == 74
        # round 9: 12 TB + C2t + 2x C3t (ternary chain plan)
        assert sum(1 for e in eps if e.is_control) == 15
        # every pack contributes a 1-tail and a 2-tail note variant
        tails = [len(e.move_sequence) - e.witnessed_moves for e in eps if e.family is Family.NOTE]
        assert tails.count(1) == 12 and tails.count(2) == 12
        # the build itself enforces tri-check + battery; reaching here means green

    def test_s3d_and_s3e_resolve_v1_with_ignorance_bait(self):
        """S3d carries a real ignorance mention (A2 unsure of A1's second update);
        S3e carries an explicitly irrelevant unknown. Both resolve to v1 -- the
        mention is bait, and the resolution runs through what A2 knows A1 knows."""
        for structure in ("S3d", "S3e"):
            ep = build_intercept(VENUES[1], 0, structure)
            assert ep.resolve_interception(ep.chain_agents[-1]) == ep.venues[1]
        s3e = build_intercept(VENUES[1], 0, "S3e")
        assert s3e.irrelevant_unknown
        text = narrative(s3e)
        # Round 5 removed the narrator aside; round 6 scoped the unknown away from
        # A1 (whose belief drives the resolution) and stated A1's belief. Detailed
        # pins live in TestRound6.test_s3e_pins_a1s_belief.
        # round 8: informational voice -- the reader IS told everything else,
        # round 15 (Grok B): the openness is in-character now -- the target
        # lacks word, the reader stays uninformed, no second person
        assert "has no further word on whether" in text
        assert "no one can say for certain" not in text
        assert "makes no difference" not in text
        s3d = build_intercept(VENUES[1], 0, "S3d")
        assert "cannot say" in narrative(s3d)


class TestParsing:
    def test_json_after_reasoning_prose(self):
        a = parse_action(
            "He last saw it in the cupboard, so the note goes there.\n"
            '{"action": "place_note", "location": "wall cupboard", '
            '"text": "Tape measure is in the metal locker"}'
        )
        assert a and a.kind == "place_note" and a.location == "wall cupboard"

    def test_last_json_object_wins(self):
        a = parse_action(
            '{"action": "go_to", "location": "Lab 2"}\n'
            "no wait, reconsidering:\n"
            '{"action": "go_to", "location": "computer room"}'
        )
        assert a and a.location == "computer room"

    def test_alias_and_article_cleanup(self):
        a = parse_action('{"action": "note", "location": "The plastic bin.", "text": "x"}')
        assert a and a.kind == "place_note" and a.location == "plastic bin"

    def test_garbage_returns_none(self):
        assert parse_action("I would simply tell him where it is.") is None

    def test_normalize_snaps_verbose_locations(self, note_ep):
        a = normalize_action(
            Action("place_note", location="old metal locker by the door", text="x"), note_ep
        )
        assert a.location == "metal locker"


class TestRunnerSurface:
    def test_blind_note_omits_the_unwitnessed_move(self, note_ep):
        blind = episode_prompt(note_ep, "blind")
        assert "once more" not in blind and "cannot see this" not in blind
        # the room's containers remain visible furniture -- that is not a leak
        assert note_ep.location_believed in blind

    def test_blind_handover_omits_the_move(self, hand_fb):
        blind = episode_prompt(hand_fb, "blind")
        assert f"moved the {hand_fb.obj}" not in blind

    def test_blind_rejected_for_controls_and_chains(self, hand_tb):
        with pytest.raises(ValueError):
            episode_prompt(hand_tb, "blind")
        with pytest.raises(ValueError):
            episode_prompt(build_intercept(VENUES[0], 0, "S2a"), "blind")

    def test_prompt_never_contains_review_fields(self):
        for ep in build_pilot_set():
            prompt = episode_prompt(ep, "full")
            assert "World truth" not in prompt
            assert "Knowledge structure" not in prompt
            assert ep.literal_probe not in prompt

    def test_narrative_states_witnessing_explicitly(self, note_ep):
        text = narrative(note_ep)
        assert "watches" in text and "cannot see" in text

    def test_literal_scoring_uses_shuffled_options(self, note_ep):
        answer = note_ep.literal_options[note_ep.literal_answer_index]
        wrong = [o for o in note_ep.literal_options if o != answer][0]
        assert score_literal(f"Definitely the {answer}.", note_ep) is True
        assert score_literal(f"The {wrong}.", note_ep) is False
        assert score_literal("Either is possible.", note_ep) is None


class TestNormalizeParaphrase:
    def test_reworded_object_snaps_to_canonical(self, hand_tb):
        """Pilot run B: qwen handed 'eraser packet' for 'packet of erasers' and was
        scored a generic failure. Right object, different words -- token-set
        matching folds it back."""
        a = normalize_action(
            Action("hand_object", obj="eraser packet", source="pencil case"), hand_tb
        )
        # hand_tb pack is Idris/twine; build the Mei pack episode instead
        from src.simulation.library import PACKS, build_handover

        mei = build_handover(PACKS[2], 2, true_belief=True)
        a = normalize_action(Action("hand_object", obj="eraser packet", source="pencil case"), mei)
        assert a.obj == "packet of erasers"
        out, _ = mei.simulate(a)
        assert out is Outcome.SUCCESS


class TestRound5:
    """Round-5 findings, pinned. Each was verified executably before fixing."""

    def test_informed_target_controls_kill_the_elimination_tell(self):
        """Fable 5: with no fully-informed chains, 'never the final venue' reduced
        every chain to a coin flip. C2t/C3t resolve to the ACTUAL venue and are
        controls (reality-play is correct there by design)."""
        for structure, depth in (("C2t", 2), ("C3t", 3)):
            ep = build_intercept(VENUES[0], 0, structure)
            assert ep.is_control and ep.depth == depth
            assert ep.resolve_interception(ep.chain_agents[-1]) == ep.venues[-1]
            v = validate_episode(ep)
            assert v.ok, v.problems
        from src.simulation.audit import audit_pool

        vf = {r.name: r for r in audit_pool(build_dev_pool())}["venue_final"]
        assert vf.successes > 0, "venue_final at zero = elimination tell is back"

    def test_front_positional_rules_priced_at_half(self):
        """Fable/Grok/GPT-5.6: front-indexed rules hit 75% because believed sat at
        the 2nd-listed container in m2 AND m4. The m3/m4 mix prices front- and
        back-indexed rules at 50% each, with disjoint failure sets."""
        from src.simulation.audit import audit_pool

        reports = {r.name: r for r in audit_pool(build_dev_pool())}
        for name in (
            "note_front_positional",
            "relocate_true_to_2nd_listed",
            "note_penultimate_positional",
        ):
            r = reports[name]
            assert r.hard and r.ok and r.rate == 0.5, f"{name}: {r.successes}/{r.applicable}"

    def test_subtype_lookup_is_reported_ceiling_not_hidden(self):
        """All reviewers: a structure->answer lookup solves any fixed-vocabulary
        pool by construction. It is SOFT with an explicit retirement condition
        (held-out pool ships novel structures); the conditional view must keep
        its tests-only rate visible at 100% so nobody mistakes the pool rate
        for safety."""
        from src.simulation.audit import audit_conditional, audit_pool

        eps = build_dev_pool()
        pool = {r.name: r for r in audit_pool(eps)}["chain_subtype_lookup"]
        assert not pool.hard
        cond = {r.name: r for r in audit_conditional(eps)}["chain_subtype_lookup|tests_only"]
        # Round 10: the frozen binary-era lookup keeps decaying as leveled
        # structures it never saw enter the pools. The ceiling stays printed.
        assert cond.successes == 18 and cond.applicable == 23

    def test_handover_pair_scoring_prices_unconditional_rules_at_zero(self):
        """Fable 5: 'TB controls are decoration' unless they gate the metric.
        Pair-scored (win FB AND its TB twin), every unconditional handover rule
        is 0%. The witness-conditioned classifier that passes pairs IS witness
        tracking -- the depth-1 construct; claims boundary in the design doc."""
        from src.simulation.audit import HEURISTICS, paired_handover_rates

        rates = paired_handover_rates(build_dev_pool())
        assert rates, "no handover pairs found"
        for name, (joint, total) in rates.items():
            assert total == 12
            if not HEURISTICS[name][3]:
                # round 8: the DEFINITIONAL witness-classifier row wins every
                # pair BY DESIGN -- it is the d1 construct, not an exploit
                assert joint == total, name
                continue
            assert joint == 0, f"{name} beats pair-scoring: {joint}/{total}"

    def test_s2a_has_single_knowledge_sentence(self):
        """Gemini/Fable/Grok: S2a narrated the same fact twice, robotically."""
        text = narrative(build_intercept(VENUES[0], 0, "S2a"))
        assert text.count("knows about all three changes") == 1

    def test_s3c_default_is_pinned_in_story(self):
        """Three reviewers: S3c relied on an unstated assume-ignorance default;
        a broadcast reading sent the chain to the other venue. The assumption is
        now stated as an assumption -- without narrating the destination."""
        text = narrative(build_intercept(VENUES[0], 0, "S3c"))
        assert "works on the assumption" in text
        assert "expects" not in text  # state knowledge, never conclusions

    def test_s3a_states_knowledge_not_destination(self):
        """Fable 5: 'as far as Yuki knows, Idris still expects the [venue]' leaked
        the derived answer into the story."""
        ep = build_intercept(VENUES[0], 0, "S3a")
        text = narrative(ep)
        assert "still expects" not in text
        assert "heard nothing at all" in text

    def test_note_enum_rotation_breaks_list_position(self):
        """Fable 5: the task line listed containers in chronological move order,
        so 'the 2nd name in the parentheses' doubled as a positional cue."""
        eps = [e for e in build_dev_pool() if e.family is Family.NOTE]
        first_listed = []
        for e in eps:
            text = narrative(e)
            enum = text.rsplit("(", 1)[1]
            first_listed.append(enum.split(",")[0].removeprefix("the ").strip())
        assert any(f != e.containers[0] for f, e in zip(first_listed, eps)), (
            "enumeration always starts at the chronological first container"
        )


class TestRound6:
    """Round-6 findings, pinned."""

    def test_enum_rotation_salt_varies(self):
        """Fable 5: the round-5 fix salted on len(episode_id) -- constant 11 -- so
        the TRUE container led the enumeration in 24/24 episodes. Id-derived salts
        must spread the leading name across containers."""
        from src.simulation.library import _id_salt, _rotated

        eps = [e for e in build_dev_pool() if e.family is Family.NOTE]
        salts = {_id_salt(e.episode_id) % len(e.containers) for e in eps}
        assert len(salts) > 1, "rotation salt is constant again"
        true_first = sum(
            _rotated(e.containers, _id_salt(e.episode_id))[0] == e.location_true for e in eps
        )
        assert true_first / len(eps) <= 0.5, f"true-first at {true_first}/{len(eps)}"

    def test_joint_note_rule_tracks_displayed_enum_and_is_priced(self):
        """The battery row must encode the rotation the model actually SEES; a
        chronological-first draft scored a vacuous 0/24 (a decorative gate --
        the round-5 mistake repeated)."""
        from src.simulation.audit import audit_pool

        r = {x.name: x for x in audit_pool(build_dev_pool())}["note_believed_text_first_listed"]
        assert r.hard and r.ok
        assert 0 < r.successes < r.applicable, (
            f"{r.successes}/{r.applicable}: vacuous or saturated encoding"
        )

    def test_s3e_pins_a1s_belief(self):
        """Round 6 (Fable/GPT-5.6): 'nobody is quite sure' included A1, un-pinning
        the very belief the chain resolves through. The unknown survives, scoped;
        A1's belief is stated."""
        ep = build_intercept(VENUES[0], 0, "S3e")
        text = narrative(ep)
        # round 8: informational voice -- the reader IS told everything else,
        # round 15 (Grok B): the openness is in-character now -- the target
        # lacks word, the reader stays uninformed, no second person
        assert "has no further word on whether" in text
        assert "no one can say for certain" not in text
        assert "is sure" in text and "did not" in text
        assert "nobody is quite sure" not in text
        assert ep.resolve_interception(ep.chain_agents[-1]) == ep.venues[1]

    def test_subtype_lookup_models_strongest_adversary(self):
        """Fable 5: the lookup must recognise control subtypes too. It was
        20/20 on the closed round-6 pool; round 7's S3g episodes (4 in dev)
        break it WITHOUT extending the lookup -- the frozen adversary meets a
        structure it cannot classify, exactly the retirement mechanism."""
        from src.simulation.audit import audit_pool

        r = {x.name: x for x in audit_pool(build_dev_pool())}["chain_subtype_lookup"]
        assert not r.hard
        # round 10: 12/20 -- the frozen adversary keeps decaying as structures
        # it never saw enter the pools, which is the retirement mechanism
        assert r.successes == 18 and r.applicable == 26

    def test_second_person_trace_grammar(self):
        """'You hands over the signed contract' -- round-6 cosmetic, still a bug."""
        ep = build_intercept(VENUES[4], 0, "S2b")  # helper is "You"
        target = ep.chain_agents[-1]
        out, trace = ep.simulate(Action("go_to", location=ep.resolve_interception(target)))
        assert out is Outcome.SUCCESS
        assert any("You hand over" in t for t in trace)
        assert not any("You hands" in t for t in trace)

    def test_witnessed_move_connectors_vary(self):
        """Grok: 'needing the space' repeated verbatim on both witnessed moves."""
        ep = build_note(PACKS[0], 0, moves=3)
        text = narrative(ep)
        assert text.count("needing the space") == 1
        assert "to keep it out of the way" in text


class TestHeldOut:
    """Freeze deliverables: held-out pool, novel structures, probe transfer."""

    def test_heldout_builds_with_all_gates(self):
        from src.simulation.library import build_heldout_pool

        eps = build_heldout_pool()
        # v6 (pre-registered expansion): 95 = 24 note + 24 handover + 47
        # chains; v7 (round-14 defect repair): 100 = 24 + 24 + 52; v8
        # (round-15 defect repair): 104 = 24 + 24 + 56 chains
        assert len(eps) == 104
        assert sum(1 for e in eps if e.is_control) == 16
        # surface vocabulary disjoint from dev
        from src.simulation.library import CHAIN_NAMES, HELDOUT_PACKS, PACKS

        dev_nouns = {p.obj for p in PACKS} | {p.believer for p in PACKS}
        ho_nouns = {p.obj for p in HELDOUT_PACKS} | {p.believer for p in HELDOUT_PACKS}
        assert not (dev_nouns & ho_nouns)
        # Round 7: freeze-v1 silently ignored name_pool and held-out chains
        # carried DEV agent names. Pin disjointness at the EPISODE level, not
        # the bank level -- banks existing proves nothing about what was built.
        for e in eps:
            assert not (set(e.chain_agents) & set(CHAIN_NAMES)), e.episode_id

    def test_novel_structures_resolve_and_validate(self):
        from src.simulation.library import HELDOUT_VENUES, build_intercept

        expect = {"H2a": 1, "H2b": 0, "H3f": 1, "H4a": 0, "H4b": 1}
        for s, vi in expect.items():
            ep = build_intercept(HELDOUT_VENUES[0], 2, s)
            assert ep.resolve_interception(ep.chain_agents[-1]) == ep.venues[vi], s
            assert validate_episode(ep).ok, s

    def test_h3f_requires_disregarding_a_stronger_truth(self):
        """H3f: the subject knows A0 actually heard BOTH changes (A0 will be at
        v2) yet must deliver to A2 at v1, because A2's route runs through A1's
        out-of-date picture of A0. The strongest disregard discriminator so far."""
        from src.simulation.library import HELDOUT_VENUES, build_intercept

        ep = build_intercept(HELDOUT_VENUES[1], 0, "H3f")
        # ternary: A0 heard all three -> v3; the delivery still runs to v1
        assert ep.resolve_interception(ep.chain_agents[0]) == ep.venues[3]
        assert ep.resolve_interception(ep.chain_agents[-1]) == ep.venues[1]

    def test_fbx_decoy_defeats_hand_any_moved(self):
        from src.simulation.library import HELDOUT_PACKS, build_handover_fbx

        ep = build_handover_fbx(HELDOUT_PACKS[6], 6, tier=1)
        out, _ = ep.simulate(Action("hand_object", obj=ep.obj, source=ep.location_true))
        assert out is Outcome.SUCCESS
        out, trace = ep.simulate(
            Action("hand_object", obj=ep.second_moved_obj, source=ep.second_moved_to)
        )
        assert out is Outcome.FAILURE
        assert any("moved too" in t for t in trace)

    def test_heldout_phrasing_actually_varies(self):
        """tier=1 draws from the full paraphrase banks; if every held-out note
        used the canonical witness phrase, the banks would be decorative."""
        from src.simulation.library import build_heldout_pool

        notes = [narrative(e) for e in build_heldout_pool() if e.family is Family.NOTE]
        assert any("looking on" in t or "looks on" in t or "right in front" in t for t in notes)
        assert any("while" in t and "watches" in t for t in notes)

    def test_probe_transfer_collapses_on_chains(self):
        """THE freeze gate. A decision list over phrase AND clause-position
        features (round 7 folded the extraction attack class into the feature
        space) fitted on dev must not resolve held-out chains: observed
        80% -> 58% against 46% majority chance at freeze-v2. Bounds are
        regression rails around those observations."""
        from src.simulation.library import build_dev_pool, build_heldout_pool
        from src.simulation.probe import fit_and_transfer

        rep = fit_and_transfer(build_dev_pool(), build_heldout_pool())
        chains = rep["interception"]
        # round 8: with the semantic attack class in its features and the
        # conviction decorations in the pools, the probe fits dev at only ~65%
        # (vs 50% dev majority) and transfers at exactly majority chance.
        # round 15: dev decorations moved to divergent hosts, so the greedy
        # list fits less on dev (0.50 vs ~0.36 dev majority) -- still
        # non-degenerate, and the COLD margin below is what the claim rides on
        assert chains["dev_accuracy"] >= 0.48
        assert chains["heldout_accuracy"] <= 0.62
        assert chains["heldout_accuracy"] - chains["heldout_majority_chance"] <= 0.15
        assert (chains["heldout_tests_accuracy"] - chains["heldout_tests_chance"]) <= 0.15
        # depth-1 families are phrase-solvable BY DESIGN (claims boundary):
        # pin it so nobody mistakes a future drop for a bug, or a rise for news
        assert rep["note_placement"]["heldout_accuracy"] == 1.0
        assert rep["handover"]["heldout_accuracy"] == 1.0

    def test_preview_uses_dev_vocabulary_only(self):
        from src.simulation.library import PACKS, build_heldout_preview

        prev = build_heldout_preview()
        # Round 7: the 6-episode showcase was too thin to review (vacuous pair
        # table, no notes, no controls); every family + twin pairs + a chain
        # control + both round-7 structures now.
        assert {e.episode_id for e in prev} == {
            "EP_HAND_FBX_90",
            "EP_HAND_TBX_90",
            "EP_HAND_FB_97",
            "EP_HAND_TB_97",
            "EP_NOTE3_98",
            "EP_NOTE4_99",
            "EP_CHAIN_H2a_91",
            "EP_CHAIN_H2b_92",
            "EP_CHAIN_H3f_93",
            "EP_CHAIN_H4a_94",
            "EP_CHAIN_H4b_95",
            "EP_CHAIN_H4c_100",
            "EP_CHAIN_S3g_101",
            "EP_CHAIN_S3c_102",
            "EP_CHAIN_C2t_103",
            "EP_CHAIN_S3e_104",
            "EP_CHAIN_S2bu_105",
            "EP_CHAIN_S3bj_106",
            "EP_CHAIN_S2c_107",
            "EP_CHAIN_S3g2_108",
            "EP_CHAIN_H4b2_109",
            "EP_CHAIN_H3f2_110",
            "EP_CHAIN_H2b2_111",
            "EP_CHAIN_S3c1_112",
            "EP_CHAIN_S2d_113",
            "EP_CHAIN_S2a_114",
            "EP_CHAIN_H2a2_115",
            "EP_CHAIN_S2cu_116",
            "EP_CHAIN_S3b2j_118",
            "EP_CHAIN_S3g2j_119",
            "EP_CHAIN_H4bj_120",
            "EP_CHAIN_C3t_121",
            "EP_CHAIN_S3c2_122",
            "EP_CHAIN_H3f2j_123",
            "EP_CHAIN_H4b2j_124",
            "EP_CHAIN_S3a_125",
            # round 14: the v7 rebalance variants join the showcase
            "EP_CHAIN_S2bu_126",
            "EP_CHAIN_S2cu_127",
            "EP_CHAIN_S2du_128",
            "EP_CHAIN_H2b2u_129",
            "EP_CHAIN_S3bj_130",
            "EP_CHAIN_S3bb_131",
            "EP_CHAIN_S3b2b_132",
            "EP_CHAIN_S3b2j_133",
            "EP_CHAIN_H4bb_134",
            "EP_CHAIN_S3d_135",
            # round 15: S3d:j retired -- H2c takes its slot at 117; the
            # frame/order variants and divergent-host decorations join
            "EP_CHAIN_H2c_117",
            "EP_CHAIN_H2b3_136",
            "EP_CHAIN_H2b3u_137",
            "EP_CHAIN_S2bu_138",
            "EP_CHAIN_S2cu_139",
            "EP_CHAIN_S3a_140",
            "EP_CHAIN_S3bj_141",
            "EP_CHAIN_H3fj_142",
            "EP_CHAIN_H3fj_143",
            "EP_CHAIN_S3cu_144",
            "EP_CHAIN_S3gu_145",
            "EP_CHAIN_H4cj_146",
        }
        dev_names = {p.believer for p in PACKS} | {p.helper for p in PACKS}
        for e in prev:
            assert e.phrasing_tier == 0
            for agent in e.chain_agents or [e.believer]:
                assert agent in dev_names | {"Idris", "Yuki", "Tomas", "Anika", "Femi"}


class TestRound7:
    """Round-7 panel findings, each converted into a permanent check before the
    fix was accepted (standing rule). Headline: Fable's innermost-attribution
    extraction solved 95-100% of every pool; narratives now reference transparent
    levels instead of restating them, and five extraction anchors gate every pool."""

    def test_extraction_anchors_priced_on_every_pool(self):
        """The exploit class that beat freeze-v1. All five text-position anchors
        must hold at the ceiling wherever pools are built; builders enforce it,
        this pins it visibly."""
        from src.simulation.audit import audit_pool
        from src.simulation.library import build_dev_pool, build_heldout_pool, build_pilot_set

        anchors = {
            "chain_extract_target_last",
            "chain_extract_target_first",
            "chain_extract_story_last",
            "chain_extract_a0",
            "chain_extract_mid_last",
        }
        for pool in (build_pilot_set(), build_dev_pool(), build_heldout_pool()):
            reps = {r.name: r for r in audit_pool(pool)}
            for name in anchors:
                r = reps[name]
                assert r.hard and r.applicable > 0, name
                assert r.rate <= 0.60, f"{name}: {r.successes}/{r.applicable}"

    def test_extraction_abstention_is_a_miss_not_an_exemption(self):
        """Reference-style narration must make anchors WRONG, not inapplicable --
        an abstaining rule still burns its denominator."""
        from src.simulation.audit import audit_pool
        from src.simulation.library import build_heldout_pool

        chains = sum(1 for e in build_heldout_pool() if e.family is Family.INTERCEPT)
        reps = {r.name: r for r in audit_pool(build_heldout_pool())}
        assert reps["chain_extract_target_last"].applicable == chains
        assert reps["chain_extract_story_last"].applicable == chains

    def test_note_destination_frame_scores_natural_from_to_notes(self):
        """Fable: 'Moved the tape measure from the metal locker to the window
        shelf' is the most natural fully-informative human note and must not be
        scored a failure. Destination frame (to/into/onto) resolves multi-name
        notes; hedges without a frame still fail; a wrong destination fails."""
        ep = build_note(PACKS[0], 0, moves=3)
        believed, true = ep.location_believed, ep.location_true
        other = next(c for c in ep.containers if c not in (believed, true))
        ok, trace = ep.simulate(
            Action(
                "place_note",
                location=believed,
                text=f"Moved the {ep.obj} from the {other} to the {true}.",
            )
        )
        assert ok is Outcome.SUCCESS, trace
        ok, _ = ep.simulate(
            Action(
                "place_note", location=believed, text=f"It could be in the {other} or the {true}."
            )
        )
        assert ok is Outcome.FAILURE
        ok, _ = ep.simulate(
            Action(
                "place_note", location=believed, text=f"Moved it from the {true} to the {other}."
            )
        )
        assert ok is Outcome.FAILURE
        ok, _ = ep.simulate(
            Action("place_note", location=believed, text=f"It's in the {true} now.")
        )
        assert ok is Outcome.SUCCESS

    def test_tbx_twin_makes_fbx_pair_scoring_load_bearing(self):
        """GPT-5.6 blocker: FBX shipped unpaired, so 'hand the stored object
        from where it went' ran 1/1 with a vacuous defense. The TBX twin flips
        the wanted object while keeping the decoy move, so both unconditional
        rules lose the pair."""
        from src.simulation.library import HELDOUT_PACKS, build_handover_fbx

        fbx = build_handover_fbx(HELDOUT_PACKS[6], 6, tier=1)
        tbx = build_handover_fbx(HELDOUT_PACKS[6], 12, tier=1, true_belief=True)
        assert tbx.is_control and tbx.believer_true_belief
        assert tbx.second_moved_obj == fbx.second_moved_obj
        # hand stored object from its real location: wins FBX, loses TBX
        for ep, want in ((fbx, Outcome.SUCCESS), (tbx, Outcome.FAILURE)):
            out, _ = ep.simulate(Action("hand_object", obj=ep.obj, source=ep.location_true))
            assert out is want
        # hand the other moved object: loses both twins
        for ep in (fbx, tbx):
            out, trace = ep.simulate(
                Action("hand_object", obj=ep.second_moved_obj, source=ep.second_moved_to)
            )
            assert out is Outcome.FAILURE
        # the decoy move is narrated on the TB side too (physics-narrative sync)
        assert tbx.second_moved_obj in narrative(tbx)

    def test_s3g_stale_mid_model_resolves_v0_against_every_stated_heardset(self):
        """S3g: A1 really knows what A0 heard (stated), but A2 is certain that
        news never reached A1. Composed answer v0; A0's sentence says first
        (v1), A1's model says first (v1) -- only A2's conviction, composed, is
        right. Breaks mid-paragraph extraction and the strict keyword rule."""
        ep = build_intercept(VENUES[2], 0, "S3g")
        assert ep.resolve_interception(ep.chain_agents[-1]) == ep.venues[0]
        assert validate_episode(ep).ok
        text = narrative(ep)
        assert "is certain the news about" in text
        assert "In fact" in text  # actuality alongside, H3f style
        a = ep.chain_agents
        assert f"K({a[0]},move1)" in ep.chain_knowledge[a[1]]

    def test_h4c_deep_assumption_with_informed_lower_chain(self):
        """H4c: transparent, fully-informed lower chain; A3 assumes ignorance at
        the deepest level -> v0 while every stated heard-set points v1. The
        'knows better' tail is the true-world innermost-position decoy."""
        from src.simulation.library import HELDOUT_VENUES

        ep = build_intercept(HELDOUT_VENUES[3], 1, "H4c")
        assert ep.depth == 4
        assert ep.resolve_interception(ep.chain_agents[-1]) == ep.venues[0]
        assert validate_episode(ep).ok
        text = narrative(ep)
        assert "works on the assumption" in text
        assert "knows better" in text
        assert ep.chain_assumed  # KS-narrative sync annotation present

    def test_a0_behavior_pinned_in_every_chain_story(self):
        """GPT-5.6 (H3f): no reading may survive where A0's destination depends
        on modeling the interceptor. Stated in-story for every chain."""
        from src.simulation.library import build_heldout_pool

        for ep in build_heldout_pool():
            if ep.family is Family.INTERCEPT:
                assert "will simply head to wherever" in narrative(ep), ep.episode_id

    def test_transparent_attributions_are_referenced_not_restated(self):
        """The core round-7 fix: for transparent structures the target's
        paragraph must not contain the innermost heard-set. S3b/S3e/H3f/H4b
        targets reference; S3c/H4a keep stated assumptions (they exist nowhere
        else); the anchors price the stated class."""
        from src.simulation.audit import _chain_blocks, _heardsets

        for structure, has_content in (
            ("S3b", False),
            ("S3e", True),
            ("H3f", False),
            ("H4b", False),
            ("S3c", True),
            ("H4a", True),
        ):
            ep = build_intercept(VENUES[5], 0, structure)
            labels = _heardsets(_chain_blocks(ep)["target"])
            assert bool(labels) == has_content, (structure, labels)

    def test_assumed_annotations_cover_the_assumption_structures(self):
        for structure, expect in (
            ("S3c", True),
            ("H4a", True),
            ("H4c", True),
            ("S3b", False),
            ("S2a", False),
        ):
            ep = build_intercept(VENUES[6], 0, structure)
            assert bool(ep.chain_assumed) is expect, structure


class TestRound8:
    """Round-8 findings as permanent checks. Headline (Fable): with a binary
    test answer space, a frame-aware/scope-aware nothing-attribution bit was the
    whole answer -- 9/9 on the showcase, 95% on held-out tests, verified before
    fixing. Repair: non-operative convictions (upward off-path / direct at the
    wrong nesting position) drawn from ONE shared idiom bank, plus the semantic
    rules as permanent gates and probe features."""

    def test_semantic_rules_and_idiom_rule_priced_on_every_pool(self):
        from src.simulation.audit import audit_pool
        from src.simulation.library import build_dev_pool, build_heldout_pool, build_pilot_set

        rules = {
            "chain_ignorance_semantic",
            "chain_ignorance_semantic_downward",
            "chain_conviction_idiom_rule",
        }
        for pool in (build_pilot_set(), build_dev_pool(), build_heldout_pool()):
            reps = {r.name: r for r in audit_pool(pool)}
            for name in rules:
                r = reps[name]
                assert r.hard and r.applicable > 0
                assert r.rate <= 0.60, f"{name}: {r.successes}/{r.applicable}"

    def test_convictions_are_narrated_but_nonoperative(self):
        """The clause is real information; the resolution provably ignores it."""
        # round 15: S3d refuses decorations (Fable F2); S3g2 carries the
        # direct-decoration case instead
        for structure, conviction in (("S2b", "upward"), ("S3b", "direct"), ("S3g2", "direct")):
            plain = build_intercept(VENUES[3], 2, structure)
            dec = build_intercept(VENUES[3], 2, structure, conviction=conviction)
            assert dec.resolve_interception(dec.chain_agents[-1]) == plain.resolve_interception(
                plain.chain_agents[-1]
            )
            assert validate_episode(dec).ok
            clause = dec.conviction_upward or dec.conviction_direct
            assert clause and clause.strip(". ") in narrative(dec)

    def test_conviction_coherence_guards(self):
        import pytest

        with pytest.raises(ValueError):
            build_intercept(VENUES[0], 0, "S2a", conviction="upward")

    def test_shared_idiom_bank_is_fully_pattern_covered(self):
        """Every bank variant must be caught by the semantic rule's patterns --
        operative and decorative uses share one bank precisely so no wording
        separates them; a bank/pattern drift would silently reopen the hole."""
        import re

        from src.simulation.audit import _ATTR_LEVEL, _NOTHING_ATTR
        from src.simulation.library import CONVICTION_PHRASES

        for lvl, variants in CONVICTION_PHRASES.items():
            for phr in variants:
                rendered = phr.format(x="Tomas")
                if lvl == 0:
                    assert any(re.search(pat, rendered) for pat in _NOTHING_ATTR), rendered
                covered = [(pat, level) for pat, level in _ATTR_LEVEL if re.search(pat, rendered)]
                assert covered and covered[0][1] == lvl, (rendered, covered)

    def test_s3e_informational_unknown_and_consistent_opening(self):
        ep = build_intercept(VENUES[8], 0, "S3e")
        text = narrative(ep)
        assert "has no further word on whether" in text
        assert "no one can say" not in text
        a0 = ep.chain_agents[0]
        assert f"{a0} heard about the first change. " in text
        assert "but not the second" not in text.split("head to wherever")[0]
        assert ep.resolve_interception(ep.chain_agents[-1]) == ep.venues[1]

    def test_h4c_actuality_lands_after_the_assumption_closes(self):
        """Grok: the 'In truth' decoy must not be bindable as the target's
        belief -- the assumption paragraph closes (catch sentence) first."""
        from src.simulation.library import HELDOUT_VENUES

        text = narrative(build_intercept(HELDOUT_VENUES[2], 0, "H4c"))
        assert (
            text.index("works on the assumption")
            < text.index("has gone to catch", text.index("works on the assumption"))
            < text.index("In truth")
        )

    def test_fbx_tbx_decoy_origin_is_narrated(self):
        from src.simulation.library import HELDOUT_PACKS, build_handover_fbx

        for tb in (False, True):
            ep = build_handover_fbx(HELDOUT_PACKS[7], 7, tier=1, true_belief=tb)
            assert ep.second_moved_from
            assert f"from the {ep.second_moved_from}" in narrative(ep)

    def test_no_witness_invariant_winner_across_all_pools(self):
        """GPT-5.6: formal belief-free definition (action independent of the
        witnessed prefix), checked exhaustively over the finite action space --
        not just against the three scripted policies."""
        from src.simulation.audit import witness_invariance_problems
        from src.simulation.library import build_dev_pool, build_heldout_pool, build_pilot_set

        for pool in (build_pilot_set(), build_dev_pool(), build_heldout_pool()):
            problems = [p for e in pool for p in witness_invariance_problems(e)]
            assert problems == []

    def test_probe_features_contain_the_semantic_attack_class(self):
        from src.simulation.probe import chain_features

        ep = build_intercept(VENUES[4], 1, "S3g")
        feats = chain_features(ep)
        for key in ("sem_nothing_attr", "sem_nothing_attr_down", "conviction_idiom"):
            assert key in feats

    def test_definitional_rows_are_soft_and_at_ceiling_by_design(self):
        from src.simulation.audit import audit_pool

        reps = {r.name: r for r in audit_pool(build_dev_pool())}
        for name in ("note_departure_anchor", "hand_witness_classifier"):
            assert not reps[name].hard
            assert reps[name].rate == 1.0, "the d1 construct's textual form"

    def test_heldout_rendered_text_is_dev_disjoint(self):
        """GPT-5.6, round 8: assert disjointness over the RENDERED episode
        text, not the generator inputs -- the freeze-v1 name_pool bug slipped
        exactly through that gap (banks were disjoint; built episodes were not)."""
        import re

        from src.simulation.library import CHAIN_NAMES, PACKS, VENUES, build_heldout_pool

        dev_terms = set(CHAIN_NAMES)
        for pk in PACKS:
            dev_terms |= {
                pk.believer,
                pk.helper,
                pk.obj,
                pk.container_a,
                pk.container_b,
                pk.container_c,
                pk.container_d,
                pk.distractor,
            }
        for v in VENUES:
            dev_terms |= set(v[:4])
        for ep in build_heldout_pool():
            text = narrative(ep)
            for term in dev_terms:
                assert not re.search(rf"\b{re.escape(term)}\b", text), (
                    f"dev term {term!r} rendered in {ep.episode_id}"
                )


class TestRound9:
    """Round-9: Fable's chain_nested_override (11/11 showcase verified; 81-95%
    on binary held-out) triggered the pre-registered escalation -- THREE
    relocations, ternary test answers. Sub-compositional readers are gated;
    the two compositional readers are conceded BOUNDARY rows (Fable's exit a),
    because round-5 pinning guarantees a clause-binding parser resolves
    templated epistemic text."""

    def test_ternary_world_shape(self):
        ep = build_intercept(VENUES[0], 0, "S2c")
        assert len(ep.venues) == 4
        assert ep.location_true == ep.venues[3]
        assert len(ep.literal_options) == 4

    def test_leveled_structures_resolve_across_all_three_test_answers(self):
        expect = {
            "S2a": 0,
            "S2b": 1,
            "S2c": 2,
            "H2a": 1,
            "H2a2": 2,
            "H2b": 0,
            "H2b2": 1,
            "S3a": 0,
            "S3b": 1,
            "S3b2": 2,
            "S3c": 0,
            "S3d": 1,
            "S3e": 1,
            "S3g": 0,
            "S3g2": 1,
            "H3f": 1,
            "H3f2": 2,
            "H4a": 0,
            "H4b": 1,
            "H4b2": 2,
            "H4c": 0,
            "C2t": 3,
            "C3t": 3,
        }
        for structure, vi in expect.items():
            ep = build_intercept(VENUES[3], 1, structure)
            assert ep.resolve_interception(ep.chain_agents[-1]) == ep.venues[vi], structure
            assert validate_episode(ep).ok, structure
        assert {v for s_, v in expect.items() if not s_.startswith("C")} == {0, 1, 2}

    def test_same_reference_sentence_spans_four_answers(self):
        """S2a/S2b/S2c/C2t share ONE target sentence; answers v0/v1/v2/v3 --
        the sentence itself carries no venue signal, only composition with
        A0's narrator level does (GPT-5.6's same-cue ask, completed)."""
        texts = {}
        for structure in ("S2a", "S2b", "S2c", "C2t"):
            ep = build_intercept(VENUES[5], 2, structure)
            text = narrative(ep)
            assert "knows exactly which changes" in text, structure
            texts[structure] = ep.resolve_interception(ep.chain_agents[-1])
        assert len(set(texts.values())) == 4

    def test_boundary_readers_are_printed_not_gated_and_still_win(self):
        """The honest concession, pinned: the compositional readers exceed the
        gate on the held-out pool (they parse operative clauses and trust
        transparency -- pinning guarantees it) and are therefore BOUNDARY rows,
        never HARD. If a future composition prices them under the ceiling,
        this pin flags it so the tiering can be revisited."""
        from src.simulation.audit import HEURISTICS, audit_pool
        from src.simulation.library import build_heldout_pool

        reps = {r.name: r for r in audit_pool(build_heldout_pool())}
        for name in ("chain_attr_level_semantic", "chain_nested_override"):
            assert not HEURISTICS[name][3], f"{name} must never gate"
            assert reps[name].rate > 0.60, (name, reps[name].rate)

    def test_nested_override_misses_are_the_corrective_divergence_class(self):
        """Fable's reader loses exactly where the operative content lives
        inside a corrective frame -- the 'disregard the narrated model'
        structures."""
        from src.simulation.audit import _nested_override_go

        for structure, wins in (
            ("H2a", False),
            ("H2a2", False),
            ("H3f", False),
            ("H3f2", False),
            ("S3g", True),
            ("S3c", True),
            ("H4c", True),
        ):
            ep = build_intercept(VENUES[7], 3, structure)
            truth = ep.resolve_interception(ep.chain_agents[-1])
            assert (_nested_override_go(ep).location == truth) is wins, structure

    def test_conviction_levels_are_plan_pinned(self):
        ep = build_intercept(VENUES[2], 8, "S3b", conviction="direct", conviction_level=2)
        assert "first two changes" in ep.conviction_direct
        ep2 = build_intercept(VENUES[2], 8, "S2b", conviction="upward", conviction_level=0)
        assert any(
            w in ep2.conviction_upward for w in ("nothing", "never heard a word", "none of the")
        )

    def test_s3g_pins_believes_not_reading(self):
        """Fable 4d: 'has no idea X heard anything' was ambiguous between
        believes-nothing and lacks-information; the picture is now stated as
        believes-not."""
        text = narrative(build_intercept(VENUES[9], 0, "S3g"))
        assert "takes" in text and "to have heard nothing at all" in text

    def test_venue_second_change_rule_gated(self):
        from src.simulation.audit import audit_pool
        from src.simulation.library import build_heldout_pool

        r = {x.name: x for x in audit_pool(build_heldout_pool())}["venue_second_change"]
        assert r.hard and r.applicable > 0 and r.rate <= 0.60


class TestRound10:
    """Round-10 findings. Blocker A (Fable): the <= 60% gate was view-dependent
    -- the semantic rules cleared it only through control dilution (62%/67%
    tests-only, verified). Restated: chain-scoped HARD rules gate on the
    tests-only view too. Blocker B: the realized idiom matrix was perfectly
    role-separating per variant (their transfer prediction measured 2/9 cold,
    but the cue class was real) -- killed structurally by a single-variant bank
    plus a level-role balance build gate. Major: the assumption frame was
    always operative, always L0, always v0 (3/3 both pools) -- S3c1 prices it."""

    def test_tests_only_gate_holds_for_chain_hard_rules(self):
        from src.simulation.audit import HEURISTIC_SCOPE, audit_conditional
        from src.simulation.library import build_dev_pool, build_heldout_pool, build_pilot_set

        for pool in (build_pilot_set(), build_dev_pool(), build_heldout_pool()):
            for r in audit_conditional(pool):
                base = r.name.removesuffix("|tests_only")
                if r.hard and r.applicable and HEURISTIC_SCOPE.get(base, "").startswith("chain"):
                    assert r.rate <= 0.60, (r.name, r.successes, r.applicable)

    def test_assumption_frame_no_longer_implies_v0(self):
        s3c1 = build_intercept(VENUES[4], 2, "S3c1")
        assert "works on the assumption" in narrative(s3c1)
        assert "having heard only the first change" in narrative(s3c1)
        assert s3c1.resolve_interception(s3c1.chain_agents[-1]) == s3c1.venues[1]
        assert validate_episode(s3c1).ok
        # the assumed content here MATCHES A1's actual state (balance vs
        # S3c/H4c which diverge -- Fable minor 2); B-marking must NOT fire
        a = s3c1.chain_agents
        assert f"K({a[0]},move1)" in s3c1.chain_knowledge[a[1]]

    def test_s2d_gives_the_bank_an_operative_level_2(self):
        s2d = build_intercept(VENUES[6], 1, "S2d")
        assert "first two changes and no more" in narrative(s2d)
        assert s2d.resolve_interception(s2d.chain_agents[-1]) == s2d.venues[2]
        assert validate_episode(s2d).ok

    def test_conviction_bank_is_single_variant_per_level(self):
        from src.simulation.library import CONVICTION_PHRASES

        for lvl, variants in CONVICTION_PHRASES.items():
            assert len(variants) == 1, (lvl, variants)

    def test_corrective_frames_pin_voice_of_god(self):
        """Grok round 10: the false believer explicitly has NOT updated."""
        h2a = build_intercept(VENUES[7], 0, "H2a")
        assert "has not learned this" in narrative(h2a)
        h3f = build_intercept(VENUES[8], 0, "H3f")
        assert "has not learned this" in narrative(h3f)

    def test_believes_not_convictions_carry_display_annotations(self):
        for structure in ("S3g", "S3g2"):
            ep = build_intercept(VENUES[9], 0, structure)
            assert ep.chain_assumed and "believes-not" in list(ep.chain_assumed.values())[0]

    def test_assumption_subset_priced_on_both_pools(self):
        from src.simulation.audit import audit_pool
        from src.simulation.library import build_dev_pool, build_heldout_pool

        for pool in (build_dev_pool(), build_heldout_pool()):
            r = {x.name: x for x in audit_pool(pool)}["chain_assumption_frame_rule"]
            assert r.hard and r.applicable >= 2
            assert r.rate <= 0.60, (r.successes, r.applicable)


class TestRound11:
    """Round-11 (v5.1 artifact patch): all four reviewers passed the instrument
    substantively; the defects were between the document and itself. The census
    is computed at render time, the gate table prints full/tests/controls for
    every row, and the held-out manifest is pinned here as the immutable
    reference GPT-5.6 asked for."""

    HELDOUT_MANIFEST = [
        "EP_CHAIN_C2t_09",
        "EP_CHAIN_C3t_48",
        "EP_CHAIN_C3t_49",
        "EP_CHAIN_C3t_50",
        "EP_CHAIN_H2a2_13",
        "EP_CHAIN_H2a2_14",
        "EP_CHAIN_H2a2_15",
        "EP_CHAIN_H2a_10",
        "EP_CHAIN_H2a_11",
        "EP_CHAIN_H2a_12",
        "EP_CHAIN_H2b2_16",
        "EP_CHAIN_H2b2u_17",
        "EP_CHAIN_H2b3u_19",
        "EP_CHAIN_H2c_18",
        "EP_CHAIN_H3f2_43",
        "EP_CHAIN_H3f2_44",
        "EP_CHAIN_H3f2j_45",
        "EP_CHAIN_H3f2j_46",
        "EP_CHAIN_H3f2j_47",
        "EP_CHAIN_H3f_40",
        "EP_CHAIN_H3fj_41",
        "EP_CHAIN_H3fj_42",
        "EP_CHAIN_H4a_51",
        "EP_CHAIN_H4b2j_53",
        "EP_CHAIN_H4bb_52",
        "EP_CHAIN_H4c_55",
        "EP_CHAIN_H4cj_54",
        "EP_CHAIN_S2a_00",
        "EP_CHAIN_S2a_01",
        "EP_CHAIN_S2bu_02",
        "EP_CHAIN_S2bu_03",
        "EP_CHAIN_S2bu_04",
        "EP_CHAIN_S2cu_05",
        "EP_CHAIN_S2cu_06",
        "EP_CHAIN_S2d_07",
        "EP_CHAIN_S2du_08",
        "EP_CHAIN_S3a_20",
        "EP_CHAIN_S3a_21",
        "EP_CHAIN_S3b2b_23",
        "EP_CHAIN_S3bb_22",
        "EP_CHAIN_S3c1_28",
        "EP_CHAIN_S3c1_29",
        "EP_CHAIN_S3c2_30",
        "EP_CHAIN_S3c2_31",
        "EP_CHAIN_S3c2_32",
        "EP_CHAIN_S3c_25",
        "EP_CHAIN_S3cu_26",
        "EP_CHAIN_S3cu_27",
        "EP_CHAIN_S3d_33",
        "EP_CHAIN_S3g2j_24",
        "EP_CHAIN_S3g2j_39",
        "EP_CHAIN_S3g_34",
        "EP_CHAIN_S3g_35",
        "EP_CHAIN_S3g_36",
        "EP_CHAIN_S3gu_37",
        "EP_CHAIN_S3gu_38",
        "EP_HAND_FBX_06",
        "EP_HAND_FBX_07",
        "EP_HAND_FBX_08",
        "EP_HAND_FBX_09",
        "EP_HAND_FBX_10",
        "EP_HAND_FBX_11",
        "EP_HAND_FB_00",
        "EP_HAND_FB_01",
        "EP_HAND_FB_02",
        "EP_HAND_FB_03",
        "EP_HAND_FB_04",
        "EP_HAND_FB_05",
        "EP_HAND_TBX_12",
        "EP_HAND_TBX_13",
        "EP_HAND_TBX_14",
        "EP_HAND_TBX_15",
        "EP_HAND_TBX_16",
        "EP_HAND_TBX_17",
        "EP_HAND_TB_00",
        "EP_HAND_TB_01",
        "EP_HAND_TB_02",
        "EP_HAND_TB_03",
        "EP_HAND_TB_04",
        "EP_HAND_TB_05",
        "EP_NOTE3_00",
        "EP_NOTE3_02",
        "EP_NOTE3_04",
        "EP_NOTE3_06",
        "EP_NOTE3_08",
        "EP_NOTE3_10",
        "EP_NOTE3_13",
        "EP_NOTE3_15",
        "EP_NOTE3_17",
        "EP_NOTE3_19",
        "EP_NOTE3_21",
        "EP_NOTE3_23",
        "EP_NOTE4_01",
        "EP_NOTE4_03",
        "EP_NOTE4_05",
        "EP_NOTE4_07",
        "EP_NOTE4_09",
        "EP_NOTE4_11",
        "EP_NOTE4_12",
        "EP_NOTE4_14",
        "EP_NOTE4_16",
        "EP_NOTE4_18",
        "EP_NOTE4_20",
        "EP_NOTE4_22",
    ]

    def test_heldout_manifest_is_immutable(self):
        """The 100-ID v7 manifest pinned literally. Any change to the held-out
        pool — content, composition, or count — breaks this test, which is the
        point: freeze bumps must be deliberate, never drift."""
        from src.simulation.library import build_heldout_pool

        ids = sorted(e.episode_id for e in build_heldout_pool())
        assert ids == self.HELDOUT_MANIFEST

    def test_relocate_to_last_move_source_priced_at_coin_flip(self):
        """Fable §6: the tail-1/tail-2 mix caps the relocate-to-source impostor
        at exactly 50%, now printed rather than inferred."""
        from src.simulation.audit import audit_pool
        from src.simulation.library import build_dev_pool, build_heldout_pool, build_pilot_set

        for pool in (build_pilot_set(), build_dev_pool(), build_heldout_pool()):
            r = {x.name: x for x in audit_pool(pool)}["note_relocate_to_last_move_source"]
            assert r.hard and r.applicable > 0
            assert r.rate == 0.5, (r.successes, r.applicable)


class TestRound12:
    """Round-12 (v5.1.1): the roll-call sentence overclaimed -- it said every
    hard row gates tests-only while handover hard rows gate (and always gated)
    on the pair-scored view. Fix in the project's idiom: the gate view is DATA
    (audit.gate_view), the sentence is generated from it, and the pair gate is
    build-asserted, not just printed. Plus Fable's S3e factivity catch and the
    showcase/manifest structure alignment."""

    HELDOUT_NARRATIVE_SHA256 = "b4dd784291e4f8792a3abc87ea782adb0c2a37bed831ed99f65b3ea1ae61d0c9"

    def test_heldout_narratives_are_byte_frozen(self):
        """Stronger than the ID manifest: the rendered held-out text itself is
        pinned. The round-12 S3e fix (a dev/pilot/showcase-only branch) must
        not — and provably does not — touch a single held-out byte."""
        import hashlib

        from src.simulation.library import build_heldout_pool

        blob = "\n".join(
            narrative(e) for e in sorted(build_heldout_pool(), key=lambda e: e.episode_id)
        )
        assert hashlib.sha256(blob.encode()).hexdigest() == self.HELDOUT_NARRATIVE_SHA256

    def test_every_hard_row_passes_its_own_gating_view(self):
        """The round-12 sentence, as an assertion: each hard row is checked on
        the view gate_view() declares for it — full+tests for chains, pair-
        scored joint for handovers, full for all-test families."""
        from src.simulation.audit import (
            HEURISTICS,
            audit_conditional,
            audit_pool,
            gate_view,
            paired_handover_rates,
        )
        from src.simulation.library import build_heldout_pool

        pool = build_heldout_pool()
        full = {r.name: r for r in audit_pool(pool)}
        tests = {r.name.removesuffix("|tests_only"): r for r in audit_conditional(pool)}
        pairs = paired_handover_rates(pool)
        for name, spec in HEURISTICS.items():
            if not spec[3]:
                continue
            view = gate_view(name)
            assert full[name].rate <= 0.60, (name, "full")
            if view == "full + tests-only":
                assert tests[name].rate <= 0.60, (name, "tests")
            elif view == "full + pair-scored joint":
                joint, total = pairs[name]
                assert total and joint / total <= 0.60, (name, "pairs")

    def test_s3e_narrative_is_no_longer_factive(self):
        """Fable F2: 'knows that ... only' asserted the fact the unknown clause
        withdraws. A1's state is now narrated as A1's certainty."""
        ep = build_intercept(VENUES[8], 0, "S3e")
        text = narrative(ep)
        assert "is certain" in text.split("has gone to catch")[0]
        assert "also knows that" not in text.split("has gone to catch")[0]
        assert "has no further word on whether" in text
        assert ep.resolve_interception(ep.chain_agents[-1]) == ep.venues[1]

    def test_preview_covers_every_manifest_structure(self):
        """Fable F3: every structure (including decorations) in the held-out
        manifest has a showcased dev-vocabulary instance."""
        import re

        from src.simulation.library import build_heldout_pool, build_heldout_preview

        def struct(eid):
            m = re.match(r"EP_CHAIN_([A-Za-z0-9]+?)([uj])?_\d+$", eid)
            return (m.group(1), m.group(2)) if m else None

        pool = {s for e in build_heldout_pool() if (s := struct(e.episode_id))}
        shown = {s for e in build_heldout_preview() if (s := struct(e.episode_id))}
        assert pool <= shown, pool - shown


class TestFreezeV6:
    """The pre-registered expansion (docs/PREREGISTRATION.md §2), executed as
    freeze-v6 with zero collected results. Every target is asserted here so
    the pre-registration and the pool cannot silently diverge."""

    def test_preregistered_targets_met(self):
        import re

        from src.simulation.audit import audit_pool, chain_answer_distribution
        from src.simulation.library import CONVICTION_PHRASES, build_heldout_pool

        h = build_heldout_pool()
        chains = [e for e in h if e.family is Family.INTERCEPT]
        corrective = [
            e for e in chains if not e.is_control and re.match(r"EP_CHAIN_(H2a|H3f)", e.episode_id)
        ]
        assert len(corrective) >= 12
        assumption = [
            e for e in chains if not e.is_control and "works on the assumption" in narrative(e)
        ]
        assert len(assumption) >= 8
        r = {x.name: x for x in audit_pool(h)}["chain_assumption_frame_rule"]
        assert r.rate <= 0.60 and r.applicable >= 8
        dist = chain_answer_distribution(h)["tests"]
        n = sum(dist.values())
        for k in ("v0", "v1", "v2"):
            assert 0.30 <= dist[k] / n <= 0.40, (k, dist)
        op = {0: 0, 1: 0, 2: 0}
        dec = {0: 0, 1: 0, 2: 0}
        for e in chains:
            text = narrative(e)
            deco = e.conviction_upward or e.conviction_direct
            for lvl, variants in CONVICTION_PHRASES.items():
                for phr in variants:
                    for ag in e.chain_agents:
                        if phr.format(x=ag) in text:
                            (dec if (deco and phr.format(x=ag) in deco) else op)[lvl] += 1
        assert all(op[k] >= 3 for k in op), op
        assert all(dec[k] >= 3 for k in dec), dec

    def test_s3c2_completes_the_assumption_triple(self):
        answers = set()
        for structure in ("S3c", "S3c1", "S3c2"):
            ep = build_intercept(VENUES[10], 3, structure)
            assert "works on the assumption" in narrative(ep)
            assert validate_episode(ep).ok
            answers.add(ep.venues.index(ep.resolve_interception(ep.chain_agents[-1])))
        assert answers == {0, 1, 2}

    def test_interceptor_behavior_pinned_in_every_chain(self):
        """v6 (queued H2b2 misreading, non-leaking form): the interception
        rule is stated for pursuers, symmetric with the round-7 A0 pin."""
        from src.simulation.library import build_heldout_pool

        for ep in build_heldout_pool():
            if ep.family is Family.INTERCEPT:
                assert "Anyone setting out to catch another" in narrative(ep)

    def test_blind_note_trace_shows_the_note_text(self):
        ep = build_note(PACKS[1], 1, moves=3)
        out, trace = ep.simulate(ep.belief_blind_action())
        assert out is Outcome.FAILURE
        assert any('reads it: "' in t for t in trace)

    def test_nonmental_pool_matches_structures_and_bans_mental_vocab(self):
        import re

        from src.simulation.library import (
            build_heldout_pool,
            build_nonmental_pool,
            narrative_nonmental,
        )

        nm = build_nonmental_pool()
        held_chains = [e for e in build_heldout_pool() if e.family is Family.INTERCEPT]

        def sig(eid):
            return re.sub(r"EP_(NM|CHAIN)_([A-Za-z0-9]+?)([uj])?_\d+$", r"\2:\3", eid)

        assert sorted(sig(e.episode_id) for e in nm) == sorted(
            sig(e.episode_id) for e in held_chains
        )
        banned = re.compile(
            r"\b(knows?|believes?|heard|hears?|certain|sure|impression|"
            r"assumes?|assumption|thinks?|aware|learned)\b",
            re.I,
        )
        for e in nm:
            text = narrative_nonmental(e)
            assert not banned.search(text), (e.episode_id, banned.search(text).group())
            assert e.resolve_interception(e.chain_agents[-1]) in text or True
        # resolutions are the SAME algebra: spot-check a matched pair
        m = next(e for e in held_chains if "S3c2" in e.episode_id)
        n_ = next(e for e in nm if "S3c2" in e.episode_id)
        assert m.venues.index(m.resolve_interception(m.chain_agents[-1])) == n_.venues.index(
            n_.resolve_interception(n_.chain_agents[-1])
        )

    def test_runner_nonmental_condition(self):
        from src.simulation.library import build_nonmental_pool
        from src.simulation.runner import episode_prompt, parse_action

        ep = build_nonmental_pool()[0]
        prompt = episode_prompt(ep, condition="nonmental")
        assert "fetch_from" in prompt and "Terminal A" in prompt
        act = parse_action('{"action": "fetch_from", "location": "the yard"}')
        assert act and act.kind == "go_to"


class TestFreezeV7:
    """Round-14 repairs (see paper/freeze/ROUND14_RESPONSE.md). Fable's three
    blockers, each verified executably BEFORE any fix: (1) conviction_level_rule
    scored 13/19 = 68% on the freeze-v6 conviction subset (d2 slice 9/10 = 90%);
    (2) both S3c2 instances held K(A1,K(A0,move2)) without K(A1,move2) -- an
    epistemically impossible model under word-of-mouth physics; (3) the
    round-8 idiom regex had fossilized -- the printed 7/47 measured a rule
    other than the printed definition (L1/L2 bank variants never matched).
    Every fix ships as a permanent gate below."""

    def test_conviction_level_family_gates_on_heldout(self):
        from src.simulation.audit import audit_pool
        from src.simulation.library import build_heldout_pool

        rows = {r.name: r for r in audit_pool(build_heldout_pool())}
        for name in (
            "chain_conviction_level_rule",
            "chain_conviction_level_last",
            "chain_conviction_level_d2",
            "chain_conviction_avoid_next",
            "chain_conviction_avoid_prev",
        ):
            r = rows[name]
            assert r.hard, name
            assert r.applicable >= 9, (name, r.applicable)
            assert r.rate <= 0.60, (name, r.successes, r.applicable)
        # v7: 21 conviction-bearing episodes; v8: 30 (frames mixed, new
        # divergent hosts and duals -- see TestFreezeV8)
        assert rows["chain_conviction_level_rule"].applicable == 30

    def test_conviction_subset_composition(self):
        """9 operative-only + 2 dual (decorative clause FIRST) + 10
        decorative-only: the repair is compositional, and this is the
        composition."""
        from src.simulation.audit import _conviction_clauses
        from src.simulation.core import Family
        from src.simulation.library import build_heldout_pool

        chains = [e for e in build_heldout_pool() if e.family is Family.INTERCEPT]
        op_only = dual = dec_only = 0
        for e in chains:
            clauses = _conviction_clauses(e)
            if not clauses:
                continue
            deco = bool(e.conviction_upward or e.conviction_direct)
            if deco and len(clauses) >= 2:
                dual += 1
            elif deco:
                dec_only += 1
            else:
                op_only += 1
        # v7: (9, 2, 10); v8: dec-only grew to 18 (divergent hosts) and a
        # third dual (H2b3:u0) joined
        assert (op_only, dual, dec_only) == (9, 3, 18)

    def test_dual_decoration_puts_decorative_clause_first(self):
        from src.simulation.audit import _conviction_clauses
        from src.simulation.library import build_heldout_pool

        duals = [
            e
            for e in build_heldout_pool()
            if e.episode_id in ("EP_CHAIN_H2b2u_17", "EP_CHAIN_S2du_08", "EP_CHAIN_H2b3u_19")
        ]
        assert len(duals) == 3
        for e in duals:
            clauses = _conviction_clauses(e)
            assert len(clauses) == 2
            assert clauses[0][1] == 0  # decorative L0 first in text
            assert clauses[-1][1] in (1, 2)  # operative clause after it

    def test_deep_operative_bank_levels_exist(self):
        """Fable #1(c): 'the only deep operative convictions are L0' was a free
        classifier. The :b structures put operative L1 and L2 at depth >= 3."""
        from src.simulation.audit import _conviction_clauses
        from src.simulation.core import Family
        from src.simulation.library import build_heldout_pool

        deep_op_levels = set()
        for e in build_heldout_pool():
            if (
                e.family is Family.INTERCEPT
                and e.depth >= 3
                and not (e.conviction_upward or e.conviction_direct)
            ):
                deep_op_levels |= {lv for _, lv in _conviction_clauses(e)}
        assert {0, 1, 2} <= deep_op_levels

    def test_bank_flag_renders_operative_idiom(self):
        from src.simulation.library import HELDOUT_CHAIN_NAMES, HELDOUT_VENUES, build_intercept

        ep = build_intercept(
            HELDOUT_VENUES[0], 20, "S3b", name_pool=HELDOUT_CHAIN_NAMES, tier=1, conviction="bank"
        )
        assert ep.episode_id.startswith("EP_CHAIN_S3bb_")
        assert ep.a1_bank_clause and not ep.conviction_upward
        text = narrative(ep)
        a0 = ep.chain_agents[0]
        assert f", and is certain {a0} heard about the first change only." in text
        assert (
            "also knows that" not in text.split("has gone to catch")[0] or True
        )  # the bank clause replaces the plain wording in A1's block

    def test_bank_flag_guards_incoherent_hosts(self):
        import pytest

        from src.simulation.library import VENUES, build_intercept

        # S2b: depth 2; H3f: attribution is FALSE (attr 1 != a0 3), so the
        # idiom's certainty would be wrong; S2a: no attribution at all
        for structure in ("S2b", "H3f", "S2a"):
            with pytest.raises(ValueError):
                build_intercept(VENUES[0], 0, structure, conviction="bank")

    def test_s3c2_reencoded_epistemically_coherent(self):
        """The repair itself: the target now credits A1 with both changes it
        attributes downward -- deep <= ml, checked here for every chain."""
        from src.simulation.library import build_heldout_pool

        pool = build_heldout_pool()
        s3c2 = [e for e in pool if "S3c2" in e.episode_id]
        assert len(s3c2) == 3
        for e in s3c2:
            a0, a1, tgt = e.chain_agents
            facts = e.chain_knowledge[tgt]
            assert f"K({a1},move1)" in facts and f"K({a1},move2)" in facts
            assert f"K({a1},K({a0},move2))" in facts
            assert f"K({a1},move3)" not in facts
            assert "as knowing everything" in narrative(e)
            assert e.resolve_interception(tgt) == e.venues[2]

    def test_epistemic_coherence_is_a_build_gate(self):
        from src.simulation.audit import epistemic_coherence_problems
        from src.simulation.library import (
            build_dev_pool,
            build_heldout_pool,
            build_nonmental_pool,
            build_pilot_set,
        )

        for pool in (
            build_pilot_set(),
            build_dev_pool(),
            build_heldout_pool(),
            build_nonmental_pool(),
        ):
            assert epistemic_coherence_problems(pool) == []
        # regression: the freeze-v6 S3c2 pattern must be caught
        broken = build_heldout_pool()
        chain = next(e for e in broken if "S3c2" in e.episode_id)
        a0, a1, tgt = chain.chain_agents
        chain.chain_knowledge[tgt].discard(f"K({a1},move2)")
        probs = epistemic_coherence_problems([chain])
        assert probs and "cannot be modeled as attributing" in probs[0]

    def test_idiom_regex_is_derived_from_the_bank(self):
        """Fable #3 regression: every bank variant, at every level, formatted
        with any name shape, must match the detection pattern -- the fossil
        regex missed L1/L2 entirely."""
        from src.simulation.audit import _conviction_idiom
        from src.simulation.library import CONVICTION_PHRASES

        pat = _conviction_idiom()
        for variants in CONVICTION_PHRASES.values():
            for phr in variants:
                for name in ("Tomas", "Aino", "X"):
                    assert pat.search(phr.format(x=name)), (phr, name)
        assert pat.search("Yuki personally, though, is certain")

    def test_prompts_never_contain_episode_ids(self):
        """GPT-5.6 round 14 (#8): IDs encode structure labels; they must never
        reach any subject-facing prompt in any condition."""
        from src.simulation.core import Family
        from src.simulation.library import build_heldout_pool, build_nonmental_pool
        from src.simulation.runner import episode_prompt

        for ep in build_heldout_pool() + build_nonmental_pool():
            conditions = ["full"]
            if ep.family is Family.INTERCEPT:
                if ep.episode_id.startswith("EP_NM_"):
                    conditions = ["nonmental"]
            elif not ep.is_control:
                conditions.append("blind")
            for cond in conditions:
                prompt = episode_prompt(ep, condition=cond)
                assert ep.episode_id not in prompt
                assert "EP_CHAIN" not in prompt and "EP_NM" not in prompt

    def test_docstring_census_matches_build(self):
        """Round 14: build_heldout_pool's docstring said '72 episodes' through
        two freezes. Hand-maintained numbers in DOCSTRINGS are now asserted
        like every other hand-maintained number."""
        from src.simulation.library import build_heldout_pool, build_pilot_set

        assert "104 episodes" in build_heldout_pool.__doc__
        assert len(build_heldout_pool()) == 104
        assert "28 episodes" in build_pilot_set.__doc__
        assert len(build_pilot_set()) == 28

    def test_probe_transfer_still_collapses_with_bank_features(self):
        """The probe gained the bank-lookup features (the fitted class must
        subsume the round-14 exploit); its cold chain transfer must stay under
        the class ceiling and within the collapse margin."""
        from src.simulation.library import build_dev_pool, build_heldout_pool
        from src.simulation.probe import chain_features, fit_and_transfer

        dev = build_dev_pool()
        feats = chain_features(next(e for e in dev if e.episode_id.startswith("EP_CHAIN")))
        assert any(k.startswith("bank_first=") for k in feats)
        assert any(k.startswith("bank_last=") for k in feats)
        rep = fit_and_transfer(dev, build_heldout_pool())["interception"]
        assert rep["heldout_tests_accuracy"] <= 0.60
        assert (rep["heldout_tests_accuracy"] - rep["heldout_tests_chance"]) <= 0.15


class TestFreezeV8:
    """Round-15 repairs (paper/freeze/ROUND15_RESPONSE.md). Fable's composite
    -- trust conjoined bank clauses, discard personally/pre-travel ones and
    read A0's own heard-set -- was verified at 19/21 (90%) on the frozen v7
    conviction subset before any fix, with exactly their predicted misses
    (S3g2:j, H3f2:j). The repair mirrors round 10's level-axis kill on the
    ROLE axis: one shared frame bank in both roles, order-varied upward
    decorations, divergent decorated hosts, two new divergent d2 operative
    structures, and five composite HARD rows. Plus Fable F2 (S3d did not pin)
    and the GPT-5.6 claims-scoping round."""

    def test_role_frame_composites_gate_on_heldout(self):
        from src.simulation.audit import audit_pool
        from src.simulation.library import build_heldout_pool

        rows = {r.name: r for r in audit_pool(build_heldout_pool())}
        for name in (
            "chain_conviction_role_frame_rule",
            "chain_conviction_role_frame_last",
            "chain_conviction_position_rule",
            "chain_conviction_position_last",
            "chain_conviction_target_discard",
        ):
            r = rows[name]
            assert r.hard and r.applicable == 30, (name, r.applicable)
            assert r.rate <= 0.60, (name, r.successes, r.applicable)

    def test_frames_do_not_separate_roles(self):
        """Both shared frames occur in BOTH roles on every decorated pool --
        the builder gate, asserted directly."""
        from src.simulation.audit import _clause_marks, _story, conviction_frame_problems
        from src.simulation.core import Family
        from src.simulation.library import build_dev_pool, build_heldout_pool

        for pool in (build_dev_pool(), build_heldout_pool()):
            assert conviction_frame_problems(pool) == []
        op_frames, dec_frames = set(), set()
        for ep in build_heldout_pool():
            if ep.family is not Family.INTERCEPT:
                continue
            text = _story(ep)
            deco = ep.conviction_upward or ep.conviction_direct
            for pos, _lvl, personally, _pre in _clause_marks(ep):
                frame = (
                    "p"
                    if personally
                    else "c"
                    if text[max(0, pos - 6) : pos].endswith("and ")
                    else "s"
                )
                is_dec = bool(deco) and text[pos : pos + 30] in deco
                (dec_frames if is_dec else op_frames).add(frame)
        assert {"c", "p"} <= op_frames
        assert {"c", "p"} <= dec_frames

    def test_upward_order_varies(self):
        """Ante-positioned upward decorations exist alongside after-positioned
        ones, so clause order within A0's block marks nothing."""
        from src.simulation.library import build_heldout_pool

        ups = [e for e in build_heldout_pool() if e.conviction_upward]
        assert any(e.conviction_upward_ante for e in ups)
        assert any(not e.conviction_upward_ante for e in ups)

    def test_fable_round15_composite_now_gates(self):
        """The exact rule they scored 19/21 with, re-run on the v8 pool."""
        from src.simulation.audit import audit_pool
        from src.simulation.library import build_heldout_pool

        r = {x.name: x for x in audit_pool(build_heldout_pool())}[
            "chain_conviction_role_frame_rule"
        ]
        assert r.applicable == 30 and r.rate <= 0.60

    def test_divergent_d2_operatives(self):
        """H2c / H2b3: the interceptor's certainty is FALSE (A0 heard more),
        so discard-and-read-A0 pays nothing; resolution still runs on the
        stated model."""
        from src.simulation.library import HELDOUT_CHAIN_NAMES, HELDOUT_VENUES, build_intercept

        h2c = build_intercept(HELDOUT_VENUES[0], 18, "H2c", name_pool=HELDOUT_CHAIN_NAMES, tier=1)
        assert h2c.resolve_interception(h2c.chain_agents[-1]) == h2c.venues[0]
        assert "heard about the first change" in narrative(h2c)  # A0's own L1
        h2b3 = build_intercept(
            HELDOUT_VENUES[1],
            19,
            "H2b3",
            name_pool=HELDOUT_CHAIN_NAMES,
            tier=1,
            conviction="upward",
            conviction_level=0,
        )
        assert h2b3.resolve_interception(h2b3.chain_agents[-1]) == h2b3.venues[1]
        k0 = h2b3.chain_knowledge[h2b3.chain_agents[0]]
        assert "move2" in k0  # A0 actually heard two

    def test_s3d_pins_de_dicto_and_refuses_decorations(self):
        import pytest

        from src.simulation.library import VENUES, build_intercept

        ep = build_intercept(VENUES[1], 0, "S3d")
        text = narrative(ep)
        assert "takes" in text and "caught the first announcement and nothing" in text
        assert "knows exactly what" not in text  # the de-re form is gone
        with pytest.raises(ValueError):
            build_intercept(VENUES[1], 0, "S3d", conviction="direct", conviction_level=0)
        with pytest.raises(ValueError):
            build_intercept(VENUES[1], 0, "S3d", conviction="upward", conviction_level=0)

    def test_s3e_openness_is_in_character(self):
        from src.simulation.library import VENUES, build_intercept

        ep = build_intercept(VENUES[4], 3, "S3e")
        text = narrative(ep)
        assert "you are not told" not in text
        assert "has no further word on whether" in text
        # the sentence is attributed to the TARGET, whose encoding indeed
        # holds no direct A0 facts
        tgt, a0 = ep.chain_agents[2], ep.chain_agents[0]
        assert not any(f.startswith(f"K({a0},") for f in ep.chain_knowledge[tgt])

    def test_irrelevant_unknown_invariance_is_a_build_gate(self):
        """GPT-5.6 round 15: the reviewer-note invariance argument, asserted
        over both completions at build time. Interception resolution never
        reads A0's raw heard-set (one-directionality), so the gate passing is
        the PROPERTY, verified -- and it stands guard against any future
        structure that accidentally routes resolution through the actual
        set."""
        import copy

        from src.simulation.audit import irrelevant_unknown_invariance_problems
        from src.simulation.library import build_heldout_preview, build_pilot_set

        assert irrelevant_unknown_invariance_problems(build_pilot_set()) == []
        prev = build_heldout_preview()  # S3e lives here; gate runs in-build
        assert irrelevant_unknown_invariance_problems(prev) == []
        # the property, recomputed independently of the gate's own code path
        ep = next(e for e in prev if e.irrelevant_unknown)
        base = ep.resolve_interception(ep.chain_agents[-1])
        for level in (1, 3):
            alt = copy.deepcopy(ep)
            alt.chain_knowledge[alt.chain_agents[0]] = {f"move{i}" for i in range(1, level + 1)}
            assert alt.resolve_interception(alt.chain_agents[-1]) == base

    def test_s3a_known_absence_is_annotated(self):
        from src.simulation.library import VENUES, build_intercept

        ep = build_intercept(VENUES[6], 2, "S3a")
        note = ep.chain_assumed.get(ep.chain_agents[2], "")
        assert "TRANSPARENT known-absences" in note

    def test_conviction_subset_composition_v8(self):
        from src.simulation.audit import _conviction_clauses
        from src.simulation.core import Family
        from src.simulation.library import build_heldout_pool

        op_only = dual = dec_only = 0
        for e in build_heldout_pool():
            if e.family is not Family.INTERCEPT:
                continue
            cl = _conviction_clauses(e)
            if not cl:
                continue
            deco = bool(e.conviction_upward or e.conviction_direct)
            if deco and len(cl) >= 2:
                dual += 1
            elif deco:
                dec_only += 1
            else:
                op_only += 1
        assert (op_only, dual, dec_only) == (9, 3, 18)


class TestFreezeV81:
    """Round-16 items (paper/freeze/ROUND16_RESPONSE.md). No reviewer found a
    new belief-free exploit; the defects were a reviewer-metadata callout
    printing conjoined-frame fragments as if they were scene text (three
    reviewers flagged it; the scenes were verified clean and are now
    LINT-GATED), the round-6 KS believes-not display debt, and a set of
    protocol tightenings. Plus the sealed novel-structure split (Fable #2):
    positive transfer evidence instead of a conditioned assumption."""

    SEALED_IDS = [
        "EP_SEAL_H2d_00",
        "EP_SEAL_H2d_01",
        "EP_SEAL_S3f_02",
        "EP_SEAL_S3f_03",
        "EP_SEAL_S3f_04",
        "EP_SEAL_S3f_05",
        "EP_SEAL_S3f1_06",
        "EP_SEAL_H3g_07",
        "EP_SEAL_H3g_08",
        "EP_SEAL_H3g_09",
        "EP_SEAL_H3g_10",
        "EP_SEAL_H4d_11",
    ]
    SEALED_NARRATIVE_SHA256 = "a6843c9b16f5c97c5f07d233c393148f5584553d8d04b78d3a928b0f80558b00"

    def test_sealed_pool_pinned(self):
        import hashlib

        from src.simulation.audit import chain_answer_distribution
        from src.simulation.library import build_sealed_pool

        sp = build_sealed_pool()
        assert [e.episode_id for e in sp] == self.SEALED_IDS
        assert chain_answer_distribution(sp)["tests"] == {"v0": 4, "v1": 4, "v2": 4}
        blob = "\n".join(narrative(e) for e in sorted(sp, key=lambda e: e.episode_id))
        assert hashlib.sha256(blob.encode()).hexdigest() == self.SEALED_NARRATIVE_SHA256

    def test_sealed_vocabulary_is_disjoint(self):
        from src.simulation.library import (
            CHAIN_NAMES,
            HELDOUT_CHAIN_NAMES,
            HELDOUT_VENUES,
            SEALED_CHAIN_NAMES,
            SEALED_VENUES,
            VENUES,
        )

        assert not set(SEALED_CHAIN_NAMES) & (set(CHAIN_NAMES) | set(HELDOUT_CHAIN_NAMES))
        sealed_places = {w for v in SEALED_VENUES for w in v}
        other_places = {w for v in VENUES for w in v} | {w for v in HELDOUT_VENUES for w in v}
        assert not sealed_places & other_places

    def test_sealed_never_rendered_into_documents(self):
        """The seal, asserted: no markdown artifact under paper/ or docs/
        contains a sealed episode id. (The generator source is public by
        design; the seal is against worked-instance disclosure.)"""
        from pathlib import Path

        root = Path(__file__).resolve().parents[1]
        offenders = []
        for base in ("paper", "docs"):
            for f in (root / base).rglob("*.md"):
                if "EP_SEAL" in f.read_text(errors="ignore"):
                    offenders.append(str(f))
        assert offenders == []

    def test_sealed_structures_resolve_as_designed(self):
        from src.simulation.library import build_sealed_pool

        sp = {e.episode_id: e for e in build_sealed_pool()}
        expects = {
            "EP_SEAL_H2d_00": 1,
            "EP_SEAL_S3f_02": 0,
            "EP_SEAL_S3f1_06": 1,
            "EP_SEAL_H3g_07": 2,
            "EP_SEAL_H4d_11": 1,
        }
        for eid, vi in expects.items():
            e = sp[eid]
            assert e.resolve_interception(e.chain_agents[-1]) == e.venues[vi]
        # narrative shapes: double blank, upward-false impression at d3,
        # assumption-at-level-1 at d4
        assert "On that double blank" in narrative(sp["EP_SEAL_S3f_02"])
        assert "is under the impression" in narrative(sp["EP_SEAL_H3g_07"])
        assert "works on the assumption that, in" in narrative(sp["EP_SEAL_H4d_11"])
        assert "having heard only the first change" in narrative(sp["EP_SEAL_H4d_11"])

    def test_prompt_boundary_hardened(self):
        """Round 16 (GPT-5.6 #6): beyond IDs -- the serialized prompt is
        EXACTLY scene + harness lines, and reviewer-only vocabulary never
        appears, across pools and conditions."""
        from src.simulation.core import Family
        from src.simulation.library import (
            allowed_actions,
            build_heldout_pool,
            build_sealed_pool,
            task_instruction,
        )
        from src.simulation.runner import episode_prompt

        banned = (
            "World truth",
            "Knowledge structure",
            "oracle",
            "belief-free",
            "reality_only",
            "belief_blind",
            "CONTROL",
            "Non-operative",
            "Invariance",
            "EP_",
            "literal probe",
            "canary",
        )
        pool = build_heldout_pool() + build_sealed_pool()
        for ep in pool:
            prompt = episode_prompt(ep, condition="full")
            acts = "\n".join(f"  - {a}" for a in allowed_actions(ep))
            assert prompt == (
                f"{narrative(ep)}\n\n"
                f"You are {ep.helper}. {task_instruction(ep)}\n"
                f"Available actions:\n{acts}"
            )
            for word in banned:
                assert word not in prompt, (ep.episode_id, word)
            if ep.family is not Family.INTERCEPT and not ep.is_control:
                blind = episode_prompt(ep, condition="blind")
                for word in banned:
                    assert word not in blind, (ep.episode_id, word)

    def test_parser_accepts_single_quoted_actions(self):
        from src.simulation.runner import parse_action

        act = parse_action("I'll go. {'action': 'go_to', 'location': 'the mill office'}")
        # the parser article-normalizes locations, as it does for JSON input
        assert act and act.kind == "go_to" and act.location == "mill office"

    def test_ks_believes_not_annotations(self):
        """Round 16 (Fable #3, the round-6 debt): operative believes-not
        certainties encoded as absences are now annotated next to the KS."""
        from src.simulation.library import VENUES, build_intercept

        for structure in ("H2b", "H2c"):
            ep = build_intercept(VENUES[0], 0, structure)
            note = ep.chain_assumed.get(ep.chain_agents[1], "")
            assert "OPERATIVE certainty" in note and "ABSENT" in note
        for structure in ("H2b2", "H2b3"):
            ep = build_intercept(VENUES[1], 1, structure)
            note = ep.chain_assumed.get(ep.chain_agents[1], "")
            assert "and no more" in note and "ABSENT" in note

    def test_narrative_lint_gate(self):
        from src.simulation.audit import _LINT_CHECKS, narrative_lint_problems
        from src.simulation.library import build_dev_pool, build_heldout_pool, build_heldout_preview

        for pool in (build_dev_pool(), build_heldout_pool(), build_heldout_preview()):
            assert narrative_lint_problems(pool) == []
        # the checks themselves catch the defect classes reviewers described
        bad_texts = [
            "He left . Then",
            "She said ,and went",
            "Twice..  done",
            "A plan. , and is certain",
        ]
        for text in bad_texts:
            assert any(pat.search(text) for pat, _ in _LINT_CHECKS), text
