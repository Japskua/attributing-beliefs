# literalcot: the stating question with the step-by-step instruction

In the main run the stating question was asked without any instruction to
reason. This collection asks it again with one sentence added:

> Work through the problem step by step in writing before you answer, then
> end with your answer on its own line.

It shows whether a model states the belief more accurately when it is told
to reason first, so that stating and acting can be compared with the same
instruction on both sides.

It covers the 52 held-out chain tests and all nineteen models of the main
run. Every row has `pool` set to `heldout_literalcot` and `condition` set
to `literal_cot`.

There are 19 files, one per model and named after it, with 52 rows each:

`deepseek-v3.2`, `deepseek-v4-pro`, `gemma-4-31b`, `gemma-4-e4b`, `glm-5.2`,
`granite-4.1-8b`, `kimi-k3`, `llama-3.1-8b`, `llama-3.3-70b`,
`llama-4-maverick`, `llama-4-scout`, `mixtral-8x22b`, `nemotron-3-ultra`,
`qwen3-235b`, `qwen3.5-122b-a10b`, `qwen3.5-27b`, `qwen3.5-397b-a17b`,
`qwen3.5-4b`, `qwen3.5-9b`

## How to read it

The fields of a row are explained in the [README one folder
up](../README.md). These are stating rows: the
model takes no action, so `action` is `null`, `trace` is empty, and
`success` means that the stated answer was right.

The results are in `probes_report.md`, one folder up, under §A10. The
paired comparison of stating and acting when both are given the instruction
is in `after_review/report.md`, section A12.5. The addendum declares the
collection in section A10.
