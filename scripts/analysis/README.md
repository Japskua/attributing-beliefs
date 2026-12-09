# The four parts of the analysis

`scripts/analyze.py` runs these four files in order. Each reads the stored
responses under `data/results/simulation/`, calls no model, and writes one
report there. Nothing is random except one bootstrap, which uses a fixed
seed.

| Part | Reads | Writes | What it computes |
|---|---|---|---|
| `preregistered.py` | `s4/` | `s4/analysis/report.md` and its `.json` | The tables fixed before the main run: unreadable replies per model, chain success with its interval and reading, success by family and depth, stating against acting, and the controls |
| `probes.py` | `s4/`, `cot/`, `filler/`, `describe/`, `frontier/`, `literalcot/` | `probes_report.md` | The conditions added to the main run: the step-by-step instruction against the default, its two writing controls, the two closed models, and the stating question with the instruction |
| `after_review.py` | Everything the first two read, the report of `preregistered.py`, and `after_review_cot/`, `after_review_think/`, `after_review_dev/`, `submitted_tables/` | `after_review/report.md` and its `.json` | Two corrected tables, several checks, and the two runs made after peer review |
| `probe_errors.py` | `s4/`, `cot/`, `after_review_cot/`, `filler/`, `describe/`, and the report of `after_review.py` | `probe_errors/report.md` and its `.json` | The kinds of wrong answer on the chains, by default and under each instruction |

## How to run one part

```bash
uv run python scripts/analyze.py --only probes --verbose
```

## What to know when reading the code

- Each part computes what the pre-registration or one of its addenda
  declared, and the comments cite the section, as in "§A7". The documents
  are in `docs/`.
- `after_review.py` first reproduces numbers that the submitted paper
  reported and stops if one differs. `probe_errors.py` does the same with a
  table of `after_review.py`. This is why the order matters.
- The statistics are written out in `preregistered.py` and use no
  statistics package: Wilson intervals, exact McNemar tests and the Holm
  correction.
- A reply with no readable action is `invalid`. It is counted separately
  and never as a failure.
