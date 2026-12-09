# s4/analysis: the pre-registered report

`report.md` holds the tables that were fixed before the main run, computed
from the rows one folder up. `report.json` holds the main numbers again for
programs.

## Sections of the report

1. Unreadable replies per model and condition, against the 10% limit.
2. Success on the 52 chain tests, with a 95% interval, and the region that
   the pre-registration assigns to the score (addendum A1). A score whose
   interval is not entirely above 60% makes no claim about belief use.
3. Success by family and, for the chains, by depth.
4. Stating against acting on the chain tests, paired per scenario, with
   exact McNemar tests and the Holm correction.
5. The `blind` condition beside `full`, on the note and handover tests.
6. Fourteen chains that the pre-registration set apart, which it calls the
   corrective-frame subset, beside the other 38 chain tests.
7. The chains beside their retelling about records (`nonmental`).
8. The chains beside the twelve sealed chains.
9. Chain success along the Qwen3.5 models, from the smallest to the largest.

## How to use it

Read `report.md` as it is. It is written by:

```bash
uv run python scripts/analyze.py --only preregistered
```

Do not edit the two files. The command writes them again unchanged.

Section 4 counts an unreadable reply as not correct, which is how it was
computed for the submitted paper. The paper says that such replies are never
counted as failures, so the published version of that table is the
corrected one in `after_review/report.md`, section A12.1.
