# after_review_dev: the check before the reasoning run

Before a model was run with its reasoning mode switched on
(`after_review_think/`), it answered two chain tests from the development
set with the same settings. The check asks one thing: does the provider
really return reasoning when the switch is on? A model that showed none on
both calls would have been dropped before any held-out scenario was used.
All ten models passed.

Every row has `pool` set to `dev_think` and `condition` set to
`full_think`.

There are 10 files, one per model and named after it, with 2 rows each:

`deepseek-v3.2`, `deepseek-v4-pro`, `gemma-4-31b`, `glm-5.2`, `kimi-k3`,
`nemotron-3-ultra`, `qwen3.5-122b-a10b`, `qwen3.5-27b`, `qwen3.5-397b-a17b`,
`qwen3.5-9b`

## How to read it

The fields of a row are explained in the [README one folder
up](../README.md). The rows have the same
extra fields as those in `after_review_think/`. They are used for the check
only and enter no result. The outcome of the check is listed in
`after_review/report.md`, section A12.10.
