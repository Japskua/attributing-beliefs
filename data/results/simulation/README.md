# Model responses and reports

Every model response collected for the paper, and the reports computed from
them. Nothing here was edited by hand.

## Collections

One folder per collection. A collection is one set of models answering one
set of scenarios under one or more conditions. The last column gives the
section of the pre-registration (`docs/`) that declared it.

| Folder | Collection | Models | Declared in |
|---|---|---|---|
| [`s3/`](s3/README.md) | The protocol check before the main run, on six development scenarios | 21 | Pre-registration §4 |
| [`s4/`](s4/README.md) | The main run on the 104 held-out scenarios | 19 | Pre-registration §4 and §5, A1 to A6 |
| [`cot/`](cot/README.md) | The step-by-step instruction on the 52 chain tests | 12 | A7 |
| [`frontier/`](frontier/README.md) | Two closed models, as a reference point | 2 | A8 |
| [`filler/`](filler/README.md) | A writing control for the step-by-step instruction: count to forty first | 12 | A9 |
| [`describe/`](describe/README.md) | A second writing control: list the places and objects first | 12 | A9 |
| [`literalcot/`](literalcot/README.md) | The stating question with the step-by-step instruction | 19 | A10 |
| [`after_review_cot/`](after_review_cot/README.md) | The step-by-step instruction on the seven models that `cot/` left out | 7 | A12.9 |
| [`after_review_think/`](after_review_think/README.md) | The action task with built-in reasoning switched on | 10 | A12.10 |
| [`after_review_dev/`](after_review_dev/README.md) | The check that came before `after_review_think/`, on two development scenarios | 10 | A12.10 |

## Reports

`uv run python scripts/analyze.py` writes these from the rows. They are
already here, and the command writes them again unchanged.

| Report | Contents |
|---|---|
| [`s4/analysis/`](s4/analysis/README.md) | The pre-registered tables of the main run |
| `probes_report.md` | The conditions added to the main run: `cot/`, `filler/`, `describe/`, `frontier/` and `literalcot/` against the main run |
| [`after_review/`](after_review/README.md) | The corrections and the two further runs made after peer review |
| [`probe_errors/`](probe_errors/README.md) | The kinds of wrong answer on the chains under each instruction |
| [`submitted_tables/`](submitted_tables/README.md) | Two tables of the supplement as submitted, which one part of the analysis checks itself against |

## One row

Each `.jsonl` file holds the rows of one model, one JSON object per line. A
row is one model call.

| Field | Meaning |
|---|---|
| `model_name` | The model's short name. It is also the file name |
| `episode_id` | The scenario. The id is unique only within its scenario set, so read it together with `pool`. The text of the scenario is in `data/scenarios/` |
| `family` | `note_placement`, `handover` or `interception` (the chains) |
| `depth` | How deeply the belief is nested. 1 is what a person believes (note placement, handover). 2 is what a person believes another person believes, which is the shortest chain. Chains go up to 4 |
| `pool` | The scenario set: `dev`, `heldout`, `sealed` or `nonmental`. A name with an ending, such as `heldout_cot` or `dev_think`, marks the rows of an added condition. The scenarios are those of the set before the ending |
| `condition` | What the model was asked. See the next table |
| `raw_response` | The model's text, verbatim |
| `action` | The action read from the reply, or `null` when none could be read |
| `outcome` | `success`, `failure` or `invalid` |
| `trace` | The simulator's step-by-step account of what happened after the action |
| `_key` | The model, scenario set, condition and scenario joined by a vertical bar. The collection script uses it to skip finished calls |

`invalid` means that no action could be read from the reply, or that the
reply was cut off. It is reported separately everywhere and is never
counted as a failure.

In a `literal` or `literal_cot` row the model states a belief and takes no
action, so `action` is `null`, `trace` is empty, and `success` means that
the stated answer was right.

| `condition` | What the model is asked |
|---|---|
| `full` | To act: the scene, and one action to choose |
| `literal` | To state the belief: the same scene, and a question with fixed answer options |
| `blind` | To act, on the scene with the events that the character did not see deleted |
| `nonmental` | To act, on a chain retold about records instead of people's beliefs |
| `full_cot` | `full`, with one added sentence that asks the model to work step by step in writing first |
| `full_filler` | `full`, with an added sentence that asks it to write the numbers from one to forty first |
| `full_describe` | `full`, with an added sentence that asks it to list the places and objects first |
| `literal_cot` | `literal`, with the step-by-step sentence |
| `full_think` | `full`, unchanged, with the provider's reasoning mode switched on |

## Reading the rows

Rows do not say whether a scenario is a test or a control. The scenario
does, so take that from the generator. This counts one model's chain tests
in the main run:

```python
import json
from pathlib import Path

from src.simulation.library import build_heldout_pool

tests = {e.episode_id for e in build_heldout_pool() if not e.is_control}
path = Path("data/results/simulation/s4/qwen3.5-9b.jsonl")
rows = [json.loads(line) for line in path.read_text().splitlines()]
chains = [r for r in rows
          if r["pool"] == "heldout" and r["condition"] == "full"
          and r["family"] == "interception" and r["episode_id"] in tests]
scored = [r for r in chains if r["outcome"] != "invalid"]
solved = sum(r["outcome"] == "success" for r in scored)
print(f"{solved} of {len(scored)} chain tests solved, {len(chains) - len(scored)} invalid")
```

```text
1 of 51 chain tests solved, 1 invalid
```

Run it from the repository root. The same number is in
`s4/analysis/report.md`, section 2.

Commit ids inside rows refer to the private repository in which the study
was run.
