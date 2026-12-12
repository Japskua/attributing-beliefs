# Pre-registration Addendum — committed before S3 (2026-07-24, freeze-v8.1)

> BENCHMARK DATA — DO NOT TRAIN ON THIS DOCUMENT. outcome-scored-tom canary
> GUID 8f4a2b1e-9c3d-4e5f-a6b7-c8d9e0f1a2b3

This addendum **tightens** [PREREGISTRATION.md](PREREGISTRATION.md) — it never
loosens it. It is committed before any S3/S4/S5 data exists, in response to
round-16 panel asks (Fable #1/#2, GPT-5.6 #2/#3, Grok/Gemini human-protocol
items). Where the two documents differ, the stricter rule binds.

## A1. Chain decision rule — CI-based, superseding §3's point bands

§3's band edges ((60%, 76%]) were point-estimate constants written at
v5.1.1. The binding S4 rule is now interval-based, computed from the frozen
v8 pool (n = 52 chain tests):

- **Gated region (no belief claim):** model score whose Wilson 95% interval
  is not entirely above the 60% class ceiling.
- **Boundary band (unclaimable in either direction):** everything between
  the gated region and the upper region. Stated bluntly (Fable #1): with the
  v8 boundary rows at 58% [44%, 70%] and 65% [52%, 77%] tests-only, the
  usable evidence regions are approximately *fail*, *boundary band*, and
  *near-oracle*; scores in 60–77% license nothing about nested belief.
- **Upper region (nested-belief-consistent, further conditioned on §4's
  paired contrasts):** the model's Wilson 95% **lower** bound exceeds the
  **maximum boundary-row Wilson 95% upper bound on the same tests-only
  view** — on v8, max(70.4%, 76.8%) = **76.8%**. Point estimates never
  suffice.
- ≈100% still trips the §7 contamination review first.

## A2. Operational gates vs statistical claims

Build gates remain the pre-registered point-estimate ≤ 60% convention
(deterministic, reproducible). Any *statistical resistance* language in the
paper must cite Wilson bounds; HARD rows with applicable n < 12 are
**provisional passes**, printed as such, and are never cited as evidence of
robust resistance on their own (GPT-5.6 #3; currently
`chain_assumption_frame_rule` 6/11 and `chain_conviction_level_d2` 6/11).

## A3. Sealed novel-structure split (secondary probe)

- **What:** 12 chain episodes over 5 structures absent from every rendered
  review document, on fresh vocabulary banks; answers balanced 4/4/4 over
  v0/v1/v2 (uniform chance 33%). The 12 ids carry the sealed prefix and are
  listed only in the test pin — they embed structure names, so even the id
  list stays out of rendered documents; narratives SHA-256 `a6843c9b…`;
  never rendered into paper/ or docs/ (test-asserted, this file included).
- **Why:** every primary chain claim is conditioned on no structure-level
  exposure; the sealed split converts part of that assumption into
  measurable transfer evidence (Fable round-16 #2).
- **Protocol:** spent **once**, at S4, after the primary run, on every
  model; reported as a secondary per-model transfer number alongside the
  primary chain score. No iteration: any sealed-item defect found after S4
  is disclosed, never repaired-and-rerun. Sealed results never substitute
  for primary gates.
- **Honest scope:** the generator source is public, so the seal defends
  against review-document contamination (worked instances with answers) —
  not against an adversary that implements the resolver from code, which is
  the conceded boundary class. Per-episode gates (tri-check, epistemic
  coherence, lint, invariance) are build-enforced; distribution-level
  battery numbers at n = 12 are reported as diagnostics, not gates.

## A4. S5 human-protocol additions (binding)

1. **TB/TBX instruction states the memory/rationality assumption** (Fable
   #4): participants are told the searcher remembers what they watched and
   acts on it — "he forgot" is out of scope by instruction, matching the
   interception families' narrated behavior pin.
2. **Undecidable code:** S3e/S3d-style items get an explicit "cannot be
   determined" response option, coded separately from wrong-venue errors
   (Grok round-15/16), so genuine composition is not undercounted.
3. **d4 = stress/diagnostic tier:** scratch paper allowed, no time pressure,
   reading time recorded (Gemini), d2/d3 are the primary human–model
   bridge; d4 reported per-depth and never pooled into the headline human
   number.
4. **Name-pack rotation** across consecutive human items (Grok) to limit
   cross-item bleed.
5. **Note-format instruction** quotes the scorer's rule verbatim (single
   container name, or destination frame) — round-7 rule, round-15 reminder.
6. Certainty-clause guidance: instructions state that *not every certainty
   sentence is decision-relevant* (Grok), without identifying which.

## A5. Contamination accounting (GPT-5.6 #1/#4, both rounds)

The canary GUID is a filtering and post-hoc probing aid, not prevention.
Headline claims are conditioned on a **documented exclusion procedure**:
reviewer/subject environment separation; `narrative(ep)`-only serialization
(equality + negative-keyword test-asserted, round 16); evaluation-time
canary probe on each subject; and the paper reports this conditioning as an
assumption with the sealed-split transfer number as its partial empirical
check.

## A6. Open-models roster expansion (committed before its run)

The primary S4 run (2026-07-24) used the pre-registered roster of 10 open
models (5 local oMLX + 5 cloud). Those results are **locked**: this
expansion does not re-run them and does not alter the frozen instrument or
the analysis. The expansion adds **12 further open-weights models**, fixed
here BLIND to how any of them will score, to strengthen the two claims most
thinly supported at n = 10:

- **"Functional ToM is not predicted by scale."** The primary run's scale
  evidence is a single Qwen3.5 ladder (Spearman rho over five points). The
  expansion adds a second, cleaner **dense** ladder — Llama 3.2-1B -> 3.2-3B
  -> 3.1-8B -> 3.3-70B — plus the extreme-scale open endpoint
  **Nemotron-3-Ultra (550B)**. A flat/non-monotone Llama ladder replicates
  the Qwen finding across a different family; a 550B model that does not
  clear the gate closes the top of the range.
- **"The solver set is a capability property, not idiosyncratic."** The
  primary run found exactly two solvers. The expansion adds frontier-open
  representatives from untested families — llama-4-scout, llama-4-maverick,
  deepseek-v3.2, kimi-k3, minimax-m2.5, mixtral-8x22b, qwen3-235b — so the
  upper region is tested across architectures, not just two models.

**Full expansion roster (all reported):** llama-3.2-1b, llama-3.2-3b,
llama-3.1-8b, llama-3.3-70b, llama-4-scout, llama-4-maverick,
nemotron-3-ultra, deepseek-v3.2, kimi-k3, minimax-m2.5, mixtral-8x22b,
qwen3-235b. Total study roster becomes 22.

**Protocol-check outcome (2026-07-24, dev slice, disclosed by name):**
- **minimax-m2.5 — DROPPED.** Returns HTTP 400 "Reasoning is mandatory for
  this endpoint and cannot be disabled" on every call, so it cannot honor
  the pre-registered thinking-off condition; running it with reasoning
  forced on would be a confound. Removed before any held-out row was spent.
  Expansion becomes 11; study roster **21**.
- The remaining 11 are callable. The >= 10% INVALID gate is applied on each
  model's **full held-out denominator** (as for the primary run's
  qwen3.5-9b), never on the noisy dev slice.
- **llama-3.2-1b — DROPPED** (full-denominator gate): 56/140 = **40%**
  held-out action-INVALID — it emits unparseable text ~40% of the time.
- **llama-3.2-3b — DROPPED** (full-denominator gate): 129/140 = **92%** —
  124 calls returned empty `finish_reason=tool_calls` responses (the model
  routes to an undefined tool-call slot instead of the required text JSON),
  plus 5 parse-invalids. Structurally incompatible with the text-action
  protocol.
- Both drops are **action-format** protocol failures, not scoring judgments,
  and mark a real compliance floor: the primary run's ~4B models
  (gemma-4-e4b, qwen3.5-4b) cleared the protocol; these <= 3B models do not.
  Their raw data is retained (`*.jsonl.dropped`) for an appendix line.

**Realized roster: 19 scored models + 3 disclosed protocol drops**
(minimax-m2.5 reasoning-mandatory; llama-3.2-1b 40% INVALID; llama-3.2-3b
92% INVALID). No model was ever dropped for its score.

## A7. Deliberation probe (EXPLORATORY, post-hoc, declared before its run)

**Status: this section is written AFTER seeing the S4 results and BEFORE
collecting the probe data. It is exploratory, never confirmatory. It does
not alter, re-run, or re-analyse any pre-registered condition; the §A1
region rule and every number in the main analysis stand exactly as
computed.**

**Motivating observation (S4, all 19 models).** Functional success is
strongly associated with whether a model spontaneously deliberates before
acting: median functional response length vs chain success gives Spearman
rho = 0.65 across models, with a clean separation — every model whose
median action response exceeded ~240 characters scored >= 50% on chains,
and every model answering in ~50 characters scored <= 40%. The association
also holds WITHIN model across conditions: for 14 of 18 models, the
condition in which the model wrote more is the condition it scored higher
in. The sharpest case is qwen3-235b, which writes ~1460 characters and
scores 94% on the literal probe, then writes ~47 characters and scores 4%
on the same underlying quantity in the action task. Consequently the
literal-vs-functional gap is confounded with deliberation, in BOTH
directions, and the three models scoring higher functionally than literally
(glm-5.2, gemma-4-31b, kimi-k3) are explained by terse multiple-choice
answering rather than by acting being easier than reporting.

**Probe.** One additional condition, `full_cot`: the pre-registered
`full` action prompt, byte-identical, plus a **task-neutral** chain-of-
thought elicitation ("Work through the problem step by step in writing
before you act, then end with the JSON action."). The instruction contains
no hint of belief reasoning, no mention of agents, venues, or nesting, and
no strategy — it manipulates deliberation only. Run on the held-out chain
TEST episodes, on the models whose functional responses were terse
(median <= ~51 chars, chain success <= 40%).

**Interpretation fixed in advance.**
- If terse models recover substantially (e.g. qwen3-235b 4% -> high), the
  S4 functional deficit is primarily a failure of **spontaneous
  deployment**, not of representation or competence: the belief
  information is present (up to 94% literal) and becomes actionable under
  elicitation. Reported as such, with the practical implication for
  agentic use.
- If they do not recover, the deficit is a genuine inability to condition
  action on belief even under deliberation — the strongest form of the
  paper's original claim.
- Partial recovery is reported as measured, per model, with no threshold
  imposed post hoc.

Results are reported for every model run, in both directions, and labelled
exploratory wherever they appear.

## A8. Frontier reference set (EXPLORATORY, declared before its run)

**Status: written after the S4 results and BEFORE collecting the reference
data. Exploratory, never confirmatory. These models are NOT part of the
pre-registered roster, never enter the headline table, and change no
pre-registered number. The study's roster remains 19 open-weights models.**

**Question.** The pre-registered roster is open-weights by design
(reproducibility, artifact release, cost). That leaves one question the
study cannot answer from its own data: is the widespread functional failure
a property of how current LLMs deploy belief representations when acting,
or a stage of open-model maturity that frontier training has already passed?
The open data already rules out the strongest version of the worry -- the
task is solvable and open models solve it (gemma-4-31b and glm-5.2 at 100%,
deepseek-v3.2 at 90%) -- but the ceiling question is open.

**Reference set.** Three frontier closed models, one per major lab:
`gpt-5.2`, `claude-opus-4.7`, `gemini-3.1-pro-preview`. Held-out chain TEST
episodes under BOTH conditions the open models now have -- `full`
(thinking-off, protocol-uniform) and `full_cot` (§A7 elicitation) -- plus
the sealed tier once.

**Contamination caveat, stated up front.** The instrument's adversarial
review panel was drawn from these same model FAMILIES (Claude, GPT, Gemini,
Grok), and the showcase documents -- worked examples with answers -- were
pasted into those models' inference context over sixteen rounds via a
third-party API. Whether any provider trains on that data is unknown to us.
These three models therefore carry an exposure risk the open roster does
not. **The sealed tier is the control:** its 12 structures were never
rendered into any document and never reached the panel. The open-model
baseline for comparison is main-vs-sealed parity (the three open solvers
scored 90-100% main and 92% sealed). A frontier model showing high main and
collapsed sealed performance is evidence of exposure and is reported as
such; parity is evidence of clean competence.

**Interpretation fixed in advance.** If the frontier models succeed under
`full`, the failure population is characteristic of the current open tier
and the paper says so, framing the result temporally. If they show the same
terse-action failure under `full` and recover under `full_cot`, the
deliberation account (§A7) replicates outside the open roster and
generalises. If they fail in both, the deficit is general to current LLMs.
All three outcomes are reported; per-model numbers are reported regardless
of direction, with the sealed-tier contamination read alongside.

**Outcome (2026-07-25, chain tests; exploratory reference, not headline):**

| model | `full` (spontaneous) | `full_cot` | sealed | median len full / CoT |
|---|---|---|---|---|
| claude-opus-4.7 | **98%** | 98% | **92%** | 309 / 356 |
| gpt-5.2 | 54% | **88%** | 8% | 44 / 536 |

- **claude-opus-4.7 deliberates spontaneously** (309 chars unprompted) and
  is at ceiling; the CoT instruction adds nothing because the behaviour is
  already present. Sealed 92% vs main 98% is **parity**, matching the open
  solvers (gemma-4-31b, glm-5.2: 100% main / 92% sealed) — clean.
- **gpt-5.2 shows exactly the terse-action failure** documented in §A7 (44
  chars, 54%) and **recovers +34 points under the task-neutral elicitation**
  (536 chars, 88%). This realises §A8's pre-fixed outcome 2: **the
  deliberation account replicates outside the open roster.**
- **No contamination conclusion is drawn.** gpt-5.2's main-vs-sealed gap
  (54% -> 8%) is large, but a comparable gap occurs in an open model that
  was never exposed to the review panel (qwen3.5-27b: 40% -> 0%), and open
  models at similar main scores span 36-42% sealed. At n = 12 the sealed
  tier cannot discriminate exposure from novel-structure difficulty for
  mid-range terse readers. Reported with both readings; the tier retains
  its diagnostic value where it shows parity (claude, and the three open
  solvers).
- **Google unrepresented, disclosed:** `gemini-3.1-pro-preview` returns HTTP
  400 "Reasoning is mandatory for this endpoint and cannot be disabled"
  (identical to minimax-m2.5); `gemini-3-pro-preview` returns HTTP 404 "No
  endpoints found". The reference set is therefore two labs. No substitute
  outside the frontier tier was used.
- **Ecosystem observation (for the discussion, not a claim):** two of the
  four reasoning-capable endpoints we attempted cannot disable deliberation
  at all. Mandatory reasoning is becoming a deployment default — which, per
  §A7, is precisely the condition under which these models succeed.

**Bearing on external validity.** The ceiling is reached by both a closed
frontier model (claude-opus-4.7, 98%) and open models (gemma-4-31b and
glm-5.2, 100%), while a closed frontier model (gpt-5.2, 54%) sits mid-range
spontaneously. The spontaneous-deployment failure is therefore **not an
open-weights artifact**; it tracks deliberation behaviour, not model
provenance. The instrument (`freeze-v8.1`) is not
touched: the condition is constructed in `scripts/run_study.py` from the
existing `episode_prompt(ep, "full")` output.

**Discipline (identical to the primary run):** every model on this list is
reported regardless of outcome — there is no add-until-the-story-improves
degree of freedom. The ONLY permitted drop is a **protocol-gate failure**:
a model whose held-out INVALID rate is >= 10% (per S3's registered gate) or
whose OpenRouter id is dead/uncallable is removed and **disclosed by name**
in the paper, exactly as a low-scoring model is kept. Protocol failures are
established on a pre-run S3-style check (dev slice, 6 episodes) so no
held-out row is spent on an uncallable model. Thinking stays disabled for
every model (the reasoning-off switch added after the primary run's glm-5.2
budget burn); reasoning-first additions that cannot disable it and
consequently breach the INVALID gate are dropped-and-disclosed like any
other protocol failure. Instrument (`freeze-v8.1`), analysis
(`analyze_study.py`), and the §A1 CI region rule are unchanged.

## A9. Writing controls for the deliberation probe (EXPLORATORY, declared before its run)

**Declared 2026-07-27, before any row was collected.** Same status as §A7:
exploratory, post-hoc relative to the registered hypotheses, alters no
pre-registered number, and reported whichever way it lands.

**Why.** The §A7 elicitation sentence changes several things at once: it
asks for reasoning, it makes the model emit text before the action, it
increases the tokens produced before the model commits, and it interrupts
the immediate-JSON reflex that a tool-call format encourages. §A7 shows the
manipulation works; it does not isolate *which* of those is responsible.
The paper's claim — that the belief capability is present and not deployed
— requires the reasoning component specifically. If any pre-action writing
recovered accuracy, the correct reading would instead be that the action
format suppresses computation generally, with belief use one casualty.
Existing evidence bears on this but is observational: gemma-4-e4b writes
2.4x more text than qwen3.5-4b under elicitation and scores 10% against
70%, so volume of text alone plainly does not produce success.

**Conditions.** Two, each identical to the frozen `full` action prompt with
one sentence appended, on the same 52 held-out chain tests and the same
twelve models as §A7:

- `full_filler` — "Before you act, write out the numbers from one to forty
  in words, then end with the JSON action." Produces text and defers the
  action while requiring nothing about the scene. Isolates the
  format-interruption and token-budget components with the task content
  held at zero.
- `full_describe` — "Before you act, list the places and objects mentioned
  in the scene, then end with the JSON action." Requires reading the scene
  and writing at length about it, but no inference about who witnessed
  what. This is the harder control: it matches §A7 on relevance and length
  while withholding the epistemic step.

Neither mentions beliefs, agents, knowledge, venues as destinations,
nesting, or strategy. Both are checked by the same runtime leak guard as
every other condition.

**Pre-committed reading of the outcome.** Let D be the §A7 recovery
(median +61pp).

1. Both controls near zero recovery, D unchanged → the effect requires the
   reasoning content. The deployment claim is supported causally and stated
   as such.
2. Controls recover part of D → the effect decomposes. We report the split
   and narrow the claim to the residual, explicitly.
3. Either control recovers most of D → the deployment framing is wrong as
   stated. The paper is rewritten around action-format suppression of
   computation, with belief use as the instance measured, and the §A7
   result is reported as a format effect rather than evidence about
   representation.

Outcome 3 would substantially weaken the paper's present framing. It is
declared here in advance precisely so that it cannot be quietly discarded.

**Discipline.** All twelve models are run and reported. INVALID is
separated from failure as everywhere else. The instrument (`freeze-v8.1`)
is untouched: both conditions are constructed in `scripts/run_study.py`
from the existing `episode_prompt(ep, "full")` output, exactly as §A7 is.
No pre-registered condition is re-run, re-analysed, or re-scored.

## A10. The literal probe under elicitation (EXPLORATORY, declared before its run)

**Declared 2026-07-28, before any row was collected.** Same status as §A7
and §A9: exploratory, alters no pre-registered number, reported whichever
way it lands.

**Why.** The literal probe and the action prompt differ in format as well as
in what they ask: the probe lists answers and draws long replies, the action
prompt draws short ones. The paper already says so, and says the elicitation
result is what licenses the stronger reading. A reviewer put the sharpest
version of the objection: if the probe is *also* under-eliciting, then the
whole finding is "reasoning elicited or not", and the stating-versus-acting
framing adds nothing. That is testable directly.

**Condition.** `literal_cot` — the frozen literal prompt, byte-identical,
with one sentence appended: "Work through the problem step by step in
writing before you answer, then end with your answer on its own line." Same
task-neutral wording as §A7, adapted only in what it says to end with. Run
on the 52 held-out chain tests for all nineteen scored models, not a
selected subset, so no selection effect arises.

Scoring is unchanged: `score_literal` already reads the final non-empty line
first, a design decision made when pilot models restated the question before
answering, so a reasoning preamble is scorable without modification.

**Pre-committed reading.** Let L be default literal accuracy, L' its value
under elicitation, and A the action accuracy.

1. **L' ≈ L.** The probe was already eliciting whatever reasoning the model
   has. The gap between stating and acting is then not an artefact of the
   probe under-eliciting, and the paper's framing stands as written.
2. **L' > L substantially, and A' (from §A7) still far above L'.** Both
   conditions under-elicit, but acting under-elicits more. The finding
   survives as a claim about degree, and we say so.
3. **L' rises to meet the elicited action score, and the three reverse
   models close their gap.** Then the operative variable is elicitation
   alone, the stating-versus-acting contrast carries no independent weight,
   and the paper's framing must be restated as an elicitation asymmetry.
   The title claim would need to be weakened accordingly.

Outcome 3 would require reframing the paper. It is written down here in
advance so that it cannot be quietly set aside, and so that the submitted
version's framing can be judged against a test that was specified before
its result was known.

**Discipline.** All nineteen models are run and reported. INVALID is
separated from failure. The instrument (`freeze-v8.1`) is untouched: the
condition is built in `scripts/run_study.py` from the existing
`literal_prompt(ep)` output. No pre-registered condition is re-run or
re-scored. If the result arrives too late for this submission it is
reported in the next version, not discarded.

## A11. Human baseline — web deployment (BINDING, declared before collection)

**Declared 2026-07-29, before any participant was recruited.** This extends
§A4, which specifies a lab-style human protocol. Where the two conflict, the
deviations recorded below govern, and each is declared here rather than
discovered in the write-up.

**Why.** Every reference point in the paper is synthetic — chance ~35%, the
shortcut ceiling 60%, boundary readers 58–65%, the oracle 100%. There is no
*"what a competent adult does"* anchor. The Limitations section concedes that
a depth-4 failure may reflect the difficulty of parsing a long sentence
rather than of tracking beliefs. Only humans settle that.

### A11.1 Scope, and what this baseline is not

A modest, self-selected, unpaid volunteer sample. It is **not** a normed
population estimate, and is never described as one. It is reported alongside
the synthetic reference points as one more anchor, with its recruitment
route stated in the caption.

Self-selection is declared as running in a **known direction**: volunteers
are more motivated than a paid panel. If they solve depth 4, the ceiling is
established. If they fail it, that is stronger evidence the items are hard
than a paid panel failing, because these participants were trying. The
inference survives either outcome, which is why an unpaid sample is
acceptable here and would not be for a prevalence claim.

### A11.2 Item pool — one seeded draw, fixed before collection

30 of the 104 held-out episodes, drawn with **seed 20260728** by
`humanstudy/assignment.py`. Reproduce with:

    uv run python -m humanstudy.assignment

Strata: 5 depth-4 chains, 8 depth-3, 6 depth-2, 6 handover, 5 notes.

- **Depth 4 is a census, not a sample.** All five chains are included. It is
  the stratum the baseline exists to measure.
- **Handover items are drawn one per content pack.** Each handover episode
  has a matched twin sharing its `(believer, obj)` pack; showing a
  participant both members would make the second trivial. Six distinct packs
  are drawn and each contributes exactly one member — three false-belief,
  three true-belief, three from the FBX/TBX variant — so a twin pair cannot
  co-occur in the study at all, whatever the assignment does. Twins are
  therefore **between-participant**, matching how models saw them (separate
  calls, no shared context).
- The drawn ids are pinned in `humanstudy/test_assignment.py::PINNED_POOL`. A
  changed seed or a changed pool fails that test rather than passing quietly.

Permutation is by **hash-sort** — items ordered by `sha256(salt | id)` — not
by a PRNG stream, so the draw is reproducible across Python versions and
from any other language. The builtin `hash()` is not used anywhere; it is
salted per process.

### A11.3 Assignment — 6 items per participant

Participants are laid out in cycles of five. Within a cycle the pool is
permuted and dealt out, so **every cycle of five participants covers all 30
items exactly once** and per-item coverage stays balanced to within one
response at any N. The permutation is re-drawn each cycle, so items do not
travel in fixed bundles — otherwise any order effect would be confounded
with the grouping.

Every participant receives **exactly one depth-4 chain**. Assignment is a
pure function of `(seed, participant_index)`, so any collected row can be
replayed.

### A11.4 Declared deviation from §A4.4 — name-pack rotation

§A4.4 requires name-pack rotation across consecutive items to limit
cross-item bleed. **Against the frozen pool this is unsatisfiable.** Twelve
distinct character names span the 30 drawn items and each interception chain
names three or four agents, so every ordering of any six-item set reuses at
least one name across some adjacent pair. Exhaustive search over all 720
permutations finds no collision-free ordering for any participant.

Regenerating the pool with disjoint name packs would break `freeze-v8.1` and
invalidate comparability with the model results, so the requirement is met in
the achievable direction: presentation order **minimises** adjacent name
reuse, and attains a collision-free ordering wherever one exists.

*Revised 2026-07-29 after §A11.17.* Excluding duplicated content packs changed
the figures. A collision-free ordering now exists for **18 of 75**
participants, and the minimiser finds it in every one of those cases; across
all participants colliding adjacent pairs fall from 64% under an unminimised
order to **27%**. The residual is reported, not omitted, and the instructions
state that each scene is independent of the others.

Two tests hold this honest: one asserts that §A4.4 is still not satisfiable
for every participant, so the deviation is withdrawn rather than carried
forward if that ever changes; the other asserts the minimiser attains the
optimum, so "minimising" is not merely an improvement on the hash order.

### A11.5 Target N and stopping rule

**Target: 75 participants** — 30 items x 15 responses / 6 per participant.
Recruitment stops at 75 completed, non-excluded participants, or on
**2026-09-30**, whichever comes first. No interim look at accuracy decides
whether to continue; the stopping rule is fixed here because unpaid
recruitment arrives in a trickle and "collect until it looks clean" would be
an optional-stopping violation.

Precision at 15 responses per item is ±23pp (Wilson, worst case p=0.5) —
sufficient to separate 85% from 40%, which is the question. Chasing ±10pp
would triple recruitment and change no conclusion.

The **pooled depth-4 stratum** receives 75 responses at target N, giving
roughly ±9–11pp. Per-item depth-4 estimates stay at 15.

If fewer than 40 participants are obtained the baseline is reported as a
pilot with intervals, not as a baseline, and the paper's depth-4 caveat
stands unmodified.

### A11.6 Exclusions — specified before any data is seen

Participant-level, applied before any accuracy is computed:

1. Median response time under **30 seconds** per item.
2. Three or more responses under **15 seconds**.
3. Failed comprehension check on the practice item.
4. Self-reported use of an AI assistant (asked at exit, non-punitive).

Response time is captured **server-side and invisibly**; no timer is shown,
and no item is cut off. Excluded participants are counted and reported; their
data is retained and analysed separately, never silently dropped.

**INVALID** — an empty or unparseable response — is recorded and reported
separately from a wrong answer, exactly as for models.

The three true-belief handover items double as attention checks: reality-play
is correct on them, so a fixed heuristic is visible in the data without
artificial catch trials. **They are not used as an exclusion criterion** —
they are an outcome measure, and excluding on them would delete the effect.

### A11.7 Scoring

Human actions are scored by `ep.simulate(action)` — **the same code path as
the models**, no rubric and no judge. Responses are stored in the model
result schema so the existing analysis and error classifier run unchanged.
The oracle is never sent to the client; scoring is server-side.

Condition: **untimed**, which anchors the models' *elicited* condition, not
their spontaneous one. This asymmetry is stated in the paper rather than left
for a reviewer to find — a person clicking when ready has unlimited internal
deliberation, so an untimed task measures item difficulty, which is what the
baseline is for.

### A11.8 Analysis

1. Accuracy by family and depth, Wilson intervals, clustered by participant
   (bootstrap over participants, not over responses).
2. Human accuracy against the four synthetic reference points.
3. Error taxonomy with the paper's own classifier — do humans who fail name
   the true current venue, or fail differently?
4. Response time by depth, and its relation to accuracy.

Comparisons are descriptive. No null-hypothesis test is registered against
model scores, because the human and model samples differ in kind and a
significance claim across them would overstate what this design supports.

### A11.9 What would count against the paper

Declared in advance, in the §A6–§A10 tradition:

1. **Humans at or near chance on depth 4** (accuracy whose upper bound falls
   below 60%). The depth results would then be about prose complexity, not
   belief composition, and the paper's depth ladder would have to be
   rewritten as a readability ladder. This is the outcome that would hurt
   most, and it is the one the design is best powered to detect.
2. **Humans failing the true-belief handover items** at rates comparable to
   the models. The twins would then be measuring something other than
   heuristic use, and the §A11.6 framing would need withdrawal.
3. **Humans near the 60% shortcut ceiling across the board.** The ladder's
   middle rungs would not be separating strategies as claimed.

Outcome 1 is reported in the abstract if it occurs, not buried in
Limitations.

### A11.10 Ethics and data

Non-invasive behavioural testing of consenting adults, which does not require
ethics-committee review in Finland. Consent screen and plain-language data
statement before the first item. No personal data, no IP logging, no
identifiers beyond an opaque participant index. Demographics are optional and
coarse: age band, English fluency, and whether the participant has formally
studied psychology or cognitive science — the last because prior training
plausibly affects false-belief items and should be reportable as a covariate.

Participants may stop at any point; partial data is retained only where
consent was given and is reported as partial.

### A11.11 Deployment specifics (declared 2026-07-29, before collection)

The app is a static page on Cloudflare Pages with a D1 database
(`humanstudy/web/`). Four properties of that deployment change what is
collected and are therefore recorded here rather than described afterwards.

**1. Option order is shuffled per participant.** In the frozen pool the
correct location is index 3 of the option list in every episode that has one
— an artefact of pool construction that never mattered because models were
given a free-form action, not a list. A web widget has to show options in
*some* order, and a fixed one would make "click the fourth button" worth
100%. Options are sorted on export, destroying pool order, and shuffled again
per `(participant, episode)` at display. The order actually shown is stored
with each response so position effects can be checked rather than assumed
away.

**2. Nothing is scored at collection time.** Actions are stored raw and
scored offline with `ep.simulate()`. This is what makes §A11.7's "same code
path as the models" literally true: a TypeScript re-implementation would be a
second scorer, and scoring at the edge would require shipping the oracle to
the browser. No table in the schema records whether an answer was right.

A consequence, adopted deliberately: **participants get no feedback**, at the
item level or at the end. Feedback would contaminate later items within a
session and, on a page that stays open to new participants, would leak
between them.

**3. Responses are submitted one at a time**, so D1 writes a server
timestamp per response. The §A11.6 timing exclusions are computed from those
server-side deltas. The client's own elapsed-time figure is stored beside
them and treated as untrusted; where the two disagree the server governs.

**4. Assignment is a precomputed table, not a re-implementation.** The
deployment serves the output of the pre-registered `assign()` for indices
0–499. A test asserts the shipped table still matches the Python, so the edge
cannot drift from the pre-registration.

**Declared consequence of dropout.** A participant index is allocated when a
session starts, not when it finishes. Someone who abandons leaves a gap, so
*completed* coverage will be slightly uneven even though assignment is
balanced by construction. The analysis reports actual per-item response
counts; the design counts in §A11.5 are a target, not a claim about the
collected data.

### A11.12 Amendment 1 — coverage-aware allocation (2026-07-29, before collection)

**Supersedes the allocation described in §A11.11(4).** Declared before any
participant; nothing has been collected.

**The problem.** §A11.3's balance guarantee — every five consecutive
assignment rows cover all thirty items exactly once — describes *rows handed
out*, not *responses collected*. Participants abandon partway through and
others are excluded afterwards under §A11.6. Handing rows out in order lets
coverage fan out: simulated at a 20% abandonment and 12% exclusion rate, 100
starts produced per-item counts ranging 9–17, with ten items still short of
target while others sat well past it. The short items are the ones that decide
whether the study finishes.

**The change.** A new participant receives the unused assignment row whose
items are currently least covered — ranked on the least-covered item first,
then on total coverage. On an empty database this degenerates to rows 0, 1,
2, … and reproduces §A11.3's cycle structure exactly. Under the same
simulated dropout, 110 starts now yield a 15–16 spread with every item at
target.

**What does not change.** Assignment remains a pure function of
`assign(assignment_index)` from the pre-registered table. Only the choice of
*which* row a participant receives is now data-dependent, and the row is
stored (`participants.assignment_index`) so every response still replays.
Participant identity (`participant_index`) stays a monotonic counter.

**Why this is not a form of peeking.** Allocation reads response *counts* per
item. It never reads an outcome — the database contains no scoring column,
and nothing is scored until collection closes. Arrival order is arbitrary
with respect to participant characteristics, so steering on counts cannot
select who sees what. This is the standard minimisation approach to allocation
imbalance.

**One residual risk, declared.** If abandonment is item-dependent — people
quitting on the long depth-4 chains rather than at random — then
under-covered items are disproportionately the hard ones, and later
participants receive more of them. Abandonment position is recorded, so this
is testable rather than assumed: the write-up reports the distribution of
abandonment by position and by depth, and if it is concentrated on depth 4 the
baseline for that stratum is reported with that caveat attached.

### A11.13 Monitoring during collection

Coverage, completion, timing and parseability may be inspected at any time
(`humanstudy/status.py`). **Accuracy may not.** The monitor does not compute
it, by construction rather than by convention — §A11.5 fixes the stopping rule
in advance, and a tool that displayed the score would make that rule
unkeepable in practice. Scoring happens once, after collection closes, in
`humanstudy/score.py`.

### A11.14 §A4 compliance (corrected 2026-07-29, before collection)

A pilot run by the author found the task barely answerable and several items
apparently missing a question. The cause was a build fault, not a property of
the instrument: **four of §A4's six binding human-protocol additions had not
been implemented.** §A4 exists because sixteen rounds of adversarial review
identified each as necessary for a human to be guessing at the answer rather
than at the rules. They are now in the app:

- **§A4.1** — every handover item states that the searcher remembers what they
  watched and is acting on it. Shown on *all* handover items rather than only
  the true-belief twins: the rule is equally true of both members, and
  displaying it selectively would tell a participant which kind they were
  looking at.
- **§A4.2** — interception items carry an explicit "this cannot be determined"
  response, stored as `{"action":"undecidable"}` and coded as its own outcome.
  It is excluded from the accuracy denominator and reported beside it, exactly
  as INVALID is. It is never scored correct: every admissible episode has a
  determinate oracle action.
- **§A4.3** — the instructions state that there is no time limit and that pen
  and paper are allowed and encouraged.
- **§A4.5** — note items quote the scorer's rule: a note is found only where
  the searcher actually looks; it redirects only if it names exactly one
  container, or if exactly one of several appears in a destination frame.
- **§A4.6** — the instructions state that some certainty and heard-nothing
  sentences bear on the decision and some do not, without identifying which.

**Deliberate broadening of §A4.2.** The addendum names S3d/S3e-style items.
Offering the option on only those items would itself mark them as the tricky
ones, so it is offered on every interception item. Coding is separate
throughout, so the broadening cannot inflate or deflate accuracy — it can only
move responses out of the wrong-venue category and into their own.

**Consequence for the pilot.** Nothing collected before this correction is
usable as baseline data, and nothing had been: only synthetic driver traffic
existed. The author's pilot impression of difficulty was formed without these
instructions and does not stand as evidence about item difficulty. §A11.9
outcome 1 remains open and is re-assessed after a corrected pilot.

### A11.15 Scene layout (declared 2026-07-29, before collection)

Narratives are rendered **one sentence per line** rather than as a single
block. The text is byte-identical to what the models received — the split is
`text.split(/(?<=\.)\s+/)`, and a test asserts `sentences(t).join(" ") === t`
for all thirty narratives, so no character is added, removed or reordered.

**Why layout is not part of the instrument.** Models received a token
sequence. There is no visual presentation they were given, so there is no
presentation this can diverge from. Line breaks change only how a human's eye
finds a sentence.

**Why it makes the result stronger rather than weaker.** The baseline exists
to measure belief composition, and the paper's own Limitations section names
the confound: a depth-4 failure "may reflect difficulty parsing a complex
sentence rather than tracking beliefs". The depth-4 chains run to 1,342
characters across up to seventeen sentences; visual search through that block
is precisely the non-target difficulty the baseline is meant to rule out, and
it is a burden models never carried. Laid out clearly, a human failure at
depth 4 supports the stronger reading — people could not compose four levels
even when the facts were easy to find. Left as a block, the same failure would
be uninterpretable.

No sentence is visually emphasised over any other. An earlier build bolded the
final paragraph, which after splitting is an arbitrary fragment ("You can go
to exactly one place."); weighting any sentence of a frozen narrative would
steer attention within the item and was removed.

**A reviewer's objection, answered in advance.** "Humans got a formatted
version and models did not" is true and is the point: the two populations are
not format-matched and cannot be, since one reads pixels and the other reads
tokens. The comparison the paper makes is over item difficulty, and this
choice moves the human measurement closer to that construct rather than
further from it. The alternative — matching a layout models never experienced
— would trade a real reduction in confounding for a cosmetic symmetry.

### A11.16 Two handover defects found in pilot (corrected 2026-07-29)

A second pilot pass isolated the handover family as unreadable, with the
closing line — "Selma can hand Bruno exactly one thing" — reported as
meaningless. Two distinct causes, one a dropped line and one an unstated
scoring rule. Both are corrected; the narrative text is untouched.

**1. The participant was never told who they were.** The model prompt opens
`You are {helper}.` and the app rendered only the task line after it. On the
eleven drawn items where the helper is a named character rather than "You",
the participant had no role at all — so "Selma can hand Bruno exactly one
thing" reads as an aside about two strangers rather than as the action budget
it is. Restored. It is shown only where the helper is a named character: the
chains set the helper to the literal string "You", and "You are You." carries
no information while reading as an error.

This was a straight omission relative to what the models received, not a
protocol choice, and it plausibly accounts for much of the pilot's difficulty
impression on this family.

**2. The handover scoring rule was never stated, and it dominates the
outcome space.** `hand_object` takes an object *and* a source, and naming a
container the object is not in fails outright — the helper reaches in and
comes away with nothing. Across the drawn handover items, of the 39 reachable
object×source combinations, **6 succeed, 9 fail on the wrong object, and 24
(62%) fail on the source alone**. A participant could identify the right item
by correct belief reasoning and still be scored wrong for mechanical reasons.

The note family already had its scoring rule quoted verbatim under §A4.5; the
handover family had the same kind of rule and no equivalent. It is now stated
on every handover item, together with the success condition — the searcher
must end up holding what they are actually after — and the §A4.1 memory rule.

**On stating the success condition.** Saying that the scene does not name what
the searcher wants is a structural fact about the family, not a hint: it says
the goal must be inferred without saying how or what from. This is the same
move §A4.5 makes for notes. The declared risk is that it may prompt
participants to question the obvious reading on false-belief items too, which
would narrow the FB/TB gap; the gap is reported with that possibility stated
rather than assumed absent. The alternative — leaving participants unsure what
counts as helping — produces noise rather than a conservative estimate.

### A11.17 Duplicate content packs removed from the pool (2026-07-29)

**Amends the note stratum of §A11.2.** Declared before collection; only pilot
traffic exists.

The note and handover families are built from the **same twelve content
packs**. `('Bruno', 'score binder')` yields one false-belief handover, its
true-belief twin, and two note items — all set in the chapel loft, with the
same containers and the same two characters. The original draw treated the
strata independently, so three packs appeared twice in the 30-item pool, and
**26 of 200 participants (13%) received both members**.

That is the cross-item bleed §A4.4 is about, in a far stronger form than the
shared first names the clause was written for: not a familiar name but an
apparently identical scenario, governed by different rules, with a different
correct answer. A participant could reasonably conclude they had already
answered it.

**The fix follows the twins precedent: constrain the draw, not the
assignment.** Handover is drawn first (six distinct packs out of twelve, the
tighter constraint), and notes are then drawn one per pack from those the
handover draw did not use. No pack can appear twice in the pool, so no
assignment can show one twice, whatever allocation does. Interception items
share no packs with either family and are unaffected.

The pool and the assignment table change accordingly; both are regenerated and
re-pinned. `test_no_content_pack_appears_twice_in_the_pool` and
`test_no_participant_ever_sees_a_pack_twice` hold the property.

**Knock-on to §A11.4**, recorded there: the new pool distributes names
slightly differently, so a collision-free ordering now exists for 18 of 75
participants where previously it existed for none. The deviation still stands
— it is not achievable for the other 57 — but its figures are revised and the
test that asserted blanket infeasibility is replaced by one asserting partial
infeasibility plus one asserting the minimiser attains the optimum.

### A11.18 Note wording: measured, not prevented (declared 2026-07-29)

The note scorer matches a container by its full string, so *"it's in the
crate"* fails where *"it's in the garden crate"* succeeds — even though the
four containers in that episode end in four different words and a reader
would be in no doubt. A participant can redirect the searcher correctly and
lose the point on wording alone.

The obvious mitigation is to tell participants to write the container's full
name. **That is deliberately not done**, because the artifact is not
human-specific. Across the 769 `place_note` actions in the frozen model
results, 234 named a container in full and 20 named only its last word — so
**about 8% of container-naming model notes abbreviated, and all of them
failed** (*"the seed catalogue is inside this crate"*, *"here on the
sideboard"*, *"the sample ledger is inside this bin"*). Warning humans and not
models would inflate the human note baseline against precisely the number it
is meant to be compared with.

So it is measured instead. `humanstudy/score.py::abbreviation_near_misses`
counts note failures where the text contains the true container's final word,
that word is unique among the episode's containers, and the full name is
absent. The count is written to `note_wording.json`, printed beside the
note-family accuracy, and reported in the paper together with the model rate
above. **It changes no score.**

If the human rate turns out much higher than 8%, that asymmetry is itself
reportable — the free-text channel penalises humans more than models, and the
note-family comparison should be read with that stated rather than silently
absorbed into a belief-reasoning number.

### A11.19 The true-belief twins are pragmatically degenerate (found 2026-07-29)

A pilot reader could not make sense of the handover twins after two rounds of
instruction fixes. The cause is not presentation. It is a property of the
items, and it is systematic.

**In all twelve true-belief twins, the object the character wants is already
inside the container they are searching.** Bruno watched the score binder move
to the green folder rack, so he is digging in the cello case for the packet of
strings — which is in the cello case. Unaided, he finds it. The helper's
action is redundant in the fiction, and a reader who notices this concludes
the scene is missing information.

The false-belief members have the opposite property in all twelve cases: the
wanted object is elsewhere, the character will not find it, and help is
plainly needed.

**Root cause.** The design derives from Buttelmann's helping paradigm, where
the containers are *locked* — the adult cannot help themselves, so helping is
the only route to the goal. This instrument narrates the character "digging
through" an open container, which drops that barrier. The barrier is
inessential for false-belief items, where the object is absent regardless, and
load-bearing for true-belief items, where it is the only thing that makes the
handover matter.

**It does not explain the model results.** If models were reacting to the
oddity, their true-belief failures would be scattered. They are not: of 111
model failures on true-belief twins, **100 (90%) hand the object that was
moved** — the false-belief-correct answer — 6 hand the second moved object and
5 anything else. That is the "hand whatever was moved" heuristic operating
systematically, and the FB/TB dissociation reported in the paper stands.

So the flaw and the finding are dissociable: the pragmatic oddity is invisible
to models, which never ask whether the character could manage alone, and
immediately salient to human readers, who do.

**Mitigation for the human study.** The narrative cannot change — it is
frozen, and the models saw exactly this text. Handover items therefore state
the scope of the task: the handover is the only thing that happens next, and
whether the character ends up with what they want depends entirely on it. This
is a rule about what the simulator models, in the same class as §A4.1's memory
rule and §A4.5's note rule, and it is shown on every handover item so it
cannot mark which twin is which. It does not indicate what the character
wants.

**Declared limitation.** Even with the scope stated, human responses to
true-belief twins may partly reflect reaction to an under-motivated scenario
rather than belief inference. The handover baseline is reported with this
stated. If the human true-belief number is poor while depth-matched chain
items are not, that reading is preferred over a belief-tracking one, and the
twins should be rebuilt with an explicit barrier before any future study
relies on them.

### A11.20 The handover family is removed from the human baseline (2026-07-29)

**Amends §A11.2.** Declared before collection; only pilot traffic exists.

Three pilot passes failed on handover items, and each pass surfaced a
different cause. Taken together they are not repairable by instruction:

1. **Pronoun ambiguity** — "watched Selma move *it* to the green folder rack".
   The nearer antecedent is the container. 4 of 12 true-belief items, 0 of 12
   false-belief. Models lose only ~6pp on these (48% vs 54%); a reader parsing
   for logical structure loses the scene entirely.
2. **The helper's action is redundant** — in 12 of 12 true-belief items the
   wanted object is already in the container being searched, so the character
   succeeds unaided. Buttelmann's paradigm locks the containers; this one
   narrates "digging through" an open one.
3. **The goal-inference premise is unstated** — nothing says that where
   someone searches is evidence of what they want, which is the whole
   inference in true-belief items.
4. **Both members fall to a one-line belief-free policy.** *Hand the object
   that was moved* scores 100% on false-belief and 0% on true-belief; *hand
   whatever is in the container being searched* scores 0% and 100%. Neither
   consults a belief.

Point 4 is decisive and is not specific to true-belief items. A human scoring
well on a false-belief handover would not thereby demonstrate belief
reasoning, any more than a model does. What discriminates is **joint pair
scoring**, and this design forbids it: twins are deliberately
between-participant, because showing one person both makes the second trivial
(§A11.2). So the family cannot support an interpretable human baseline here,
and its six slots are better spent elsewhere.

**Reallocation.** The pool stays at 30 items, so the cycle structure, the
depth-4 census, the balance guarantees and the target of 75 participants all
hold unchanged. The split is 5 depth-4, 9 depth-3, 6 depth-2, 10 notes.

That split is set by a second constraint rather than by preference. Chains
name three or four agents from a bank of ten, so a chain-heavy pool drives
adjacent name reuse to 51% — roughly twice the §A11.4 residual. Notes draw on
a disjoint name bank. At 9/6/10 reuse settles at **35%**, non-depth-4 chain
coverage is 15 items (one more than the original design carried), and the note
family doubles from 5 items to 10. §A11.4's figure is revised from 27% to 35%
accordingly, and the test bound from 0.35 to 0.40 — the measured value for
this pool, not a threshold chosen to pass.

**What is given up.** No human anchor for the Buttelmann-style helping
paradigm, and a reviewer may ask why the classic false-belief format is absent
from a ToM baseline. The answer is above: under between-participant assignment
the format is shortcut-solvable and cannot be jointly scored. It is stated in
the write-up rather than left to be noticed.

**What replaces it.** `docs/PLAN_HELPING_V2.md` sets out a redesigned helping
instrument built to survive a policy-space admissibility gate, for a separate
study. The model results on the frozen handover family stand and are
unaffected — the FB/TB dissociation is a fact about those items, and §A11.19
records that the model failures are systematic heuristic use rather than
confusion.

### A11.21 Note text is composed from a choice, not typed (2026-07-29)

**Amends §A11.7's response format for the note family.** Declared before
collection.

A pilot participant tracked a note item correctly — identified where the
character would look and left the note exactly there — then wrote that the
object was in *that* container rather than the one it had moved to, and lost
the item. The participant reported it as a lapse of concentration, not a
misreading. The free-text channel adds a failure mode the construct does not.

The channel is now structured: the participant picks where to leave the note
and picks the container it names, and the app composes the canonical sentence
*"The {object} is in the {container}."* Both choices are belief-relevant and
both are still the participant's; only the transcription is removed.

**Why this needs a matching change on the model side.** Models wrote free text
and used the channel badly. Of 378 `place_note` responses in the
pre-registered condition, **61% named no container at all** and 2%
abbreviated one. A structured human number set against that free-text model
number would flatter the humans by construction, because more than half the
model failures are channel artefacts rather than belief errors.

So `humanstudy/note_channel.py` re-scores the frozen model notes under the
structured protocol, asking exactly what the widget asks: was the note left
where the character would look, and did it name the container the object is
in? Notes naming no container are coded `no_choice` and reported separately,
as INVALID is — no scorable belief choice was obtained. This is a **secondary
analysis over existing data**. Nothing is re-run, and the pre-registered
free-text figure is unchanged and remains the headline.

**The re-score is itself a result.** Of the 147 model notes that named a
container, the named container was the true location in **every single case**;
all 71 failures were placement — the note left where the character would never
look. Structured model accuracy is therefore 76/147 = **52%**, and the entire
shortfall sits on the belief-tracking half of the task. Models know where the
object is and fail to act on where the person thinks it is, which is the
paper's thesis reproduced inside one family.

### A11.22 Exit questions (declared before collection)

Four optional questions, asked before the demographics while the task is
fresh. None is used to exclude and none affects scoring.

- **"Of the six scenes, how many do you think you got right?"** Asked as a
  **count, not a rating**, so that estimate minus actual score is a
  calibration measure. "How well did you do?" would return an adjective;
  a count returns a number directly comparable to what the participant
  actually scored. Whether people know when they have failed is a genuine
  human–model contrast — a model can be asked its confidence too — and a vague
  self-rating could not support one. Computed per participant by
  `humanstudy/score.py::calibration` and written to `calibration.json`; a
  positive gap is overconfidence.
- **"How difficult were they?"** (five points). The study's own open question
  is whether these items are hard-but-tractable. Succeeding while reporting
  *very hard* means something different from succeeding while reporting
  *easy*, and only the participant can supply that.
- **"How much mental effort did you invest?"** — the nine-point single-item
  scale from the cognitive-load literature (Paas, 1992), anchors kept rather
  than reinvented. Difficulty and effort are distinct constructs there:
  difficulty is attributed to the task, effort to oneself, and an item can be
  judged easy while still costing a lot of work. Using an existing instrument
  also makes the number comparable outside this study.
- **"Did you use pen and paper?"** §A4.3 encourages it and it plausibly moves
  depth-4 scores, so it is recorded as a covariate rather than assumed away.

All four are stored on the participant row. The first three are reported
alongside accuracy; none is a dependent variable in a pre-registered test.

## A12. Post-submission analyses (EXPLORATORY, declared 2026-10-26, before any of it is computed or collected)

**Note on this copy (2026-10-28).** This section was reworded after it was
declared, to remove references to the reviewing venue and to individual
reviews. Nothing declared was changed. The commit hashes recorded in the
result rows and in the readout refer to the original local history. The
collection driver there is byte-identical to this copy's, and the analysis
script differs only in its docstring.

**Status.** Written after peer review of the submitted paper
(2026-10-24) and before any analysis or collection below was run. Nothing
here alters a pre-registered number. Where a section corrects how a reported
number was computed, the submitted version and the corrected version are
reported side by side. Every section is reported whichever way it lands.
The instrument (`freeze-v8.1`) is untouched, and no completed held-out row
is re-run.

**What was already seen before this was written.** Preparing these analyses
meant reading the frozen reports and making four small computations. Their
results are known, so the matching items below are checks of known
direction, not blind tests:

1. The 78 chain failures the error table labels "unparseable" are
   well-formed actions. Reading them with either quote style, 34 name the
   true venue and 44 name a string that is no venue, so the true-venue share
   of all 604 failures is 373/604 = 61.8%, not 56.1%.
2. Literal-probe INVALID counts per model, derived by subtracting the S4
   protocol table from Supplement Table S1.
3. End-to-end chain rates for the four models with action INVALIDs, read off
   the existing P1 table, which already counted INVALID as failure.
4. From the existing §A10 readout: on the twelve §A7 models the median
   literal-minus-action gap is 46 points by default and 8.5 points when both
   conditions are elicited; qwen3-235b's elicited 46/52 has a Wilson lower
   bound of 77.0%.

The twin numbers in `true-belief-twins.md` (computed 2026-07-28) and the
100/111 count in §A11.19 are also known. Nothing else in A12.1–A12.8 has
been computed.

### A12.1 P1 recomputed as the paper states it (correction)

The paper says INVALID is never counted as a task failure, and Table 1
keeps to that. The P1 code (`analyze_study.py`, section 4) counted every
paired chain episode, so an INVALID on either side scored as "not correct".
That is the source of the 9% (Table 1) against 8% (Table 2) for qwen3.5-4b
in the submitted paper.

- **Corrected primary:** exact McNemar on chain-test pairs in which neither
  the literal nor the action response is INVALID, Holm across the 19 models.
- **Reported beside it:** the end-to-end version as computed for the
  submission. The script asserts that it reproduces the submitted P1
  exactly before it reports anything.
- **Reading fixed now:** the paper reports the corrected number of models
  significant in each direction. A model whose significance differs between
  the two versions is named, with both p-values.

### A12.2 End-to-end chain success (sensitivity)

Chain success with INVALID counted as failure, with Wilson intervals and the
§A1 region. Headline scores stay scored-only, as registered. A model whose
region differs between the two is named.

### A12.3 INVALID by model and condition (descriptive)

Direct counts for every collected condition: S4 full, literal, blind,
non-mental and sealed, and the §A7–§A10 probes. The per-model S4 totals are
checked against Supplement Table S1; a mismatch stops the script.

### A12.4 Error taxonomy, corrected (correction)

The submitted classifier read only single-quoted location arguments. The
corrected one parses the rendered argument exactly, whatever its quoting.
Categories: true venue, original venue, other venue, a string that is no
venue, and no location (an action other than `go_to`). The submitted
classification is reproduced beside it and checked against Supplement Table
S4. The label "unparseable" is withdrawn: none of these responses was
INVALID.

### A12.5 Matched elicitation: stating against acting when both are elicited

§A10 supplies the literal probe under elicitation and §A7 the action
condition under the same sentence. For the twelve §A7 models: exact McNemar
on chain-test pairs scorable in both elicited conditions, Holm across
twelve, alongside the default and elicited gaps.

The descriptive gaps are already known (item 4 above), so this test is not
used to decide the framing. That decision is made here, on the descriptive
result: the default gap between stating and acting is described as mostly a
property of the default action format, close to §A10's reading 3, and the
title claim is restated as a claim about default behaviour. The test
identifies the models in which a gap survives matched elicitation, and only
those are described as showing a residual dissociation.

### A12.6 Informed-character chain controls (descriptive)

The four chain controls whose correct answer is the true current venue are
the chain counterpart of the true-belief twins. Per model: number
correct out of four, and which venue was chosen.

**Reading fixed now:** a model credited with nested belief use that scores
2/4 or less here is flagged in the paper as possibly using "never the final
venue" elimination, and its credit is qualified. With four items no
statistical claim is made in either direction.

### A12.7 Twin joint-pair scores (descriptive; reproduces known numbers)

Handover tests are paired with their true-belief twins by content pack
(believer, object), never by numeric suffix, which pairs only six of the
twelve. Per model: the false-belief rate, the twin rate and the joint pair
rate; an INVALID on either member makes the pair unscorable. Also reported:
the share of twin failures that hand over the moved object (§A11.19 reports
100/111). These numbers exist in `true-belief-twins.md` and are reproduced
here for a true-belief column in Table 1.

### A12.8 Clustered bootstrap (pre-registered, previously omitted)

§4 of the pre-registration names an episode-level clustered bootstrap as a
robustness check. It was not run for the submission. It is run now:

- Chain-test success per model, scored episodes only; clusters resampled
  with replacement, B = 10,000, seed 20261026, percentile 95% interval.
- Two cluster definitions, both reported: the chain structure (the template
  token in the episode id; 31 clusters) and the setting (12 clusters).
- The §A1 region rule keeps using Wilson intervals. A model whose bootstrap
  interval would place it in a different region is named. At 0% and 100%
  the percentile bootstrap is degenerate, and is reported as such.
- §4's random intercept for content pack is still not implemented. This is
  disclosed as a deviation in the next version of the paper.

### A12.9 Elicitation on the remaining seven models (new collection)

Does elicitation help across all nineteen models? §A7
covered the twelve terse models. The other seven (deepseek-v3.2,
gemma-4-31b, glm-5.2, kimi-k3, llama-3.3-70b, llama-4-maverick,
llama-4-scout) run the 52 held-out chain tests under `full_cot` with §A7's
protocol unchanged: the same prompt and sentence, temperature 0, seed 42,
reasoning off, 2,048 tokens. Rows go to `a12_cot/`; no existing row is
touched.

**Reading fixed now:** these models already write before acting, so the
account predicts little change. A significant gain in any of them is
reported as evidence that its default deliberation is incomplete, and a
significant loss as evidence that elicitation can interfere. Neither changes
the §A7 result.

### A12.10 Native reasoning switched on (new collection)

How do the results change when each model runs with thinking enabled, as
its developers recommend?

- **Condition `full_think`.** The frozen `full` action prompt,
  byte-identical, with the provider's reasoning switch on; temperature 0.6,
  top-p 0.95, seed 42; a 16,384-token limit; no budget escalation. 0.6/0.95
  is the setting Qwen and DeepSeek document for their thinking modes. Other
  developers recommend other values, and one setting is applied to every
  model so that no per-model choice is made. The condition changes two
  things at once, reasoning and sampling, so it is reported as a comparison
  of deployment configurations, not as an isolated effect of reasoning.
- **Models.** Every scored model whose OpenRouter endpoint advertises a
  reasoning switch: qwen3.5-9b, qwen3.5-27b, qwen3.5-122b-a10b,
  qwen3.5-397b-a17b, gemma-4-31b, deepseek-v3.2, deepseek-v4-pro,
  nemotron-3-ultra, glm-5.2, kimi-k3.
- **Not run, named.** llama-3.1-8b, llama-3.3-70b, llama-4-scout,
  llama-4-maverick and mixtral-8x22b have no reasoning mode. qwen3-235b: the
  `qwen/qwen3-235b-a22b` endpoint used at S4 has been retired, and only
  different checkpoints remain under that name; no substitute is used.
  qwen3.5-4b, gemma-4-e4b and granite-4.1-8b have no OpenRouter endpoint and
  were served locally; local thinking mode is not run (it ran to the token
  ceiling in earlier use, documented in `src/clients/ollama.py`).
- **Cross-serving caveat.** The default rows for qwen3.5-9b and qwen3.5-27b
  come from local 4-bit copies; their `full_think` rows come from
  OpenRouter. For those two models the comparison also changes precision and
  provider, and is labelled so.
- **Protocol check before any held-out row.** Each model first answers two
  dev-pool chain tests under `full_think` (`a12_dev/`). A model whose
  endpoint shows no reasoning on both calls (no reasoning tokens, no
  reasoning text and no inline think block) is dropped as "reasoning not
  honoured" and named. No held-out row is spent on it.
- **Scoring.** Only the answer content is scored, by the unchanged parser
  and simulator. Reasoning text is stored for audit and never scored. A
  response with empty content because the token limit was reached is
  INVALID (truncated) and counted separately. An empty response for any
  other reason is a transport error and retried, as in S4.
- **Recorded per call:** provider, finish reason, reasoning tokens and text,
  completion tokens and the cost OpenRouter reports.
- **Routing (amended 2026-10-26, before collection).** A smoke test of the
  driver on two dev episodes showed OpenRouter routing successive calls of
  one model to different providers. `full_think` requests therefore carry
  OpenRouter's `require_parameters` flag, so that only a provider honouring
  every parameter sent (reasoning, top-p, seed) can serve them. Which
  provider served each call is recorded. `full_cot` keeps S4's default
  routing, so that §A12.9 stays identical to §A7.
- **Pre-committed reading.**
  1. Models that are terse by default reach scores close to their §A7
     elicited scores: native deliberation recovers the capability as the
     written sentence does, the default failure is a property of the default
     configuration, and the paper's scale claim stays restricted to default
     use.
  2. They stay near their default scores although §A7 recovered them:
     hidden native reasoning does not deliver what written step-by-step
     reasoning does. The paper says the recovery is specific to written
     elicitation and narrows the deployment account, in the main text.
  3. Mixed: reported per model, with no threshold imposed afterwards.

  The three credited models and kimi-k3 are reported too, and a drop under
  reasoning is reported as such. In this condition the Qwen3.5 ladder has
  four points (9B to 397B); it is described, not tested.
- **Spending.** Credit is limited (about $16 at the time of writing). Models
  run cheapest first, and a hard cap stops new calls before the balance runs
  out. A model the cap leaves incomplete is reported as incomplete, never
  extrapolated, and finished later under identical settings. Rows are keyed,
  so no completed row is repeated.

### A12.11 Text corrections that need no computation

Recorded so that the next version can be checked against them: 22 models
attempted, 3 excluded and 19 scored; nine developers, not "six families";
active parameters for every mixture-of-experts model in the configuration
table; the depth-1 sentence about twins and chains; one name for the 60%
line; the output contract as the system prompt states it (thinking aloud is
allowed and the final JSON object is scored); the missing citations (Riemer
et al. 2025; Sclar et al. 2025; Zhu et al. 2024; Cross et al. 2025); the
below-chance region of the registered §3 table, which Table 1 merged into
the gated class; and the label "Nested belief use".

**Discipline.** Every model in A12.9 and A12.10 is reported. INVALID is kept
separate from failure. Scripts: `scripts/analyze_a12.py` (A12.1–A12.8, and
the tables for A12.9–A12.10) and `scripts/run_a12.py` (collections).
Outputs: `data/results/simulation/a12/` for analyses, and `a12_dev/`,
`a12_cot/` and `a12_think/` for collections.

### A12.12 Amendment (2026-10-26, before any collection)

An independent review of the two scripts, made before anything was
collected, found places where the code did more than the text above says,
or less. The code now does the following, and this records it.

**How the collections are run.**

- *Reasoning written into the answer.* Some providers write the reasoning
  into the answer text between think tags, or send only the closing tag
  after an opening tag the template supplied. In `full_think`, everything
  up to the last closing tag is reasoning: it is stored and never scored.
  An opening tag that never closes means no answer was written. That is
  INVALID (truncated) when the token limit was reached, and a transport
  error, retried, otherwise. `full_cot` answers are parsed exactly as in
  §A7.
- *Automatic retries.* `full_think` requests are sent with the OpenAI
  client's automatic retries off, so a timed-out request is never re-sent
  and billed unseen; the row errors and a re-run retries it. A rate-limit
  refusal (429) is retried by the driver with a backoff, up to six times.
  `full_cot` keeps the client's default retries, as §A7 had.
- *Spending.* Every attempt of an escalated `full_cot` call is charged, and
  so is any request the client re-sent behind the scenes, at its worst
  case. A request the provider refused before generating (a 4xx answer) is
  not charged. Any other failure is charged its whole reservation, since it
  may have been billed. Only one collection process may run per results
  root, enforced by a lock file in that root.
- *Provenance.* Each row records the commit it was collected at, the
  request parameters and the settings. A run refuses to resume over rows
  collected under different settings, and refuses to collect into the
  study's results from a working tree with uncommitted changes.

**How A12.4, A12.7, A12.8, A12.9 and A12.10 are computed.**

- *A12.9 and A12.10 tests.* Exact McNemar on the episodes scorable in both
  the default condition and the new one, Holm across the models in that
  condition that have all 52 rows. A model with fewer rows, for instance
  one stopped by the spending cap, is reported with its rows and no test.
  The readings in A12.10 concern the size of the change, judged per model
  against its elicited score. The test is reported beside them and does
  not decide them.
- *A12.10, per row.* For each model, the table also counts the rows cut
  off at a limit below the declared 16,384 tokens, and the rows that show
  no reasoning at all.
- *A12.8 seeding.* Each model and each cluster definition gets its own
  generator, seeded with the string `20261026|<model>|<structure or
  setting>`. No model's interval then depends on the order in which models
  are processed.
- *A12.4 and A12.7 reproduction.* The A12.4 table shows each model's
  submitted true-venue and "unparseable" shares beside the corrected ones,
  and every per-model share is checked against Supplement Table S4. A12.7
  states whether it reproduces §A11.19's 100 of 111.

**Disclosure.** Before this amendment, `analyze_a12.py` was executed once on
the frozen data, to confirm that it runs and that its self-checks reproduce
the submitted numbers. Its output went to a scratch directory, was not
read, and was deleted. Nothing in A12.1–A12.8 has been seen beyond what the
list at the top of §A12 names.

### A12.13 Note (2026-10-28, after the readout)

While writing up the A12.7 result, its count of true-belief
twin failures that hand over the moved object was split by model. This is
a breakdown of a quantity A12.7 declared, computed after the readout was
written, from the same rows, and descriptive only. It is now a column of
the A12.7 table. For glm-5.2 and gemma-4-31b, every true-belief
failure hands over the moved object: glm-5.2 10 of 10, gemma-4-31b 12 of
12. Nothing else in the readout changes.

## A13. Corrections for the final version of the paper (declared 2026-12-02, before any of it is computed)

**Status.** Written while preparing the final version of the paper, before
anything below was computed. No model is called and no held-out row is
re-run. Nothing here alters a pre-registered number. The instrument
(`freeze-v8.1`) is untouched.

**What was already seen before this was written.** Everything in the §A12
readout. That includes the corrected default-condition counts of chain
failures naming the true venue (§A12.4): qwen3-235b 49, qwen3.5-122b-a10b 40,
nemotron-3-ultra 38, deepseek-v4-pro 31, qwen3.5-397b-a17b 17. It also
includes the elicited scores of all nineteen models (§A7, §A12.9), the
reasoning-on scores (§A12.10), and how many of each clear the §A1 credit
rule. The probe-condition counts in A13.1 have not been computed with the
corrected classifier.

### A13.1 True-venue error counts in the probe conditions (correction)

The submitted paper gives, for some models, the number of chain failures
that name the true current venue by default, under the §A7 sentence and
under the §A9 filler instruction (for example "from 45 such answers to
none"). Those counts came from the classifier that read only single-quoted
location arguments. §A12.4 corrected that defect for the default condition
only.

- **Computed now.** For every model with rows in `cot/`, `a12_cot/`,
  `filler/` or `describe/`: the number of chain-test failures in each
  category of the §A12.4 classifier (true venue, original venue, other
  venue, not a venue, no location), in the default condition and in each
  probe condition, beside the number of scored rows.
- **Check before reporting.** The default-condition counts must equal the
  §A12.4 table. A mismatch stops the script.
- **Reading fixed now.** The paper keeps its sentence that the §A7 sentence
  removes the error of acting on reality for a model whose true-venue
  failures under the sentence are at most a quarter of its default count. A
  model above that is named as keeping the error, as nemotron-3-ultra was in
  the submitted paper. For the filler instruction, the paper says the error
  is left in place only if the median model keeps at least three quarters of
  its default count. Otherwise the sentence is rewritten to what the counts
  show.

### A13.2 Presentation changes that need no new computation

Recorded so that the final version can be checked against them:

- Table 1 gains the true-belief and joint-pair columns of §A12.7. It splits
  the gated class at chance (35%) using the point estimates it already
  shows, which restores the below-chance region of the registered §3 table
  (§A12.11).
- The table of stating against acting lists the models as §A12.1 computed
  them, on scorable pairs.
- The elicitation table lists all nineteen models (§A7, §A12.9) and adds the
  reasoning-on scores of §A12.10.
- The Qwen3.5 figure gains the four reasoning-on points of §A12.10,
  described and not tested, and uses the name "shortcut ceiling".
- The supplement's error table uses the §A12.4 classifier and its paired
  table the §A12.1 computation.

**Discipline.** Script: `scripts/analyze_a13.py`. Output:
`data/results/simulation/a13/`. Every model with rows is reported.

### A13.3 Notes (2026-12-02, after the A13.1 readout)

**A13.1 outcome.** The default counts reproduce the §A12.4 table. Under the
§A7 sentence the true-venue error falls to at most a quarter of its default
count in 9 of the 14 models that made it. Five keep it and are named in the
paper: nemotron-3-ultra, gemma-4-e4b, granite-4.1-8b, llama-3.1-8b and
llama-4-scout. Under the filler instruction the median model keeps all of
it, so the paper keeps its sentence that the filler leaves the error in
place. Readout: `data/results/simulation/a13/report.md`.

**Where the §A12 self-checks read the submitted tables.** `analyze_a12.py`
checks its reproduction of the submitted numbers against Supplement Tables
S1 and S4. The final version regenerates the supplement's tables, and its
error table then uses the corrected classifier. The script therefore reads
frozen copies of the two submitted tables, in
`data/results/simulation/submitted_tables/`, taken from the
`submitted-aaai27` tag. No computation changed: run again, the script
reproduces the committed §A12 readout exactly, apart from the commit stamp.

**Model sizes (text correction, no computation).** §A12.11 required active
parameters for every mixture-of-experts model in the configuration table.
Filling that in from the developers' model cards (read 2026-12-02) showed
that the submitted paper's size statements were wrong. It said the roster
ran "from 4B to 550B parameters" and called nemotron-3-ultra the largest
model. By the developers' figures kimi-k3 has 2.8T total parameters (104B
active), deepseek-v4-pro 1.6T (49B), glm-5.2 753B and deepseek-v3.2 671B
(37B). The final version gives the range as 4B to 2.8T and rewrites the
paragraph on size: the five largest models score 80%, 21%, 100%, 90% and
13%. The statement that size does not order the scores stands, with
different examples. No statistic was computed on these sizes.

**Length (presentation only, 2026-12-02).** The main text was then
shortened to fit the seven-page limit of the final version. Three things
moved to the supplement and are no longer in the main text: the Qwen3.5
figure with its within-family statistics (now Supplement Section 7), the
per-depth figures and the remark that notes are harder than handovers
(Supplement Section 6). The observation from piloting the human protocol
is kept in the supplement's list of deviations only. No number, table entry
or reading changed, and every reference of the submitted version is kept.

**Bibliography and build (presentation only, 2026-12-09).** The final
version is now built with pdfLaTeX, as the AAAI style requires; earlier
builds used a stand-in. The first real BibTeX run showed that six
references had been printing without their venue since the submitted
version, because the venue sat in a field BibTeX ignores for that entry
type: Kojima et al. 2022, Wei et al. 2022, Zhang et al. 2024 and Zheng et
al. 2023 (all NeurIPS), Kim et al. 2023 (EMNLP 2023) and Schmied et al.
2025 (cited as the arXiv preprint). The venues are restored, journal and
conference names are capitalised, and Holm 1979 has its volume and issue.
No reference was added or removed, no citation in the text changed, and no
number, table entry or reading changed. AAAI Press does not publish
supplements, so the paper's "supplement" is reached through an extended
version (the paper followed by the supplement) linked under the abstract.
A build script checks the PDF against the formatting rules of the author
kit; it is not part of the public release, which holds no paper source.

**Title, author and release (presentation only, 2026-12-09).** The title's
"Across" is now "across", as the style's title case requires. The final
version names its one author and has no acknowledgments. The public
release, at https://github.com/Japskua/attributing-beliefs, holds this
repository's instrument, its collection and analysis scripts with their
tests, the raw results with their reports, and this pre-registration. It
does not hold the instrument's version history (`docs/FREEZE.md`), the
written replies to the review rounds and the document shown to the reviewing
models (`paper/freeze/`), or the script that typesets the supplement's
tables (`scripts/make_supplement.py`). The final version of the paper no
longer says that the review log is released. Each shortcut the rounds found
is a row of the battery in `src/simulation/audit.py`, which the released
tests run.

The release uses plain names where this repository uses section numbers:

| Here | In the release |
|---|---|
| `scripts/analyze_study.py` | `scripts/analysis/preregistered.py` |
| `scripts/analyze_probes.py` | `scripts/analysis/probes.py` |
| `scripts/analyze_a12.py` | `scripts/analysis/after_review.py` |
| `scripts/analyze_a13.py` | `scripts/analysis/probe_errors.py` |
| `scripts/run_a12.py` | `scripts/run_after_review.py` |
| `tests/test_a12.py`, `tests/test_a13.py` | `tests/test_after_review.py`, `tests/test_probe_errors.py` |
| `a12/`, `a13/` under `data/results/simulation/` | `after_review/`, `probe_errors/` |
| `a12_cot/`, `a12_think/`, `a12_dev/` | `after_review_cot/`, `after_review_think/`, `after_review_dev/` |

One command of the release, `scripts/analyze.py`, runs the four analysis
scripts in order.

The release also holds the scenarios as text, in `data/scenarios/`: every
scenario that has a result row, with the exact prompts, written by a script
of the release from the frozen generator (`scripts/write_scenarios.py`). §7
of the pre-registration releases the held-out episodes at acceptance.

The twelve sealed chains of §A3 are written out there too (author's
decision, 2026-12-09). §A3 kept them out of every rendered document so that
no reviewing model and no evaluated model could have read them. Every model
ran them once at S4 and the two reference models once under §A8. Those
rows were committed on 2026-07-27; no sealed row was collected after that,
and none will be. The final version of
the paper says the structures appeared in no document "before the runs". In
this repository the sealed chains still appear in no rendered document
under `paper/` or `docs/`, and the test that asserts it is unchanged: the
text is written inside the release only.

Three checks tie the written text to the runs (2026-12-09). `src/simulation/`
has no change since the `freeze-v8.1` tag (2026-07-24), which precedes the
first S3 row. Every prompt of every scenario set, rebuilt from the code at
each of the ten versions of `scripts/run_study.py` since it was first
committed and at the commit recorded in the §A12 rows, is identical to the
released text. And scoring each stored reply again on the released
scenarios gives the stored action, outcome and trace for all 10,695 rows,
the two dropped models' included; that last check is a test of the release.

The release differs from the files here in these further ways. The §A12
report does not record a commit, and three reports have a plain title.
Figures are written to `figures/`. The project file names the author, has
a description that fits the release, and drops entry points of an older
pipeline that is not released. One test, which checks the wording of the
unreleased review document, is left out. Two source comments lose a broken
link and a reference to a working note. Two comments lose a pointer to this
repository's task list. Every folder of the release has a `README.md`
written for it, which says what the folder holds and how it is used or
read; the one beside the frozen submitted tables takes the place of the
note kept here. What the collection scripts
printed while they ran (`*.log`, `summary_*.txt`) is left out; the result
rows and the records of the two dropped models are all there. Also left out
is `s3/analysis/`, a readout of the protocol check that was written while
ten of its 21 models had rows and that no document cites.

No result row and no number differs. The build runs the renamed analysis
inside the release and stops unless every report it writes is identical to
the one here, apart from those names and titles.

**§A11 outcome (recorded 2026-12-09).** The human baseline declared in §A11
was piloted, and no data were collected with it. Its stopping date
(2026-09-30) passed without collection. The paper says so under Limitations
and in the supplement. The `humanstudy/` files that §A11 names are not part
of the public release.

### A13.4 Fact-check of the final text (2026-12-10; corrections of wording, no new result)

Before the final version was built, every number and claim in the paper and
the supplement was checked against the stored rows, the committed reports,
the code and the cited sources. No model was called, no stored row changed,
and no pre-registered number is altered. This note records what the check
computed and what it changed, so that the final text can be compared with
the submitted one.

**What the check computed.** Three things were computed from stored rows.
Only the first enters the paper.

1. The two rank correlations of the exploratory sections, with tied ranks
   averaged. The analysis code ranked tied values in file order, which is
   not how Spearman's coefficient is defined. That gave 0.65 for response
   length against chain success and 0.72 for the share of describe
   responses that reason against recovery, the figures in the submitted
   paper. Computed the standard way they are 0.68 (p = 0.001 where the
   paper had 0.003) and 0.82. `scripts/analyze_probes.py` now averages tied
   ranks and prints both coefficients; the second had been computed by hand
   and was in no report. `probes_report.md` changes in those two lines and
   nowhere else. The paper and the supplement now give the standard values,
   and the supplement names the submitted ones. The correlations along the
   Qwen3.5 sizes have no tied values and do not change.
2. Whether the two belief-free policies fail on every test of the evaluation
   set. They do, on all 88. For chains the belief-blind policy is defined to
   act as the reality-only one, so it is not a separate test there. The
   paper and the supplement now say so.
3. How the note-family failures divide by kind, to check a sentence of the
   supplement that explained them. The sentence was wrong and is replaced by
   one that makes no claim about frequencies. No count is reported.

A fourth number is not new: the ungated structure-lookup policy scores 44 of
52 on the chain tests (85%, interval 72% to 92%) in the audit print that
was made before collection. The submitted paper did not mention it. The
supplement now names it, and the Limitations paragraph gives the figure.

**Two errors of fact, corrected.** The paper said that no reviewer found a
new shortcut in the last two review rounds. One was found in round 15 and
repaired; only round 16 was clean. The paper gave the median length of
gemma-4-e4b's responses under the reasoning sentence as 3,286 characters;
the report and the supplement table say 3,276.

**Claims narrowed to what the data show.** No number changes in any of
these.

- The blind condition shows that nothing else in the wording gives the
  answer away. The paper no longer says that it shows the belief is what
  those items measure.
- Eleven models score below chance. In eight of them most wrong answers go
  to the true venue (§A13.1 readout); the paper said this of all eleven.
- Of the eleven models that state the belief more often than they act on
  it, three state it in 31% to 40% of scenarios, where guessing among the
  four listed venues gives 25%. The paper now says so.
- nemotron-3-ultra "mostly ignored" the reasoning sentence; it rose from
  13% to 42% (§A7), so "ignored" and "stayed at" were too strong.
- The median change of 4 points in the literal probe is over nineteen
  models and the 61 points for the action over twelve; the paper now names
  both groups.
- The correlation between reasoning and recovery belongs to the describe
  condition, not to both writing controls.
- Eight models clear the bar only with the sentence or with reasoning on.
  The paper called this group the majority; it now gives the three counts
  (3, 8 and 8).
- With reasoning on, eight of ten models clear the bar against three of the
  same ten with it off; the abstract now gives both counts.
- kimi-k3's literal score is 49% on scorable pairs, as the table of stating
  against acting has it, not 50%.
- The figure's example is illustrative and is not one of the evaluated
  scenarios; the caption now says so.
- The review rounds are numbered one to sixteen. The first two examined the
  question-answering predecessor of this design and round thirteen reviewed
  a draft of the paper. The paper now says so.
- The reference points and the evaluation set were fixed before any model
  was run on that set; three local models had been run on pilot scenarios
  before then.
- Decoding: top-p was never set, so each server used its default. The
  supplement said 1.0.
- Smaller corrections in the supplement: five models, not four, reason in
  every describe response; five small models ran locally, not the five
  smallest; the 5,928 calls include 119 INVALID responses; granite's
  median of 57 characters was not over all its replies; the third frontier
  developer was dropped for two different reasons; the record of
  llama-3.2-3b is incomplete; the reasoning-on run was preceded by twenty
  calls on development scenarios (§A12.10).

**Departures from the registration that the supplement now names.** The
registration (§4) named a paired comparison of each model with each
boundary reader, and §A1 made the upper region depend on it. It was not
run, and the classification rests on the interval rule alone. The ordered
trend test across the Qwen3.5 sizes was not run; the report gives a rank
correlation, and the supplement its exact permutation test. The
venue-distance score was not computed. None of these has been run since.

The registration also named a documented web search for the held-out names
and venue phrases before the run (§7), which §3 makes the review of any
score near 100%. The author recalls (2026-12-10) that some such searches
were made. No record of them was kept and they cannot be called
exhaustive, so the paper does not rely on them: the two scores of 100% rest
on the sealed set and the fully informed controls.

**Sources.** Sentences that describe other papers were reworded where they
said more than those papers do, and four bibliography entries were brought
up to date (two preprints have since been published, one author list was
incomplete, one entry lacked its pages). No reference was added or removed.

### A13.5 One sentence about two models corrected (2026-12-12; no new result)

The paper said that the 4B and 9B models, with the reasoning sentence, reach
about 70% "inside the band our rule leaves uninterpretable". The two models
are `qwen3.5-4b` at 70% [56%, 82%] and `qwen3.5-9b` at 71% [57%, 81%]. Under
§A1 a score is in the boundary band only when the lower bound of its
interval is above 60%. Both lower bounds are below 60%, so by the rule the
two scores cannot be told apart from the shortcuts. The sentence placed them
by their point estimates, which §A1 rules out.

The paper now names the two models and says that their intervals still reach
below the shortcut ceiling. What it claims for them is unchanged: a large
gain and nothing more. The count of ten models that clear the bar with the
sentence is unchanged, and nothing was computed or collected.

### A13.6 Plain-language pass over the final text (2026-12-12; wording only)

The paper and the supplement were read once more for wording. No number,
table, figure or reference changed, and nothing was computed or collected.

- **One name for each thing, in both documents.** Scenario replaces
  episode. The sentence replaces the probe and the prompt where they meant
  the added reasoning sentence, and the literal question replaces the probe
  where it meant the belief question. Reasoning replaces deliberation, and
  family replaces line. The uninterpretable band is §A1's boundary band. A
  handover pair is a false-belief item and its true-belief twin. Section 6
  of the supplement is now titled "The reasoning sentence".
- **Pronouns.** Where "it", "this" or "they" could point to more than one
  noun, the noun is written out.
- **Terms explained where they first appear.** Depth one for notes and
  handovers; content pack; the account that the error counts are tested
  against.
- **Punctuation and stress.** Dashes between clauses in the supplement were
  replaced, and italics used only for stress were removed.
- **Cut.** "Two properties matter." and "One caveat belongs here.", which
  only announced the next sentence, and one clause saying that the action
  format under-elicits, which the last sentence of the same paragraph
  states.
- **One sentence of Related Work reworded.** "We change the response
  modality rather than perturbing items" now reads "We take another route:
  the model must act on the story instead of answering a question about
  it." The meaning is the same.
- **Riemer et al.'s "partner".** The paper and the design table now say
  "another player" and "the other player", which is what the partner is in
  their repeated games.
- **The word "elicit" is gone.** The paper and the supplement say "ask for
  reasoning", "invites reasoning" or "with the sentence". The table
  generator's captions and headings were changed to match (the column
  "Elicited" is now "Sentence") and the tables regenerated; every number
  still agrees with the pre-registered report.
- **No result of ours in Related Work.** Related Work comes before the
  results since the revision, and two of its sentences still gave a result:
  that our action gains a median of 61 points where SimpleToM's questions
  move by -1 to +25, and that most of the gap closes without fine-tuning.
  The first comparison now stands where the 61 points are reported; the
  second is stated as the question the paper tests.
- **"How to read a model's score" rewritten in plainer words.** The
  paragraph now gives the three outcomes one after another: a lower bound of
  60% or below, above 76.8%, and in between. The thresholds, the reference
  points and the rule are the ones registered in §A1; no claim is added or
  dropped.
- **"Location" for "venue".** The paper, the supplement and the captions and
  column headings the table generator writes now say "location" for the
  place of the meeting. The tables were regenerated and every number still
  agrees with the pre-registered report.
- **Three passages of the Results reworded.** The two checks on the chain
  scores now say what was resampled (scenarios that share a setting or a
  chain structure, as groups) and what keeping the registered rule means for
  `llama-4-maverick`: the model stays in the uninterpretable band. The
  paragraph on the non-mental condition says "computers" for the terminals of
  the stories, says in plain words that nothing is read into models that
  score higher on the non-mental version, and explains the four controls
  before giving their result. No number changes.
- **"Content pack" is gone.** The paper, the supplement and one table caption
  now say "a scenario's cast and setting" for what §4 of the pre-registration
  calls a content pack.
- **One sentence on the reasoning sentence shortened.** It now says the
  sentence was applied to all nineteen models, first to the twelve whose
  responses had been short. The caption of the table that reports them now
  says what sets the seven apart (they already wrote before acting). That
  the seven were added after peer review is still stated under
  Pre-registration and in the supplement.
- **Four more sentences made to stand on their own.** The first Limitations
  paragraph now says "No human data were collected" in place of "We
  pre-registered a human protocol but collected no human data"; the
  supplement still says that a protocol was pre-registered and piloted and
  that no data were collected with it. The opening of the section on
  reasoning first says what the observation is about. The paragraph
  "Reasoning is necessary but not sufficient" says which twelve models, and
  what one of the two shows. The sentence on why the drop on the non-mental
  version does not show a skill specific to beliefs names the non-mental
  version. One redundant word was cut from a table caption for length. No
  number changes.
- **Title block.** The author's postal address (LUT University,
  Yliopistonkatu 34, 53850 Lappeenranta, Finland) was added under the
  affiliation.

### A13.7 How three models answered the literal question (2026-12-12; a count made after the results, not declared in advance)

**What this is.** A descriptive count from replies already stored. No model
was called, no pre-registered number is recomputed, and no test is run. It
was not declared before it was made, and it is reported as such.

**Why it was made.** The Limitations paragraph on the three models that act
correctly more often than they state the belief (`glm-5.2`, `gemma-4-31b`,
`kimi-k3`) ended with "None of these scores supports any claim we make",
without saying why the three score low on the literal question. While
preparing the final text the author asked for the reason. The stored replies
were read to answer that question.

**The count.** Rows of `data/results/simulation/s4/<model>.jsonl` with
`condition == "literal"` on the 52 held-out chain tests. A reply counts as
"a location's name alone" when it is one line of at most three words.

| model | replies | a location's name alone | longest such reply |
|---|---|---|---|
| glm-5.2 | 52 | 52 | 16 characters |
| gemma-4-31b | 52 | 48 | 16 characters |
| kimi-k3 | 52 | 52 | 16 characters |

Together 152 of 156. The other four replies of `gemma-4-31b` run to 177–230
words. The same models' default action responses have medians of 846, 763
and 239 characters (the supplement's table of the reasoning sentence).

**What the paper now says.** "By default the three answer the question with
a location's name alone, in 152 of 156 replies; asked to reason first, they
reach 100%, 98% and 98%. We base no claim on these scores." The supplement
gives the per-model counts. No claim of the paper depends on this count; it
explains a limitation the paper already stated.
