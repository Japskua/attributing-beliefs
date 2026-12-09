# after_review: the report on the work done after peer review

This folder holds a report and no model responses. `report.md` is the
readable version and `report.json` holds the same numbers for programs.

After peer review, two computations of the submitted paper were corrected,
several checks were added, and two further collections were run. All of it
was written down in section A12 of the addendum before it was computed or
collected. The section numbers of the report are those of the addendum.

| Section | Contents |
|---|---|
| A12.1 | Stating against acting, recomputed without counting unreadable replies as wrong. The submitted version is shown beside it |
| A12.2 | Chain success with unreadable replies counted as failures, as a sensitivity check |
| A12.3 | Unreadable replies by model and condition |
| A12.4 | The kinds of wrong answer on the chains, with a corrected classifier |
| A12.5 | Stating against acting when both are given the step-by-step instruction |
| A12.6 | The fully informed chain controls |
| A12.7 | The handover pairs: false-belief member, true-belief member, and both right |
| A12.8 | Bootstrap intervals that resample groups of related scenarios |
| A12.9 | The step-by-step instruction on the remaining seven models (`after_review_cot/`) |
| A12.10 | Built-in reasoning switched on (`after_review_think/`) |

## How to use it

Read `report.md` as it is. It is written by:

```bash
uv run python scripts/analyze.py --only after_review
```

Do not edit the two files. The command writes them again unchanged. Before
it reports anything, the script reproduces the numbers of the submitted
paper that it corrects, and it stops if one of them differs.
