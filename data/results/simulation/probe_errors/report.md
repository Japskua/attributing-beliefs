# The kinds of wrong answer under each instruction

Declared in docs/PREREGISTRATION_ADDENDUM_S3.md §A13; exploratory; alters no pre-registered number. Chain-test failures by the §A12.4 classifier. The default-condition counts reproduce the §A12.4 table exactly.

## cot

True-venue failures / all failures, by default and under the instruction. *kept* is the instructed true-venue count as a share of the default count.

| model | default true / failures | default scored | instructed true / failures | instructed scored | instructed INVALID | kept |
|---|---|---|---|---|---|---|
| deepseek-v4-pro | 31 / 41 | 52 | 0 / 1 | 52 | 0 | 0% |
| gemma-4-e4b | 3 / 51 | 52 | 21 / 46 | 51 | 1 | 700% |
| granite-4.1-8b | 19 / 49 | 52 | 8 / 25 | 48 | 4 | 42% |
| llama-3.1-8b | 25 / 40 | 52 | 17 / 31 | 51 | 1 | 68% |
| mixtral-8x22b | 46 / 50 | 52 | 8 / 29 | 52 | 0 | 17% |
| nemotron-3-ultra | 38 / 45 | 52 | 25 / 30 | 52 | 0 | 66% |
| qwen3-235b | 49 / 50 | 52 | 0 / 6 | 52 | 0 | 0% |
| qwen3.5-122b-a10b | 40 / 49 | 52 | 1 / 3 | 52 | 0 | 2% |
| qwen3.5-27b | 17 / 31 | 52 | 0 / 0 | 51 | 1 | 0% |
| qwen3.5-397b-a17b | 17 / 37 | 52 | 0 / 2 | 52 | 0 | 0% |
| qwen3.5-4b | 27 / 41 | 45 | 4 / 13 | 44 | 8 | 15% |
| qwen3.5-9b | 39 / 50 | 51 | 3 / 15 | 51 | 1 | 8% |


## after_review_cot

True-venue failures / all failures, by default and under the instruction. *kept* is the instructed true-venue count as a share of the default count.

| model | default true / failures | default scored | instructed true / failures | instructed scored | instructed INVALID | kept |
|---|---|---|---|---|---|---|
| deepseek-v3.2 | 0 / 5 | 52 | 0 / 3 | 52 | 0 | — |
| gemma-4-31b | 0 / 0 | 52 | 0 / 1 | 52 | 0 | — |
| glm-5.2 | 0 / 0 | 52 | 0 / 0 | 52 | 0 | — |
| kimi-k3 | 0 / 10 | 49 | 0 / 0 | 48 | 4 | — |
| llama-3.3-70b | 13 / 23 | 52 | 2 / 6 | 52 | 0 | 15% |
| llama-4-maverick | 0 / 7 | 52 | 1 / 8 | 52 | 0 | — |
| llama-4-scout | 9 / 25 | 50 | 8 / 18 | 52 | 0 | 89% |


## filler

True-venue failures / all failures, by default and under the instruction. *kept* is the instructed true-venue count as a share of the default count.

| model | default true / failures | default scored | instructed true / failures | instructed scored | instructed INVALID | kept |
|---|---|---|---|---|---|---|
| deepseek-v4-pro | 31 / 41 | 52 | 39 / 46 | 52 | 0 | 126% |
| gemma-4-e4b | 3 / 51 | 52 | 3 / 52 | 52 | 0 | 100% |
| granite-4.1-8b | 19 / 49 | 52 | 9 / 21 | 22 | 30 | 47% |
| llama-3.1-8b | 25 / 40 | 52 | 22 / 43 | 52 | 0 | 88% |
| mixtral-8x22b | 46 / 50 | 52 | 46 / 51 | 52 | 0 | 100% |
| nemotron-3-ultra | 38 / 45 | 52 | 40 / 49 | 52 | 0 | 105% |
| qwen3-235b | 49 / 50 | 52 | 52 / 52 | 52 | 0 | 106% |
| qwen3.5-122b-a10b | 40 / 49 | 52 | 42 / 50 | 52 | 0 | 105% |
| qwen3.5-27b | 17 / 31 | 52 | 20 / 36 | 52 | 0 | 118% |
| qwen3.5-397b-a17b | 17 / 37 | 52 | 16 / 33 | 52 | 0 | 94% |
| qwen3.5-4b | 27 / 41 | 45 | 13 / 27 | 45 | 7 | 48% |
| qwen3.5-9b | 39 / 50 | 51 | 38 / 43 | 45 | 7 | 97% |


## describe

True-venue failures / all failures, by default and under the instruction. *kept* is the instructed true-venue count as a share of the default count.

| model | default true / failures | default scored | instructed true / failures | instructed scored | instructed INVALID | kept |
|---|---|---|---|---|---|---|
| deepseek-v4-pro | 31 / 41 | 52 | 1 / 4 | 52 | 0 | 3% |
| gemma-4-e4b | 3 / 51 | 52 | 16 / 49 | 51 | 1 | 533% |
| granite-4.1-8b | 19 / 49 | 52 | 8 / 15 | 19 | 33 | 42% |
| llama-3.1-8b | 25 / 40 | 52 | 25 / 42 | 52 | 0 | 100% |
| mixtral-8x22b | 46 / 50 | 52 | 46 / 49 | 52 | 0 | 100% |
| nemotron-3-ultra | 38 / 45 | 52 | 29 / 38 | 52 | 0 | 76% |
| qwen3-235b | 49 / 50 | 52 | 18 / 30 | 52 | 0 | 37% |
| qwen3.5-122b-a10b | 40 / 49 | 52 | 7 / 12 | 52 | 0 | 18% |
| qwen3.5-27b | 17 / 31 | 52 | 0 / 1 | 52 | 0 | 0% |
| qwen3.5-397b-a17b | 17 / 37 | 52 | 0 / 1 | 52 | 0 | 0% |
| qwen3.5-4b | 27 / 41 | 45 | 7 / 25 | 49 | 3 | 26% |
| qwen3.5-9b | 39 / 50 | 51 | 4 / 22 | 52 | 0 | 10% |


## Readings fixed in §A13.1

- **Elicitation.** True-venue failures fall to at most a quarter of the default count in 9 of 14 models with a default count above zero. Keeping the error (above a quarter): gemma-4-e4b, granite-4.1-8b, llama-3.1-8b, llama-4-scout, nemotron-3-ultra.
- **Filler.** The median model keeps 100% of its default true-venue count, so the error is left in place.
