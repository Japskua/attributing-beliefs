# describe: a second writing control

Like `filler/`, this control makes the model write before it acts without
asking it to reason. Here the writing is about the scene. The sentence
added to the action prompt is:

> Before you act, list the places and objects mentioned in the scene, then
> end with the JSON action.

The model must read the scene and write about it at length, but nothing
asks it to work out who saw what.

It covers the same 52 held-out chain tests and the same twelve models as
`cot/`. Every row has `pool` set to `heldout_describe` and `condition` set
to `full_describe`.

There are 12 files, one per model and named after it, with 52 rows each:

`deepseek-v4-pro`, `gemma-4-e4b`, `granite-4.1-8b`, `llama-3.1-8b`,
`mixtral-8x22b`, `nemotron-3-ultra`, `qwen3-235b`, `qwen3.5-122b-a10b`,
`qwen3.5-27b`, `qwen3.5-397b-a17b`, `qwen3.5-4b`, `qwen3.5-9b`

## How to read it

The fields of a row are explained in the [README one folder
up](../README.md). The comparison with the
default and with the step-by-step instruction is in `probes_report.md`, one
folder up, under §A9. The addendum declares the collection in section A9.
