# after_review_cot: the step-by-step instruction on the other seven models

`cot/` gave the step-by-step instruction to the twelve models that answered
in a few words. After peer review the other seven models of the main run
were given the same instruction, so that all nineteen have it.

The prompt, the added sentence and the settings are those of `cot/`: the 52
held-out chain tests, temperature 0, seed 42, reasoning modes off, a limit
of 2,048 tokens. Every row has `pool` set to `heldout_cot` and `condition`
set to `full_cot`.

There are 7 files, one per model and named after it, with 52 rows each:

`deepseek-v3.2`, `gemma-4-31b`, `glm-5.2`, `kimi-k3`, `llama-3.3-70b`,
`llama-4-maverick`, `llama-4-scout`

## How to read it

The fields of a row are explained in the [README one folder
up](../README.md). Rows of this collection
carry three more fields:

| Field | Meaning |
|---|---|
| `settings` | The request settings: temperature, token limit, seed, and whether reasoning was on |
| `meta` | What the provider reported for the call: which provider served it, why the reply ended, token counts and cost |
| `provenance` | The commit of the code that made the call |

The comparison with each model's default rows in `s4/` is in
`after_review/report.md`, section A12.9. The addendum declares the
collection in section A12.9.
