# Exploratory probe readout (post-hoc; ADDENDUM §A7 / §A8)

Declared before collection; alters no pre-registered number.

## §A7 Deliberation probe — spontaneous vs elicited

Task-neutral elicitation appended to the frozen action prompt.

| model | spontaneous | + elicitation | delta | McNemar p | len sp. | len el. |
|---|---|---|---|---|---|---|
| deepseek-v4-pro | 21% | **98%** [90%-100%] | +77% | 0.0000 | 48 | 998 |
| gemma-4-e4b | 2% | **10%** [4%-21%] | +8% | 0.2188 | 51 | 3276 |
| granite-4.1-8b | 6% | **48%** [34%-62%] | +42% | 0.0000 | 49 | 1006 |
| llama-3.1-8b | 23% | **39%** [27%-53%] | +16% | 0.1338 | 47 | 639 |
| mixtral-8x22b | 4% | **44%** [32%-58%] | +40% | 0.0000 | 48 | 766 |
| nemotron-3-ultra | 13% | **42%** [30%-56%] | +29% | 0.0007 | 47 | 50 |
| qwen3-235b | 4% | **88%** [77%-95%] | +85% | 0.0000 | 47 | 1140 |
| qwen3.5-122b-a10b | 6% | **94%** [84%-98%] | +88% | 0.0000 | 48 | 1544 |
| qwen3.5-27b | 40% | **100%** [93%-100%] | +60% | 0.0000 | 48 | 1365 |
| qwen3.5-397b-a17b | 29% | **96%** [87%-99%] | +67% | 0.0000 | 47 | 1368 |
| qwen3.5-4b | 9% | **70%** [56%-82%] | +62% | 0.0000 | 48 | 1324 |
| qwen3.5-9b | 2% | **71%** [57%-81%] | +69% | 0.0000 | 47 | 1222 |

Median recovery across 12 models: **+61%**; largest +88% (qwen3.5-122b-a10b), smallest +8% (gemma-4-e4b).

## §A9 Writing controls — is it the reasoning or the writing?

Filler asks for the numbers one to forty; describe asks for the places and objects in the scene. Neither mentions beliefs.

| model | default | filler | describe | elicited | len fill | len desc | desc reasoned |
|---|---|---|---|---|---|---|---|
| deepseek-v4-pro | 21% | 12% (-10%) | 92% (+71%) | 98% | 409 | 572 | 100% |
| gemma-4-e4b | 2% | 0% (-2%) | 4% (+2%) | 10% | 441 | 2458 | 94% |
| granite-4.1-8b | 6% | 5% (-1%) | 21% (+15%) | 48% | 402 | 673 | 89% |
| llama-3.1-8b | 23% | 17% (-6%) | 19% (-4%) | 39% | 450 | 186 | 0% |
| mixtral-8x22b | 4% | 2% (-2%) | 6% (+2%) | 44% | 411 | 164 | 4% |
| nemotron-3-ultra | 13% | 6% (-8%) | 27% (+13%) | 42% | 411 | 158 | 21% |
| qwen3-235b | 4% | 0% (-4%) | 42% (+38%) | 88% | 411 | 515 | 69% |
| qwen3.5-122b-a10b | 6% | 4% (-2%) | 77% (+71%) | 94% | 409 | 812 | 96% |
| qwen3.5-27b | 40% | 31% (-10%) | 98% (+58%) | 100% | 449 | 1032 | 100% |
| qwen3.5-397b-a17b | 29% | 37% (+8%) | 98% (+69%) | 96% | 445 | 991 | 100% |
| qwen3.5-4b | 9% | 40% (+31%) | 49% (+40%) | 70% | 1084 | 1130 | 100% |
| qwen3.5-9b | 2% | 4% (+2%) | 58% (+56%) | 71% | 450 | 868 | 100% |

Median recovery: filler **-2%**, describe **+39%**. Describe is not a non-reasoning control: most of its responses reason anyway (last column), which is why its recovery tracks that share rather than its length.

- **filler**: reasoned 48/580 (38% success) vs did not 532 (11% success)
- **describe**: reasoned 421/587 (67% success) vs did not 166 (10% success)

Spearman rho (share of a model's describe responses that reason vs its describe recovery) = **0.82** over 12 models.

## §A8 Frontier reference (exploratory, two labs)

| model | spontaneous | + elicitation | sealed | len sp. | len el. |
|---|---|---|---|---|---|
| claude-opus-4.7 | 98% | 98% | 92% | 309 | 356 |
| gpt-5.2 | 54% | 88% | 8% | 44 | 536 |

Google unrepresented and disclosed (gemini-3.1-pro mandates reasoning; gemini-3-pro returns no endpoints).

## §A10 The literal probe under elicitation

Does the literal probe also under-elicit? All nineteen scored models, chain tests.

| model | literal | + elicitation | delta | action | + elicitation |
|---|---|---|---|---|---|
| deepseek-v3.2 | 98% | 98% | +0% | 90% | -- |
| deepseek-v4-pro | 100% | 100% | +0% | 21% | 98% |
| gemma-4-31b | 63% | 98% | +35% | 100% | -- |
| gemma-4-e4b | 31% | 21% | -10% | 2% | 10% |
| glm-5.2 | 40% | 100% | +60% | 100% | -- |
| granite-4.1-8b | 76% | 73% | -3% | 6% | 48% |
| kimi-k3 | 50% | 98% | +48% | 80% | -- |
| llama-3.1-8b | 50% | 45% | -5% | 23% | 39% |
| llama-3.3-70b | 92% | 79% | -13% | 56% | -- |
| llama-4-maverick | 94% | 100% | +6% | 87% | -- |
| llama-4-scout | 75% | 78% | +3% | 50% | -- |
| mixtral-8x22b | 88% | 81% | -7% | 4% | 44% |
| nemotron-3-ultra | 40% | 77% | +37% | 13% | 42% |
| qwen3-235b | 94% | 98% | +4% | 4% | 88% |
| qwen3.5-122b-a10b | 31% | 98% | +67% | 6% | 94% |
| qwen3.5-27b | 56% | 100% | +44% | 40% | 100% |
| qwen3.5-397b-a17b | 92% | 100% | +8% | 29% | 96% |
| qwen3.5-4b | 89% | 77% | -12% | 9% | 70% |
| qwen3.5-9b | 15% | 90% | +74% | 2% | 71% |

Median change in the literal probe under elicitation: **+4%** over 19 models, against +61pp for the action condition. The action format is the one that under-elicits.

## Deliberation length vs success (S4, pre-registered condition)

Spearman rho (median action-response length vs chain success) = **0.68** over 19 models.
