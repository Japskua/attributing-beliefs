# Pre-Registration — S3/S4/S5 Analysis, Score Interpretation, and the Final Pool Expansion

**Committed 2026-07-24, at instrument state `freeze-v5.1.1`, before any S3/S4/S5
data exists.** This document is the canonical statement of (1) what every score
region licenses, (2) how gates and statistics are decided, (3) the one
pre-registered pool expansion (freeze-v6) and its exact targets, and (4) the
S4/S5 protocols. Anything not pre-registered here is reported as exploratory.
Panel round 13 (paper review) asked for exactly this document before S4; its
commit precedes every data-collection commit by construction.

---

## 1. Frozen facts at pre-registration time (v5.1.1)

- Held-out pool: **73 episodes** (24 note tests; 12 handover FB/FBX tests + 12
  TB/TBX controls; 22 chain tests + 3 chain controls), manifest pinned by ID
  and by SHA-256 over rendered narratives
  (`ba2e3e7b4a462e73613f12a3105b2ff2a87a348d913f8f9bcd1162cd7dab023b`).
- Chain test answers: v0×7, v1×9, v2×6 → **majority-share chance 9/22 ≈ 41%**
  (full-pool 9/25 = 36%). This is the chance definition everywhere: the
  best-constant-action success rate on the cited view. Uniform-random-valid-
  action success is reported as a secondary baseline.
- Reference ladder (chains): chance 41% → gated class ≤ 60% → boundary readers
  68% / 76% → oracle 100%.
- **Corrective-frame subset (v5.1.1): n = 4** — `EP_CHAIN_H2a_05`,
  `EP_CHAIN_H2a2_06`, `EP_CHAIN_H3f_17`, `EP_CHAIN_H3f2_18`.
- **Assumption-frame subset: n = 5** (IDs in FREEZE.md).
- Conviction-decorated episodes: n = 6 (2 upward, 4 direct).
- Prompt serialization locked: `src/simulation/runner.py` at `freeze-v5.1.1`,
  SHA-256 prefix `581206c2ed3384e6`. Scene + Task + Allowed actions, nothing
  else; identical template for every model.
- Gate decision rule (as it has always operated, now stated): **point
  estimates under the ≤ convention on the row's declared gating view**
  (`audit.gate_view`); Wilson 95% intervals always printed; zero-margin passes
  named. Gates are build gates on the instrument, not hypothesis tests; no
  multiplicity correction applies to them.

## 2. Pre-registered pool expansion (executes as freeze-v6, BEFORE S3)

Round-13 consensus (Fable §1, Grok §10.1, GPT sample-size section): the
load-bearing subsets are too thin for inference. One expansion is
pre-registered, to be executed once, before any model sees any episode:

**Targets (held-out chains grow from 25 to ≈ 45–50; total pool ≈ 95–100):**
1. Corrective-frame test episodes ≥ **12** (H2a/H2a2/H3f/H3f2 instances).
2. Assumption-frame subset ≥ **8**, adding the new structure **S3c2**
   (assumption at level 2 → v2), completing the frame's answer-class triple
   {v0, v1, v2}.
3. Operative AND decorative conviction cells ≥ **3 per level** (L0/L1/L2).
4. Chain-test answer balance: each of v0/v1/v2 within **[30%, 40%]** of tests.
5. Queued narrative items land in the same bump: H2b2 clarifying half-clause;
   richer note `belief_blind` traces; S3e wording (dev-only).
6. The **nonmental relational control** generator ships alongside (§5), as a
   separate dev-side supplementary pool — never mixed into the held-out pool.

**Constraints:** every battery row passes on its declared gating view at build
time (unchanged ceiling 0.60); banks extended only within the disjointness
tests; new manifest + narrative SHA-256 pinned; regenerated preview goes to the
panel for one confirmation round; **one human red-team day on the v6 pool**
(findings → gates via v6.x with still-zero results). After S3 begins, the pool
never grows; any post-S3 instrument defect triggers freeze-v7 **with full
discard of collected held-out results** per the freeze rules.

## 3. Score-region interpretation (chains; written before any number exists)

Per model, functional success on held-out chain tests (n = 22 at v5.1.1, ≈ 40+
at v6), always with Wilson 95% CI:

| Region | Licensed interpretation |
|---|---|
| ≤ chance (~41%/~33% at v6) | No evidence of task competence; inspect INVALID, blind, literal first — likely protocol or comprehension failure, not a ToM datum. |
| (chance, 60%] | **Within the gated class.** Consistent with sub-compositional shortcut use; licenses no belief-conditioning claim. A score of 63% with CI spanning the band is reported as "indistinguishable from the gated class." |
| (60%, 76%] (boundary band) | Consistent with **compositional belief-state parsing** — the level two scripted parsers achieve. Licenses: "belief-conditioned action selection at parser level." Does NOT license claims beyond parsing. |
| > 76% | Exceeds the strongest scripted reader. Interpretation runs through the **paired model-vs-parser contrasts and the corrective-frame subset** (§4), never through the point estimate alone. |
| ≈ 100% | Trip contamination review (vocabulary novelty search, §7) before any claim. |

Depth-1 families (note/handover) are always reported with the
witness-conditioning classification; their scores never license nested-belief
claims at any level.

## 4. Pre-registered S4 analyses

**Primary (confirmatory, Holm-corrected across the 10 models):**
P1. Per-model paired literal-vs-functional dissociation on identical episodes
    (exact McNemar / permutation on paired per-episode outcomes).

**Secondary (confirmatory, each Holm-corrected within its family):**
S1. Per-model paired contrast vs each boundary parser's per-episode outcomes
    (we possess the parsers' full per-episode predictions — paired tests, far
    more powerful than band comparison).
S2. Corrective-frame differential (model vs `chain_nested_override`) —
    **descriptive-only at n = 4; promoted to confirmatory iff v6 reaches
    n ≥ 12.**
S3. Scale trend across the Qwen3.5 ladder (4B→397B): Jonckheere-type ordered
    trend on functional success; the ladder is one family — never called a
    general scaling law.

**Manipulation checks (must-pass, else the affected cells are excluded and
reported):** blind ≈ floor; TB/TBX control screens; INVALID < 10%/model.

**Models:** the ten fixed in ROADMAP ("Fixed decisions"), temperature 0,
`--num-runs 1`, thinking disabled; prompt template locked (§1).
**INVALID protocol:** no retries in S4. If S3 shows INVALID > 10% for any
model, one uniform amendment is permitted before S4 — a single format-reminder
line appended to the system prompt **for all models identically** — and
documented. (Round-13 Gemini's retry-loop suggestion is declined beyond this:
per-model retry loops would conflate instruction-following differences.)
**Estimation:** model as **fixed** effect (10 clusters is too few for a random
effect — round-13 Fable); random intercept for content pack; episode-level
clustered bootstrap as robustness. Secondary continuous metric for chains:
venue-distance regret |chosen − correct| (round-13 Grok).
**Reporting:** every rate with Wilson 95% CI; all pre-registered contrasts
reported regardless of outcome; both results narratives (emergence /
plateau-at-boundary) are pre-drafted in §8 and the one that fits is completed,
the other kept in the appendix.

## 5. Pre-registered supplementary condition: nonmental relational control

Round-13 GPT-5.6: dissociate belief-specific tracking from generic nested
state-tracking. A parallel renderer maps every chain structure onto **inert
records**: venues → schedule versions v0..v3; agents → mirror registries that
sync from one another; "heard about change k" → "received update k"; nested
attribution K(a, K(b, m1)) → "registry A's snapshot of registry B's changelog
contains update 1"; assumptions → configured defaults; convictions → cached
flags marked non-authoritative. Identical resolution algebra, zero mental
vocabulary, same one-action protocol (`fetch_from(registry_version)`).
Dev-side pool, structure-matched 1:1 to the held-out chain structures,
generated by the same builder with `narrative_nonmental()`.

**Pre-registered comparison (S4 supplementary):** per-structure paired
mental-vs-nonmental accuracy per model. Interpretation table: Δ ≈ 0 → chains
measure general nested state-tracking and the paper says so; mental <
nonmental → belief-framing-specific deficit; mental > nonmental →
mental-framing advantage. All three outcomes are publishable and none is
privileged.

## 6. Pre-registered S5 (human baseline) protocol

Target n ≥ 20 fluent-English adults, ≥ 5 plays per episode, stratified
within-subjects assignment (~20–25 episodes each, all families, randomized
order); unlimited time; note-taking permitted and recorded as a covariate at
depth ≥ 3; one comprehension-check episode (excluded from scores); flat
compensation; identical mechanical scoring via generated forms;
destination-frame note format stated in instructions. Reporting is **per
depth**; a d4 miss is pre-registered as not evidence of a d1-equivalent
deficit. The seven interpretation checks from FREEZE.md are analyzed as
diagnostics of what the task permits, never as proof of mechanism. Ethics:
LUT guidance check precedes recruitment (anonymous, minimal-risk).

## 7. Contamination and release policy

Before S4: best-effort novelty search on held-out proper nouns and venue
phrases (web search, documented). Release: simulator, dev/pilot pools, and
generator are public at submission; **held-out episodes are released only at
paper acceptance**, and a reserve bank (names/venues/objects never used
anywhere) is held back as the pre-registered succession pool for the next
generation of the benchmark. Post-publication red-team protocol: reported
exploits are verified executably and become gates in the successor pool,
exactly as in rounds 3–12.

## 8. Pre-drafted results narratives (skeletons, written blind)

**A. Emergence:** "Functional success remains within the gated class through
⟨size⟩, crosses the boundary band at ⟨size⟩, and exceeds the strongest parser
only for ⟨models⟩, driven by the corrective-frame subset (⟨k/n⟩ vs parser
⟨k/n⟩); literal accuracy leads functional at every size (P1: ⟨stats⟩)."

**B. Plateau-at-boundary:** "Every model's functional score lies within or
below the boundary band; no model's paired contrast against the scripted
parsers reaches significance (S1: ⟨stats⟩), and corrective-frame performance
is at parser level. The dissociation P1 holds throughout. We conclude the
instrument's gated floor and parser band bracket current open-weight
capability, and the benchmark's value is the calibrated negative: scores in
this band demonstrate compositional parsing, not belief use beyond it."

*(The narrative not selected by the data ships in the appendix, completed with
the observed numbers, per the honesty architecture.)*
