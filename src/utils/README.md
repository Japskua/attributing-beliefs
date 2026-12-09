# Utilities

One file, used by the collection scripts in `scripts/`.

| File | Contents |
|---|---|
| `checkpoint.py` | `JsonlCheckpoint` appends one line per finished model call to a `.jsonl` file and can list the calls that are already there |

## How it is used

A collection script writes each model's rows to
`data/results/simulation/<collection>/<model>.jsonl` through a
`JsonlCheckpoint`. Before it calls a model it asks the checkpoint which
calls are finished and skips them. An interrupted run therefore continues
where it stopped, and no call is made twice.

Each row carries a `_key` field for this purpose: the model, the scenario
set, the condition and the scenario, joined by `|`.
