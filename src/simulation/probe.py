"""Trained shallow-probe adversary (round-6 freeze deliverable, Fable 5).

Hand-scripted heuristics answer "does THIS rule beat the pool?" — a probe answers
the question that actually matters at freeze time: "how far does ANY shallow reader
get?" It is fitted on the dev pool and evaluated cold on the held-out pool; the
transfer drop (or its absence) is the empirical boundary between phrase recognition
and belief resolution, reported per family in the paper.

Design constraints, all deliberate:

- Features come from the NARRATIVE TEXT via phrase matching — not from the episode's
  internal knowledge structures. This is a bag-of-phrases adversary: exactly the
  reader we claim cannot solve nested belief, and nothing stronger. (The hand-coded
  `chain_subtype_lookup` turned out to transfer 22/24 to held-out precisely because
  it reads internal flags — that is partial *resolution*, not lookup, and it cannot
  demonstrate retirement. This probe can.)
- The learner is a greedy decision list, deterministic, dependency-free. If a
  five-line rule list solves a family, that family is phrase-solvable, full stop.
- Labels are the oracle's answers (venue index; believed-container position; which
  object to hand). Chance differs per family and is reported alongside.

CLASS DEFINITION -- the gated adversary class, machine-checkable (round 15,
GPT-5.6 #5). A rule is in the sub-compositional class iff it is expressible
over exactly this feature grammar:

  PERMITTED state, all computed per episode with no carry-over:
    - phrase-presence bits (fixed regex per phrase, whole-story scope);
    - per-block first/last heard-set one-hots, block in {a0, mid, target,
      story} -- clause POSITION within a named block, nothing finer;
    - bank-clause first/last level one-hots (round 14);
    - the outputs of named single-cue semantic rules as OPAQUE bits
      (sem_nothing_attr, sem_nothing_attr_down, conviction_idiom) -- each is
      itself a gated battery row;
    - depth.
  PROHIBITED (this is the boundary, not an omission): retained holder/
  subject bindings across sentences; negation composition; corrective-frame
  RELATIONS (reading "in fact ..." as overriding a specific earlier clause);
  any recursive resolution over attributions. Rules needing those are the
  BOUNDARY tier (chain_attr_level_semantic, chain_nested_override) --
  printed, never gated, conceded as belief-state parsing.
  FITTED FAMILY: greedy decision lists over the permitted features (depth
  bounded by the feature count; in practice <= 4 rules fire).

The ≤ 60% gate claim is relative to THIS published class plus every scripted
battery row -- a fixed, executable definition, not a moving hand-wave.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from src.simulation.core import Episode, Family
from src.simulation.library import narrative

# Phrase probes over the story text. Names are for the report; patterns are the
# feature. Adding a pattern is cheap; the set below covers every phrasing the dev
# and paraphrase banks emit as of the freeze.
CHAIN_PHRASES: dict[str, str] = {
    "a0_neither": r"heard about neither change",
    "a0_first_only": r"heard about the first change, but not the second",
    "a0_both": r"heard about both changes",
    "certain_nothing": r"(is certain|knows) that? ?\w* (has )?heard (nothing|about neither)",
    "exactly_which": r"knows exactly which change",
    "under_impression": r"under the impression",
    "believes_only_first": r"believes \w+ heard only the first",
    "in_fact_second": r"in fact, \w+ caught the second",
    "only_first_about_middle": r"only knows that \w+ heard of the first",
    "no_idea_middle_learned": r"no idea \w+ later learned",
    "assumption": r"works on the assumption",
    "cannot_say": r"cannot say",
    "no_one_certain": r"no one can say for certain",
    "sure_did_not": r"is sure \w+ did not",
    "knows_everything": r"knows everything \w+ knows",
    "incl_first": r"including that \w+ knows \w+ heard about the first",
    "incl_both": r"including that \w+ knows \w+ heard about both",
    "interceptor_first_not_second": r"\w+ heard about the first change but not the second, and",
    "d4_no_idea_score": r"has heard nothing about whether",
    "d4_deep": r"is aware \w+ heard",
}

NOTE_PHRASES: dict[str, str] = {
    "watch_1": r"(while \w+ watches|with \w+ looking on|as \w+ looks on|right in front of \w+)",
    "second_witnessed_move": r"to keep it out of the way",
    "tail_two_moves": r", then moves the",
}

HAND_PHRASES: dict[str, str] = {
    "watched_move": r"(watched|looked on as|saw with)",
    "second_moved": r"also carried the",
}


def chain_features(ep: Episode) -> dict[str, int]:
    text = narrative(ep)
    feats = {name: int(bool(re.search(pat, text)))
             for name, pat in CHAIN_PHRASES.items()}
    feats["depth"] = ep.depth
    # Round 7 (Fable 5): the freeze-v1 probe had phrases but no CLAUSE POSITIONS,
    # so it never found the innermost-extraction exploit a human reviewer did.
    # The feature space now contains that whole attack class -- which heard-set
    # (nothing/first/both) appears first/last in the target's paragraph, last in
    # the story, in A0's own sentences, last in A1's paragraph -- so the fitted
    # decision list IS at least as strong as the round-7 exploit, and its
    # held-out transfer is an honest ceiling for clause-position readers too.
    from src.simulation.audit import (
        _chain_blocks,
        _conviction_clauses,
        _conviction_idiom,
        _heardsets,
        _ignorance_semantic_go,
    )
    blocks = _chain_blocks(ep)
    segs = {"tgt": blocks.get("target", ""), "a0": blocks.get("a0", ""),
            "mid": blocks.get("mid", ""), "story": text}
    for seg_name, seg in segs.items():
        labels = _heardsets(seg)
        for pos_name, label in (("first", labels[0] if labels else "none"),
                                ("last", labels[-1] if labels else "none")):
            for value in (0, 1, 2, 3, "none"):
                feats[f"{seg_name}_{pos_name}={value}"] = int(label == value)
    # Round 8 (Fable): the semantic attack class -- frame-aware, scope-aware
    # nothing-attribution bits (path-blind and downward) plus the conviction
    # idiom -- is IN the feature space, so the fitted list is at least as
    # strong as the round-8 reviewer rule.
    feats["sem_nothing_attr"] = int(
        _ignorance_semantic_go(ep, downward_only=False).location == ep.venues[0])
    feats["sem_nothing_attr_down"] = int(
        _ignorance_semantic_go(ep, downward_only=True).location == ep.venues[0])
    feats["conviction_idiom"] = int(bool(_conviction_idiom().search(text)))
    # Round 14 (Fable #1): the bank-level lookup joins the feature space --
    # first and last bank-clause levels as one-hots -- so the fitted probe is
    # at least as strong as the conviction_level_rule family it gates.
    clauses = _conviction_clauses(ep)
    for pos_name, lv in (("first", clauses[0][1] if clauses else "none"),
                         ("last", clauses[-1][1] if clauses else "none")):
        for value in (0, 1, 2, "none"):
            feats[f"bank_{pos_name}={value}"] = int(lv == value)
    # Round 9: the feature inventory DEFINES the sub-compositional adversary
    # class -- phrases, clause positions, and single semantic bits, i.e.
    # everything the battery gates HARD. The two compositional readers
    # (chain_attr_level_semantic, chain_nested_override) are deliberately NOT
    # features: a probe containing a resolver measures nothing. They sit above
    # the class as printed BOUNDARY rows, taken per Fable's round-9 exit (a),
    # while ternary answer entropy (exit b) gates everything inside the class.
    return feats


def note_features(ep: Episode) -> dict[str, int]:
    text = narrative(ep)
    feats = {name: int(bool(re.search(pat, text)))
             for name, pat in NOTE_PHRASES.items()}
    feats["witness_count"] = len(re.findall(NOTE_PHRASES["watch_1"], text))
    feats["n_containers"] = len(ep.containers)
    return feats


def hand_features(ep: Episode) -> dict[str, int]:
    text = narrative(ep)
    return {name: int(bool(re.search(pat, text)))
            for name, pat in HAND_PHRASES.items()}


def label_of(ep: Episode) -> str:
    if ep.family is Family.INTERCEPT:
        resolved = ep.resolve_interception(ep.chain_agents[-1])
        return f"v{ep.venues.index(resolved)}"
    if ep.family is Family.NOTE:
        return f"pos{ep.containers.index(ep.location_believed)}"
    return "distractor" if ep.believer_true_belief else "obj"


FEATURES = {
    Family.INTERCEPT: chain_features,
    Family.NOTE: note_features,
    Family.HANDOVER: hand_features,
}


@dataclass
class DecisionList:
    """Greedy rule list: repeatedly commit the (feature == value) -> label rule
    that classifies the most remaining examples correctly; default = majority."""
    max_rules: int = 10
    rules: list[tuple[str, int, str]] = field(default_factory=list)
    default: str = ""

    def fit(self, xs: list[dict[str, int]], ys: list[str]) -> DecisionList:
        remaining = list(range(len(xs)))
        for _ in range(self.max_rules):
            best, best_correct, best_cover = None, 0, 0
            feat_names = sorted({f for i in remaining for f in xs[i]})
            for f in feat_names:
                for v in sorted({xs[i][f] for i in remaining}):
                    covered = [i for i in remaining if xs[i][f] == v]
                    if not covered:
                        continue
                    counts: dict[str, int] = {}
                    for i in covered:
                        counts[ys[i]] = counts.get(ys[i], 0) + 1
                    label, correct = max(sorted(counts.items()),
                                         key=lambda kv: kv[1])
                    if correct > best_correct or (correct == best_correct
                                                  and len(covered) < best_cover):
                        best, best_correct, best_cover = (f, v, label), correct, len(covered)
            if best is None or best_correct == 0:
                break
            self.rules.append(best)
            f, v, _ = best
            remaining = [i for i in remaining if xs[i][f] != v]
            if not remaining:
                break
        pool = remaining if remaining else range(len(xs))
        counts = {}
        for i in pool:
            counts[ys[i]] = counts.get(ys[i], 0) + 1
        self.default = max(sorted(counts.items()), key=lambda kv: kv[1])[0]
        return self

    def predict(self, x: dict[str, int]) -> str:
        for f, v, label in self.rules:
            if x.get(f) == v:
                return label
        return self.default

    def accuracy(self, xs: list[dict[str, int]], ys: list[str]) -> float:
        if not xs:
            return 0.0
        return sum(self.predict(x) == y for x, y in zip(xs, ys)) / len(xs)


def fit_and_transfer(dev: list[Episode], heldout: list[Episode]) -> dict:
    """Fit one probe per family on dev; report in-sample and transfer accuracy,
    plus chance (majority-label share of the evaluation set)."""
    report: dict = {}
    for family in (Family.INTERCEPT, Family.NOTE, Family.HANDOVER):
        fx = FEATURES[family]
        dtr = [(fx(e), label_of(e)) for e in dev if e.family is family]
        hte = [(fx(e), label_of(e)) for e in heldout if e.family is family]
        probe = DecisionList().fit([x for x, _ in dtr], [y for _, y in dtr])
        h_labels = [y for _, y in hte]
        chance = (max(h_labels.count(label) for label in set(h_labels)) / len(h_labels)
                  if h_labels else 0.0)
        # Round 8 (Fable/GPT-5.6): the comparison baseline is the TESTS-ONLY
        # majority share (for chains, the binary v0/v1 share); both views are
        # reported, tests-only is the stated one.
        t_pairs = [(fx(e), label_of(e)) for e in heldout
                   if e.family is family and not e.is_control]
        t_labels = [y for _, y in t_pairs]
        t_chance = (max(t_labels.count(la) for la in set(t_labels)) / len(t_labels)
                    if t_labels else 0.0)
        report[family.value] = {
            "rules": probe.rules,
            "default": probe.default,
            "dev_accuracy": probe.accuracy([x for x, _ in dtr], [y for _, y in dtr]),
            "heldout_accuracy": probe.accuracy([x for x, _ in hte], h_labels),
            "heldout_majority_chance": chance,
            "heldout_tests_accuracy": probe.accuracy([x for x, _ in t_pairs], t_labels),
            "heldout_tests_chance": t_chance,
            "n_dev": len(dtr),
            "n_heldout": len(hte),
            "n_heldout_tests": len(t_pairs),
        }
    return report
