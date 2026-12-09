# s3: the protocol check

Before the main run, each candidate model answered six development
scenarios, two from each family. The check asks one thing: does the model
reply in the required format? It was not used to judge how well a model
does the task, and no held-out scenario was used.

Each scenario was run in the `full` and `literal` conditions. The four note
and handover scenarios were also run in `blind`. That makes 16 rows per
model.

There are 21 files, one per model and named after it, with 16 rows each,
except `llama-3.2-3b` with 7:

`deepseek-v3.2`, `deepseek-v4-pro`, `gemma-4-31b`, `gemma-4-e4b`, `glm-5.2`,
`granite-4.1-8b`, `kimi-k3`, `llama-3.1-8b`, `llama-3.2-1b`, `llama-3.2-3b`,
`llama-3.3-70b`, `llama-4-maverick`, `llama-4-scout`, `mixtral-8x22b`,
`nemotron-3-ultra`, `qwen3-235b`, `qwen3.5-122b-a10b`, `qwen3.5-27b`,
`qwen3.5-397b-a17b`, `qwen3.5-4b`, `qwen3.5-9b`

`llama-3.2-3b` has only 7 rows. In the main run most of its replies to the
action task came back empty, and an empty reply leaves no row. That model
and `llama-3.2-1b` were dropped from the main run because too many of their
replies could not be read. A third model, `minimax-m2.5`, was dropped
at this check and has no file, because its provider would not switch
reasoning off. The addendum records all three in section A6.

## How to read it

The fields of a row are explained in the [README one folder
up](../README.md). The analysis of the paper does not use these rows. To
see the format check per model, run:

```bash
uv run python -m scripts.analysis.preregistered --stage s3
```

It prints the first part of the readout and writes all of it to a new
folder, `s3/analysis/`, which git ignores.
