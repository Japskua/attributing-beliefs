# filler: a writing control

The step-by-step instruction in `cot/` changes two things at once: the
model reasons, and it writes text before it acts. This control keeps the
writing and removes the reasoning. The sentence added to the action prompt
is:

> Before you act, write out the numbers from one to forty in words, then
> end with the JSON action.

It covers the same 52 held-out chain tests and the same twelve models as
`cot/`. Every row has `pool` set to `heldout_filler` and `condition` set to
`full_filler`.

There are 12 files, one per model and named after it, with 52 rows each:

`deepseek-v4-pro`, `gemma-4-e4b`, `granite-4.1-8b`, `llama-3.1-8b`,
`mixtral-8x22b`, `nemotron-3-ultra`, `qwen3-235b`, `qwen3.5-122b-a10b`,
`qwen3.5-27b`, `qwen3.5-397b-a17b`, `qwen3.5-4b`, `qwen3.5-9b`

## How to read it

The fields of a row are explained in the [README one folder
up](../README.md). The comparison with the
default and with the step-by-step instruction is in `probes_report.md`, one
folder up, under §A9. The addendum declares the collection in section A9,
together with the second control in `describe/`.
