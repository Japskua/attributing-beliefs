# frontier: two closed models as a reference point

The study is about open-weight models. Two closed models were run on the
chains to show where current commercial models stand on the same task. They
are not part of the main results and appear in no headline number.

Each model has 116 rows:

| Scenario set (`pool`) | `condition` | Rows | What it is |
|---|---|---|---|
| `heldout` | `full` | 52 | The action task on the held-out chain tests |
| `heldout_cot` | `full_cot` | 52 | The same with the step-by-step instruction of `cot/` |
| `sealed` | `full` | 12 | The twelve sealed chains |

There are 2 files, one per model and named after it, with 116 rows each:

`claude-opus-4.7`, `gpt-5.2`

A model from a third developer was planned. Its provider would not switch
reasoning off, so it could not be run under the same conditions, and it has
no rows.

## How to read it

The fields of a row are explained in the [README one folder
up](../README.md). The results are in
`probes_report.md`, one folder up, under §A8.

Read these two models with one caution, which the addendum states in
section A8. Models of the same families reviewed the scenarios while the
instrument was built, so these two may have been exposed to the held-out
scenarios. The sealed chains were shown to no model, which is why they are
run here.
