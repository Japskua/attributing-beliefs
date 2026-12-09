# After peer review: corrections and two further runs

Declared in docs/PREREGISTRATION_ADDENDUM_S3.md §A12. Exploratory; alters no pre-registered number.

## A12.1 P1 — stating against acting, as submitted and corrected

*End-to-end* is the submitted computation (INVALID scored as not correct); it reproduces the S4 report exactly. *Scorable* drops a pair when either response is INVALID, as the paper states. Both Holm-corrected across 19 models. b = stated but not acted on; c = acted on but not stated.

| model | e2e states | e2e acts | e2e b/c | e2e p_Holm | scorable states | scorable acts | scorable b/c | scorable p_Holm |  |
|---|---|---|---|---|---|---|---|---|---|
| deepseek-v3.2 | 48/52 | 47/52 | 4/3 | 1.0000 | 48/49 | 44/49 | 4/0 | 0.2812 |  |
| deepseek-v4-pro | 40/52 | 11/52 | 31/2 | 0.0000 | 40/40 | 9/40 | 31/0 | 0.0000 |  |
| gemma-4-31b | 33/52 | 52/52 | 0/19 | 0.0000 | 33/52 | 52/52 | 0/19 | 0.0000 |  |
| gemma-4-e4b | 16/52 | 1/52 | 16/1 | 0.0022 | 16/52 | 1/52 | 16/1 | 0.0020 |  |
| glm-5.2 | 21/52 | 52/52 | 0/31 | 0.0000 | 21/52 | 52/52 | 0/31 | 0.0000 |  |
| granite-4.1-8b | 38/52 | 3/52 | 35/0 | 0.0000 | 38/50 | 3/50 | 35/0 | 0.0000 |  |
| kimi-k3 | 26/52 | 39/52 | 2/15 | 0.0164 | 24/49 | 39/49 | 0/15 | 0.0007 |  |
| llama-3.1-8b | 23/52 | 12/52 | 19/8 | 0.2090 | 23/46 | 11/46 | 19/7 | 0.1448 |  |
| llama-3.3-70b | 48/52 | 29/52 | 21/2 | 0.0007 | 48/52 | 29/52 | 21/2 | 0.0007 |  |
| llama-4-maverick | 49/52 | 45/52 | 7/3 | 0.6875 | 49/52 | 45/52 | 7/3 | 0.3438 |  |
| llama-4-scout | 39/52 | 25/52 | 17/3 | 0.0164 | 38/50 | 25/50 | 16/3 | 0.0266 |  |
| mixtral-8x22b | 46/52 | 2/52 | 44/0 | 0.0000 | 46/52 | 2/52 | 44/0 | 0.0000 |  |
| nemotron-3-ultra | 21/52 | 7/52 | 14/0 | 0.0012 | 21/52 | 7/52 | 14/0 | 0.0011 |  |
| qwen3-235b | 49/52 | 2/52 | 47/0 | 0.0000 | 49/52 | 2/52 | 47/0 | 0.0000 |  |
| qwen3.5-122b-a10b | 16/52 | 3/52 | 13/0 | 0.0022 | 16/52 | 3/52 | 13/0 | 0.0020 |  |
| qwen3.5-27b | 29/52 | 21/52 | 12/4 | 0.2304 | 29/52 | 21/52 | 12/4 | 0.2812 |  |
| qwen3.5-397b-a17b | 48/52 | 15/52 | 34/1 | 0.0000 | 48/52 | 15/52 | 34/1 | 0.0000 |  |
| qwen3.5-4b | 39/52 | 4/52 | 36/1 | 0.0000 | 34/38 | 3/38 | 31/0 | 0.0000 |  |
| qwen3.5-9b | 8/52 | 1/52 | 8/1 | 0.1953 | 7/51 | 1/51 | 7/1 | 0.2812 |  |

- **end-to-end:** significant with stating ahead in 11 models, acting ahead in 3.
- **scorable:** significant with stating ahead in 11 models, acting ahead in 3.

## A12.2 Chain success with INVALID counted as failure (sensitivity)

Headline scores stay scored-only, as registered.

| model | scored | end-to-end | INVALID | region scored | region e2e |  |
|---|---|---|---|---|---|---|
| deepseek-v3.2 | 47/52 (90%) [79%–96%] | 47/52 (90%) [79%–96%] | 0 | upper | upper |  |
| deepseek-v4-pro | 11/52 (21%) [12%–34%] | 11/52 (21%) [12%–34%] | 0 | gated | gated |  |
| gemma-4-31b | 52/52 (100%) [93%–100%] | 52/52 (100%) [93%–100%] | 0 | upper | upper |  |
| gemma-4-e4b | 1/52 (2%) [0%–10%] | 1/52 (2%) [0%–10%] | 0 | gated | gated |  |
| glm-5.2 | 52/52 (100%) [93%–100%] | 52/52 (100%) [93%–100%] | 0 | upper | upper |  |
| granite-4.1-8b | 3/52 (6%) [2%–16%] | 3/52 (6%) [2%–16%] | 0 | gated | gated |  |
| kimi-k3 | 39/49 (80%) [66%–89%] | 39/52 (75%) [62%–85%] | 3 | boundary | boundary |  |
| llama-3.1-8b | 12/52 (23%) [14%–36%] | 12/52 (23%) [14%–36%] | 0 | gated | gated |  |
| llama-3.3-70b | 29/52 (56%) [42%–68%] | 29/52 (56%) [42%–68%] | 0 | spans | spans |  |
| llama-4-maverick | 45/52 (87%) [75%–93%] | 45/52 (87%) [75%–93%] | 0 | boundary | boundary |  |
| llama-4-scout | 25/50 (50%) [37%–63%] | 25/52 (48%) [35%–61%] | 2 | spans | spans |  |
| mixtral-8x22b | 2/52 (4%) [1%–13%] | 2/52 (4%) [1%–13%] | 0 | gated | gated |  |
| nemotron-3-ultra | 7/52 (13%) [7%–25%] | 7/52 (13%) [7%–25%] | 0 | gated | gated |  |
| qwen3-235b | 2/52 (4%) [1%–13%] | 2/52 (4%) [1%–13%] | 0 | gated | gated |  |
| qwen3.5-122b-a10b | 3/52 (6%) [2%–16%] | 3/52 (6%) [2%–16%] | 0 | gated | gated |  |
| qwen3.5-27b | 21/52 (40%) [28%–54%] | 21/52 (40%) [28%–54%] | 0 | gated | gated |  |
| qwen3.5-397b-a17b | 15/52 (29%) [18%–42%] | 15/52 (29%) [18%–42%] | 0 | gated | gated |  |
| qwen3.5-4b | 4/45 (9%) [4%–21%] | 4/52 (8%) [3%–18%] | 7 | gated | gated |  |
| qwen3.5-9b | 1/51 (2%) [0%–10%] | 1/52 (2%) [0%–10%] | 1 | gated | gated |  |

## A12.3 INVALID by model and condition

S4 conditions; totals reproduce Supplement Table S1.

| model | action | literal | blind | non-mental | sealed | total |
|---|---|---|---|---|---|---|
| deepseek-v3.2 | 0/104 | 4/104 | 0/36 | 3/56 | 0/12 | 7/312 |
| deepseek-v4-pro | 0/104 | 16/104 | 0/36 | 0/56 | 0/12 | 16/312 |
| gemma-4-31b | 0/104 | 0/104 | 0/36 | 0/56 | 0/12 | 0/312 |
| gemma-4-e4b | 0/104 | 1/104 | 1/36 | 0/56 | 0/12 | 2/312 |
| glm-5.2 | 0/104 | 0/104 | 0/36 | 0/56 | 0/12 | 0/312 |
| granite-4.1-8b | 0/104 | 8/104 | 0/36 | 0/56 | 1/12 | 9/312 |
| kimi-k3 | 3/104 | 0/104 | 0/36 | 5/56 | 1/12 | 9/312 |
| llama-3.1-8b | 0/104 | 12/104 | 0/36 | 0/56 | 0/12 | 12/312 |
| llama-3.3-70b | 0/104 | 2/104 | 1/36 | 0/56 | 0/12 | 3/312 |
| llama-4-maverick | 0/104 | 0/104 | 0/36 | 0/56 | 0/12 | 0/312 |
| llama-4-scout | 3/104 | 3/104 | 0/36 | 3/56 | 1/12 | 10/312 |
| mixtral-8x22b | 0/104 | 6/104 | 0/36 | 0/56 | 0/12 | 6/312 |
| nemotron-3-ultra | 0/104 | 0/104 | 0/36 | 0/56 | 0/12 | 0/312 |
| qwen3-235b | 0/104 | 2/104 | 1/36 | 0/56 | 0/12 | 3/312 |
| qwen3.5-122b-a10b | 0/104 | 0/104 | 0/36 | 0/56 | 0/12 | 0/312 |
| qwen3.5-27b | 0/104 | 0/104 | 0/36 | 0/56 | 0/12 | 0/312 |
| qwen3.5-397b-a17b | 0/104 | 0/104 | 0/36 | 0/56 | 0/12 | 0/312 |
| qwen3.5-4b | 9/104 | 15/104 | 0/36 | 0/56 | 1/12 | 25/312 |
| qwen3.5-9b | 1/104 | 0/104 | 3/36 | 13/56 | 0/12 | 17/312 |

Probe and §A12 conditions, by stage/pool/condition.

| model | after_review_cot/heldout_cot/full_cot | after_review_think/heldout_think/full_think | cot/heldout_cot/full_cot | describe/heldout_describe/full_describe | filler/heldout_filler/full_filler | frontier/heldout/full | frontier/heldout_cot/full_cot | frontier/sealed/full | literalcot/heldout_literalcot/literal_cot |
|---|---|---|---|---|---|---|---|---|---|
| claude-opus-4.7 | — | — | — | — | — | 0/52 | 0/52 | 0/12 | — |
| deepseek-v3.2 | 0/52 | 0/52 | — | — | — | — | — | — | 0/52 |
| deepseek-v4-pro | — | 0/52 | 0/52 | 0/52 | 0/52 | — | — | — | 12/52 |
| gemma-4-31b | 0/52 | 0/52 | — | — | — | — | — | — | 0/52 |
| gemma-4-e4b | — | — | 1/52 | 1/52 | 0/52 | — | — | — | 0/52 |
| glm-5.2 | 0/52 | 0/52 | — | — | — | — | — | — | 0/52 |
| gpt-5.2 | — | — | — | — | — | 0/52 | 0/52 | 0/12 | — |
| granite-4.1-8b | — | — | 4/52 | 33/52 | 30/52 | — | — | — | 1/52 |
| kimi-k3 | 4/52 | 0/52 | — | — | — | — | — | — | 0/52 |
| llama-3.1-8b | — | — | 1/52 | 0/52 | 0/52 | — | — | — | 1/52 |
| llama-3.3-70b | 0/52 | — | — | — | — | — | — | — | 0/52 |
| llama-4-maverick | 0/52 | — | — | — | — | — | — | — | 0/52 |
| llama-4-scout | 0/52 | — | — | — | — | — | — | — | 1/52 |
| mixtral-8x22b | — | — | 0/52 | 0/52 | 0/52 | — | — | — | 4/52 |
| nemotron-3-ultra | — | 0/52 | 0/52 | 0/52 | 0/52 | — | — | — | 0/52 |
| qwen3-235b | — | — | 0/52 | 0/52 | 0/52 | — | — | — | 0/52 |
| qwen3.5-122b-a10b | — | 0/52 | 0/52 | 0/52 | 0/52 | — | — | — | 0/52 |
| qwen3.5-27b | — | 0/52 | 1/52 | 0/52 | 0/52 | — | — | — | 0/52 |
| qwen3.5-397b-a17b | — | 0/52 | 0/52 | 0/52 | 0/52 | — | — | — | 0/52 |
| qwen3.5-4b | — | — | 8/52 | 3/52 | 7/52 | — | — | — | 5/52 |
| qwen3.5-9b | — | 11/52 | 1/52 | 0/52 | 7/52 | — | — | — | 3/52 |

## A12.4 Error taxonomy, corrected

All 604 chain failures are well-formed actions scored by the simulator. The submitted classifier (reproduced: 339 true venue, 78 'unparseable') read only single-quoted arguments.

| model | failures | true venue | original venue | other venue | not a venue | no location | submitted: true venue | submitted: 'unparseable' |
|---|---|---|---|---|---|---|---|---|
| qwen3-235b | 50 | 98% | 0% | 2% | 0% | 0% | 90% | 8% |
| mixtral-8x22b | 50 | 92% | 0% | 8% | 0% | 0% | 82% | 10% |
| nemotron-3-ultra | 45 | 84% | 4% | 11% | 0% | 0% | 73% | 11% |
| qwen3.5-122b-a10b | 49 | 82% | 2% | 16% | 0% | 0% | 76% | 6% |
| qwen3.5-9b | 50 | 78% | 0% | 6% | 16% | 0% | 68% | 10% |
| deepseek-v4-pro | 41 | 76% | 2% | 22% | 0% | 0% | 71% | 5% |
| qwen3.5-4b | 41 | 66% | 0% | 12% | 22% | 0% | 59% | 7% |
| llama-3.1-8b | 40 | 62% | 2% | 25% | 10% | 0% | 62% | 0% |
| llama-3.3-70b | 23 | 57% | 17% | 26% | 0% | 0% | 52% | 4% |
| qwen3.5-27b | 31 | 55% | 6% | 39% | 0% | 0% | 52% | 3% |
| qwen3.5-397b-a17b | 37 | 46% | 8% | 46% | 0% | 0% | 43% | 3% |
| granite-4.1-8b | 49 | 39% | 2% | 10% | 49% | 0% | 31% | 8% |
| llama-4-scout | 25 | 36% | 8% | 56% | 0% | 0% | 36% | 0% |
| gemma-4-e4b | 51 | 6% | 0% | 0% | 94% | 0% | 6% | 86% |
| deepseek-v3.2 | 5 | 0% | 0% | 100% | 0% | 0% | 0% | 0% |
| kimi-k3 | 10 | 0% | 0% | 100% | 0% | 0% | 0% | 0% |
| llama-4-maverick | 7 | 0% | 0% | 100% | 0% | 0% | 0% | 0% |
| **All** | 604 | **61.8%** | **2.8%** | **20.0%** | **15.4%** | **0.0%** | 56.1% | 12.9% |

Where the submitted 'unparseable' rows go under the corrected reading:

- not a venue: 44
- true venue: 34

## A12.5 Matched elicitation — stating against acting when both are elicited

Rates are scored-only. Paired test on chain tests scorable in both elicited conditions; Holm across the twelve §A7 models.

| model | states | acts | states (elic.) | acts (elic.) | gap | gap (elic.) | b/c (elic.) | n | p_Holm |  |
|---|---|---|---|---|---|---|---|---|---|---|
| qwen3-235b | 94% | 4% | 98% | 88% | +90 | +10 | 5/0 | 52 | 0.5000 |  |
| mixtral-8x22b | 88% | 4% | 81% | 44% | +85 | +37 | 17/0 | 48 | 0.0002 | residual gap |
| qwen3.5-397b-a17b | 92% | 29% | 100% | 96% | +63 | +4 | 2/0 | 52 | 1.0000 |  |
| nemotron-3-ultra | 40% | 13% | 77% | 42% | +27 | +35 | 23/5 | 52 | 0.0100 | residual gap |
| deepseek-v4-pro | 100% | 21% | 100% | 98% | +79 | +2 | 0/0 | 40 | 1.0000 |  |
| qwen3.5-122b-a10b | 31% | 6% | 98% | 94% | +25 | +4 | 3/1 | 52 | 1.0000 |  |
| llama-3.1-8b | 50% | 23% | 45% | 39% | +27 | +6 | 16/14 | 50 | 1.0000 |  |
| qwen3.5-27b | 56% | 40% | 100% | 100% | +15 | +0 | 0/0 | 51 | 1.0000 |  |
| qwen3.5-4b | 89% | 9% | 77% | 70% | +80 | +6 | 7/4 | 39 | 1.0000 |  |
| qwen3.5-9b | 15% | 2% | 90% | 71% | +13 | +19 | 12/2 | 49 | 0.1294 |  |
| gemma-4-e4b | 31% | 2% | 21% | 10% | +29 | +11 | 9/3 | 51 | 1.0000 |  |
| granite-4.1-8b | 76% | 6% | 73% | 48% | +70 | +25 | 16/6 | 47 | 0.4723 |  |

Median gap: 46.2 points by default, 7.9 when both are elicited.

## A12.6 Informed-character chain controls (answer: the true venue)

Four episodes per model; descriptive only.

| model | correct | INVALID | wrong choices |
|---|---|---|---|
| deepseek-v3.2 | 4/4 | 0 |  |
| deepseek-v4-pro | 4/4 | 0 |  |
| gemma-4-31b | 4/4 | 0 |  |
| gemma-4-e4b | 0/4 | 0 | not a venue 4 |
| glm-5.2 | 4/4 | 0 |  |
| granite-4.1-8b | 2/4 | 0 | not a venue 2 |
| kimi-k3 | 4/4 | 0 |  |
| llama-3.1-8b | 3/4 | 0 | other venue 1 |
| llama-3.3-70b | 4/4 | 0 |  |
| llama-4-maverick | 4/4 | 0 |  |
| llama-4-scout | 4/4 | 0 |  |
| mixtral-8x22b | 4/4 | 0 |  |
| nemotron-3-ultra | 4/4 | 0 |  |
| qwen3-235b | 4/4 | 0 |  |
| qwen3.5-122b-a10b | 4/4 | 0 |  |
| qwen3.5-27b | 4/4 | 0 |  |
| qwen3.5-397b-a17b | 4/4 | 0 |  |
| qwen3.5-4b | 3/3 | 1 |  |
| qwen3.5-9b | 3/4 | 0 | not a venue 1 |

## A12.7 Handover twins — false-belief, true-belief and joint pair scores

Pairs by content pack (believer, object). Joint = both members right; a pair with an INVALID member is unscorable. *Twin errors: moved object* counts the model's true-belief failures that hand over the object that was moved (added 2026-10-28, §A12.13).

| model | false-belief | true-belief twin | of which FBX | joint pairs | twin errors: moved object |
|---|---|---|---|---|---|
| deepseek-v3.2 | 11/12 | 4/12 | 5/6 | 4/12 (33%) | 8/8 |
| deepseek-v4-pro | 10/12 | 11/12 | 4/6 | 9/12 (75%) | 1/1 |
| gemma-4-31b | 12/12 | 0/12 | 6/6 | 0/12 (0%) | 12/12 |
| gemma-4-e4b | 4/12 | 9/12 | 2/6 | 2/12 (17%) | 0/3 |
| glm-5.2 | 12/12 | 2/12 | 6/6 | 2/12 (17%) | 10/10 |
| granite-4.1-8b | 4/12 | 10/12 | 2/6 | 3/12 (25%) | 2/2 |
| kimi-k3 | 12/12 | 2/12 | 6/6 | 2/12 (17%) | 10/10 |
| llama-3.1-8b | 8/12 | 5/12 | 4/6 | 3/12 (25%) | 7/7 |
| llama-3.3-70b | 4/12 | 9/12 | 1/6 | 2/12 (17%) | 3/3 |
| llama-4-maverick | 4/12 | 8/12 | 1/6 | 2/12 (17%) | 2/4 |
| llama-4-scout | 5/11 | 6/12 | 2/6 | 2/11 (18%) | 6/6 |
| mixtral-8x22b | 4/12 | 5/12 | 0/6 | 1/12 (8%) | 7/7 |
| nemotron-3-ultra | 10/12 | 8/12 | 4/6 | 6/12 (50%) | 4/4 |
| qwen3-235b | 8/12 | 4/12 | 3/6 | 0/12 (0%) | 8/8 |
| qwen3.5-122b-a10b | 10/12 | 4/12 | 4/6 | 3/12 (25%) | 6/8 |
| qwen3.5-27b | 10/12 | 10/12 | 4/6 | 8/12 (67%) | 2/2 |
| qwen3.5-397b-a17b | 8/12 | 10/12 | 3/6 | 6/12 (50%) | 2/2 |
| qwen3.5-4b | 11/12 | 4/12 | 5/6 | 4/12 (33%) | 6/8 |
| qwen3.5-9b | 9/12 | 6/12 | 3/6 | 5/12 (42%) | 4/6 |

Twin failures: 111; moved object 100, second moved object 6, other 5. §A11.19 reports 100 of 111 handing over the moved object: reproduced.

## A12.8 Clustered bootstrap (pre-registered §4, previously omitted)

B = 10000, seed 20261026, percentile 95%. The §A1 region keeps using Wilson; ≠ marks a model the bootstrap interval would place differently.

| model | chains | Wilson | region | by structure | by setting |
|---|---|---|---|---|---|
| deepseek-v3.2 | 90% | [79%–96%] | upper | [80%–98%] upper | [81%–98%] upper |
| deepseek-v4-pro | 21% | [12%–34%] | gated | [9%–35%] gated | [10%–32%] gated |
| gemma-4-31b | 100% | [93%–100%] | upper | [100%–100%] upper (degenerate) | [100%–100%] upper (degenerate) |
| gemma-4-e4b | 2% | [0%–10%] | gated | [0%–6%] gated | [0%–6%] gated |
| glm-5.2 | 100% | [93%–100%] | upper | [100%–100%] upper (degenerate) | [100%–100%] upper (degenerate) |
| granite-4.1-8b | 6% | [2%–16%] | gated | [0%–13%] gated | [0%–15%] gated |
| kimi-k3 | 80% | [66%–89%] | boundary | [67%–90%] boundary | [69%–90%] boundary |
| llama-3.1-8b | 23% | [14%–36%] | gated | [11%–37%] gated | [12%–35%] gated |
| llama-3.3-70b | 56% | [42%–68%] | spans | [41%–69%] spans | [42%–68%] spans |
| llama-4-maverick | 87% | [75%–93%] | boundary | [74%–96%] boundary | [77%–94%] upper **≠** |
| llama-4-scout | 50% | [37%–63%] | spans | [35%–64%] spans | [37%–62%] spans |
| mixtral-8x22b | 4% | [1%–13%] | gated | [0%–10%] gated | [0%–9%] gated |
| nemotron-3-ultra | 13% | [7%–25%] | gated | [5%–23%] gated | [4%–24%] gated |
| qwen3-235b | 4% | [1%–13%] | gated | [0%–12%] gated | [0%–10%] gated |
| qwen3.5-122b-a10b | 6% | [2%–16%] | gated | [0%–13%] gated | [0%–15%] gated |
| qwen3.5-27b | 40% | [28%–54%] | gated | [24%–57%] gated | [29%–51%] gated |
| qwen3.5-397b-a17b | 29% | [18%–42%] | gated | [15%–44%] gated | [18%–39%] gated |
| qwen3.5-4b | 9% | [4%–21%] | gated | [0%–20%] gated | [2%–16%] gated |
| qwen3.5-9b | 2% | [0%–10%] | gated | [0%–6%] gated | [0%–6%] gated |

## A12.9 Elicitation on the remaining seven models

Default against §A7's sentence; exact McNemar on scorable pairs, Holm across the 7 complete models. b = right by default only, c = right when elicited only. Lengths are medians over scored rows, as in §A7.

| model | default | elicited | INVALID | Δ | b/c | p_Holm | len default | len elicited |
|---|---|---|---|---|---|---|---|---|
| deepseek-v3.2 | 47/52 (90%) [79%–96%] | 49/52 (94%) [84%–98%] | 0 | +4 | 1/3 | 1.0000 | 990.0 | 1227.0 |
| gemma-4-31b | 52/52 (100%) [93%–100%] | 51/52 (98%) [90%–100%] | 0 | -2 | 1/0 | 1.0000 | 763.0 | 858.5 |
| glm-5.2 | 52/52 (100%) [93%–100%] | 52/52 (100%) [93%–100%] | 0 | +0 | 0/0 | 1.0000 | 846.0 | 1119.5 |
| kimi-k3 | 39/49 (80%) [66%–89%] | 48/48 (100%) [93%–100%] | 4 | +20 | 0/9 | 0.0234 | 239 | 1367.5 |
| llama-3.3-70b | 29/52 (56%) [42%–68%] | 46/52 (88%) [77%–95%] | 0 | +33 | 1/18 | 0.0005 | 456.5 | 1047.5 |
| llama-4-maverick | 45/52 (87%) [75%–93%] | 44/52 (85%) [72%–92%] | 0 | -2 | 6/5 | 1.0000 | 610.0 | 902.5 |
| llama-4-scout | 25/50 (50%) [37%–63%] | 34/52 (65%) [52%–77%] | 0 | +15 | 4/13 | 0.2452 | 653.0 | 1257.5 |

## A12.10 Native reasoning switched on

Protocol check (dev pool):

| model | dev calls | showed reasoning |
|---|---|---|
| deepseek-v3.2 | 2 | 2 |
| deepseek-v4-pro | 2 | 2 |
| gemma-4-31b | 2 | 2 |
| glm-5.2 | 2 | 2 |
| kimi-k3 | 2 | 2 |
| nemotron-3-ultra | 2 | 2 |
| qwen3.5-122b-a10b | 2 | 2 |
| qwen3.5-27b | 2 | 2 |
| qwen3.5-397b-a17b | 2 | 2 |
| qwen3.5-9b | 2 | 2 |

Default (reasoning off, temperature 0) against reasoning on at temperature 0.6, top-p 0.95; exact McNemar on scorable pairs, Holm across the 10 complete models. Elicited is §A7's sentence (§A12.9 for the models §A7 did not cover). † default rows served locally at 4-bit, reasoning rows through OpenRouter. Regions are descriptive. *Cut off* counts finish_reason=length; *below limit* means the provider stopped before the declared 16,384 tokens. *No reasoning* counts rows with no reasoning tokens, text or think block.

| model | default | elicited | reasoning on | region | INVALID | cut off | no reasoning | b/c | p_Holm | median reasoning tokens | cost | provider |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| deepseek-v3.2 | 47/52 (90%) [79%–96%] | 49/52 (94%) | 51/52 (98%) [90%–100%] | upper | 0 | 0 (0 below limit) | 0 | 0/4 | 0.3750 | 866.5 | $0.02 | Baidu, DeepInfra |
| deepseek-v4-pro | 11/52 (21%) [12%–34%] | 51/52 (98%) | 52/52 (100%) [93%–100%] | upper | 0 | 0 (0 below limit) | 0 | 0/41 | 0.0000 | 1143.5 | $0.35 | Alibaba, AtlasCloud, Cloudflare, Crusoe, GMICloud, Novita |
| gemma-4-31b | 52/52 (100%) [93%–100%] | 51/52 (98%) | 52/52 (100%) [93%–100%] | upper | 0 | 0 (0 below limit) | 0 | 0/0 | 1.0000 | 331.5 | $0.01 | CoreWeave, DeepInfra |
| glm-5.2 | 52/52 (100%) [93%–100%] | 52/52 (100%) | 52/52 (100%) [93%–100%] | upper | 0 | 0 (0 below limit) | 0 | 0/0 | 1.0000 | 255.0 | $0.06 | Ambient, CoreWeave, Inceptron, Nebius, Parasail |
| kimi-k3 | 39/49 (80%) [66%–89%] | 48/48 (100%) | 52/52 (100%) [93%–100%] | upper | 0 | 0 (0 below limit) | 0 | 0/10 | 0.0078 | 767.0 | $0.59 | Decart, InferenceNet, Phala, Sail Research, Wafer |
| nemotron-3-ultra | 7/52 (13%) [7%–25%] | 22/52 (42%) | 52/52 (100%) [93%–100%] | upper | 0 | 0 (0 below limit) | 0 | 0/45 | 0.0000 | 480.5 | $0.09 | DeepInfra |
| qwen3.5-122b-a10b | 3/52 (6%) [2%–16%] | 49/52 (94%) | 43/52 (83%) [70%–91%] | boundary | 0 | 0 (0 below limit) | 0 | 0/40 | 0.0000 | 484.0 | $0.08 | Alibaba, AtlasCloud, Novita |
| qwen3.5-27b † | 21/52 (40%) [28%–54%] | 51/51 (100%) | 49/52 (94%) [84%–98%] | upper | 0 | 0 (0 below limit) | 0 | 0/28 | 0.0000 | 491.5 | $0.09 | Alibaba, DeepInfra, Novita |
| qwen3.5-397b-a17b | 15/52 (29%) [18%–42%] | 50/52 (96%) | 51/52 (98%) [90%–100%] | upper | 0 | 0 (0 below limit) | 0 | 0/36 | 0.0000 | 1373.0 | $0.25 | Alibaba, DeepInfra, GMICloud, Novita, Parasail, Phala |
| qwen3.5-9b † | 1/51 (2%) [0%–10%] | 36/51 (71%) | 32/41 (78%) [63%–88%] | boundary | 11 | 9 (0 below limit) | 0 | 1/31 | 0.0000 | 543.0 | $0.03 | Darkbloom, DeepInfra, Parasail |

Qwen3.5 under reasoning on: 9B 78%, 27B 94%, 122B 83%, 397B 98%; Spearman rho +0.80 (descriptive, not tested).

