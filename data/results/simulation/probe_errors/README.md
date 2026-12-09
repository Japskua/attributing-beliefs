# probe_errors: the kinds of wrong answer under each instruction

This folder holds a report and no model responses. `report.md` is the
readable version and `report.json` holds the same numbers for programs.

When a model fails a chain, the most common wrong answer is to go to the
venue where the meeting really is, instead of the venue where the person
believes it is. The report counts how many failures are of that kind, by
default and under each added instruction, for every model that was given
the instruction. It has one section per collection: `cot`,
`after_review_cot`, `filler` and `describe`. A last section, Readings,
applies thresholds that were fixed beforehand to those counts.

The addendum declares this analysis in section A13.1.

## How to use it

Read `report.md` as it is. It is written by:

```bash
uv run python scripts/analyze.py --only probe_errors
```

Do not edit the two files. The command writes them again unchanged, and a
test (`tests/test_probe_errors.py`) fails if the stored report differs from
what the script computes.
