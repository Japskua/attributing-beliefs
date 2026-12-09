# cot: the step-by-step instruction

The action task with one sentence added to the end of the prompt:

> Work through the problem step by step in writing before you act, then end
> with the JSON action.

Nothing else in the prompt changes, and the sentence says nothing about
beliefs. The collection asks whether models that fail the action task by
default can do it when they are told to write their reasoning first.

It covers the 52 held-out chain tests and the twelve models that, in the
main run, answered in a few words and solved at most 40% of the chains.
Temperature 0, reasoning modes off. Every row has `pool` set to
`heldout_cot` and `condition` set to `full_cot`.

There are 12 files, one per model and named after it, with 52 rows each:

`deepseek-v4-pro`, `gemma-4-e4b`, `granite-4.1-8b`, `llama-3.1-8b`,
`mixtral-8x22b`, `nemotron-3-ultra`, `qwen3-235b`, `qwen3.5-122b-a10b`,
`qwen3.5-27b`, `qwen3.5-397b-a17b`, `qwen3.5-4b`, `qwen3.5-9b`

The other seven models of the main run were given the same instruction
later. Their rows are in `after_review_cot/`.

## How to read it

The fields of a row are explained in the [README one folder
up](../README.md). Compare a row with the row
of the same model and scenario in `s4/` (`pool` `heldout`, `condition`
`full`) to see the effect of the sentence.

The comparison for every model is in `probes_report.md`, one folder up,
under §A7. The addendum declares the collection in section A7.
