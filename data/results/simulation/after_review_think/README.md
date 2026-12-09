# after_review_think: built-in reasoning switched on

Every other collection ran the models with their built-in reasoning mode
switched off. This one runs the action task with it switched on. The prompt
is the one of the main run, unchanged.

It covers the 52 held-out chain tests and the ten models of the main run
whose OpenRouter endpoint offers a reasoning switch. Settings: temperature
0.6, top-p 0.95, seed 42, a limit of 16,384 tokens. Every row has `pool`
set to `heldout_think` and `condition` set to `full_think`.

There are 10 files, one per model and named after it, with 52 rows each:

`deepseek-v3.2`, `deepseek-v4-pro`, `gemma-4-31b`, `glm-5.2`, `kimi-k3`,
`nemotron-3-ultra`, `qwen3.5-122b-a10b`, `qwen3.5-27b`, `qwen3.5-397b-a17b`,
`qwen3.5-9b`

Each model first had to pass a check on two development scenarios. Those
rows are in `after_review_dev/`.

## How to read it

The fields of a row are explained in the [README one folder
up](../README.md). Rows of this collection
carry five more fields:

| Field | Meaning |
|---|---|
| `reasoning` | The model's reasoning text. It is stored for inspection and is never scored |
| `raw_content` | The reply exactly as the provider sent it. `raw_response` is the part of it that was scored, with any reasoning removed. In the rows here the two are the same, because no provider put reasoning inside the reply |
| `settings` | The request settings: temperature, top-p, token limit, seed, and whether reasoning was on |
| `meta` | What the provider reported for the call: which provider served it, why the reply ended, token counts and cost |
| `provenance` | The commit of the code that made the call |

A reply that used up the token limit on reasoning and gave no answer is
`invalid`, not a failure.

Two things differ from the main run at once, the reasoning mode and the
sampling settings. The comparison is therefore between two ways of running
a model and does not isolate the effect of reasoning. For `qwen3.5-9b` and
`qwen3.5-27b` the provider differs as well: their main-run rows came from
copies served locally.

The results are in `after_review/report.md`, section A12.10. The addendum
declares the collection in section A12.10.
