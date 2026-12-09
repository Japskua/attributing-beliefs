# Scripts

Run every script from the repository root, as in
`uv run python scripts/analyze.py`.

| Script | What it does | Calls a model |
|---|---|---|
| `analyze.py` | Recomputes the paper's numbers from the stored responses and writes the reports | No |
| `make_figures.py` | Draws the paper's four figures | No |
| `write_scenarios.py` | Writes out every scenario that was run, with its exact prompts | No |
| `run_study.py` | Collects the main run and the conditions added to it | Yes |
| `run_after_review.py` | Collects the two runs made after peer review | Yes |
| [`analysis/`](analysis/README.md) | The four parts that `analyze.py` runs | No |

## Recomputing the numbers

```bash
uv run python scripts/analyze.py
```

It runs the four parts in `analysis/` in order and writes one report for
each under `data/results/simulation/`. The reports are already in the
repository, and the command writes them again unchanged.

- `--only NAME` runs one part: `preregistered`, `probes`, `after_review` or
  `probe_errors`.
- `--verbose` also prints the tables to the screen.

A later part first checks numbers that an earlier part reported and stops
on a mismatch, so the parts are run in that order.

## Drawing the figures

```bash
uv run python scripts/make_figures.py
```

It writes four figures to `figures/`, each as PDF and PNG. Git ignores that
folder.

## Writing out the scenarios

```bash
uv run python scripts/write_scenarios.py
```

It writes the scenarios that have result rows to `data/scenarios/`, each
set as a file to read and a file for programs. The files are already in
the repository, and the command writes them again unchanged. With `--check`
it only compares them with what the code generates.

## Collecting new responses

This is only needed to run models yourself. Hosted models need
`OPENROUTER_API_KEY`. Local models need an OpenAI-compatible server on this
machine (see `src/clients/`).

```bash
uv run python scripts/run_study.py --stage s4 --dry-run
```

`run_study.py` collects one stage at a time into the folder of the same
name under `data/results/simulation/`:

| `--stage` | What it collects |
|---|---|
| `s3` | The protocol check on six development scenarios |
| `s4` | The main run on the held-out scenarios |
| `cot` | The step-by-step instruction on the chain tests |
| `filler`, `describe` | The two writing controls |
| `literalcot` | The stating question with the step-by-step instruction |
| `frontier` | The closed models used as a reference point |

`--models` limits a run to the models named, and `--dry-run` prints the
plan and calls no model.

`run_after_review.py` collects the two later runs. `--condition cot7`
writes `after_review_cot/`, `--condition think` writes
`after_review_think/`, and `--condition check` writes `after_review_dev/`,
the check that must pass before `think` may run. The script reads live
prices from OpenRouter and stops before a budget is passed, so it needs the
API key even with `--dry-run`. It also refuses to collect into this
repository while a file under `scripts/`, `src/`, `docs/` or `tests/` has
uncommitted changes.

Both scripts skip a call whose row already exists. The rows of the paper are
all here, so running a stage as it is does nothing. To collect a fresh
sample, move that stage's folder aside first. A fresh sample does not
reproduce the paper's rows byte for byte, because providers do not
guarantee the same reply twice even at temperature 0.
