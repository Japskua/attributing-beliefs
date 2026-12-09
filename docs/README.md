# The pre-registration

Two documents, kept as they were written.

| File | What it is |
|---|---|
| `PREREGISTRATION.md` | The analysis plan, committed on 2026-07-24, before any held-out result existed. It fixes how a score is read, which tests are run and what is reported |
| `PREREGISTRATION_ADDENDUM_S3.md` | The dated addenda, sections A1 to A13. Each later collection or analysis was written down here before it was run, together with how its result would be read |

## How to read them

Start with `PREREGISTRATION.md`. Its sections 3 to 5 are the ones the paper
relies on: how a chain score is read, the analyses of the main run, and the
control that retells the chains about records.

Then use this table to find the addendum section behind a collection or a
report. The scripts and reports cite sections in the same way, as in "§A7".
The folders are under `data/results/simulation/`.

| Section | What it declares | Where the result is |
|---|---|---|
| A1, A2 | The rule for reading a chain score, based on its interval and the 60% shortcut ceiling, and which checks only gate a run | `s4/analysis/report.md` |
| A3 | Twelve sealed chains, run once per model | `s4/` |
| A4 | Rules for a human baseline | Not collected |
| A5 | How exposure of the scenarios to models is accounted for | |
| A6 | Further models added to the main run, and the three that were dropped | `s4/` |
| A7 | The step-by-step instruction | `cot/` |
| A8 | Closed models as a reference point | `frontier/` |
| A9 | Two writing controls for that instruction | `filler/`, `describe/` |
| A10 | The stating question with that instruction | `literalcot/` |
| A11 | A human baseline. It was piloted and no data were collected | Not collected |
| A12 | Corrections, checks and two further runs after peer review | `after_review/`, `after_review_cot/`, `after_review_think/` |
| A13 | Corrections for the final version of the paper | `probe_errors/` |

## Two things that may look odd

- The addendum opens with a canary line. It is a fixed string that lets
  this benchmark be recognised in, and filtered out of, training data.
- Both documents use the file names of the repository in which the study
  was run. Some of those files are not here, and some have other names
  here. Section A13.3 of the addendum lists the names that differ.
