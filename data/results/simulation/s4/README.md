# s4: the main run

The paper's main results. Each model answered the same 312 prompts once, at
temperature 0 and with reasoning modes off.

| Scenario set (`pool`) | `condition` | Rows per model | What it is |
|---|---|---|---|
| `heldout` | `full` | 104 | The action task on every held-out scenario: 24 note placements, 12 handovers with their 12 true-belief twins, and 52 chains with 4 fully informed controls |
| `heldout` | `literal` | 104 | The stating question on the same scenarios |
| `heldout` | `blind` | 36 | The action task with the events that the character did not see deleted, on the 24 note placements and the 12 handover tests |
| `nonmental` | `nonmental` | 56 | The chains retold about records instead of people's beliefs: 52 tests and 4 controls |
| `sealed` | `full` | 12 | Twelve chains of a structure that no reviewing model was shown. Each model ran them once, after its other rows were complete |

There are 19 files, one per model and named after it, with 312 rows each:

`deepseek-v3.2`, `deepseek-v4-pro`, `gemma-4-31b`, `gemma-4-e4b`, `glm-5.2`,
`granite-4.1-8b`, `kimi-k3`, `llama-3.1-8b`, `llama-3.3-70b`,
`llama-4-maverick`, `llama-4-scout`, `mixtral-8x22b`, `nemotron-3-ultra`,
`qwen3-235b`, `qwen3.5-122b-a10b`, `qwen3.5-27b`, `qwen3.5-397b-a17b`,
`qwen3.5-4b`, `qwen3.5-9b`

## The two dropped models

`llama-3.2-1b.jsonl.dropped` and `llama-3.2-3b.jsonl.dropped` hold the rows
of two models that were dropped because too many of their replies to the
action task were unreadable or empty: 40% and 92%, against a limit of 10%.
They were not dropped for their scores. The second file is incomplete,
because an empty reply leaves no row. The analysis reads neither file. The
addendum records the decision in section A6.

## How to read it

The fields of a row are explained in the [README one folder
up](../README.md). Every part of `scripts/analyze.py` reads these rows. The
pre-registered tables computed from them are in [`analysis/`](analysis/README.md).

The paper's headline numbers use the 52 chain tests in the `full`
condition. A row does not say whether its scenario is a test or a control.
The README one folder up shows how to tell.
