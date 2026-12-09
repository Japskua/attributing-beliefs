# submitted_tables: two tables of the supplement as submitted

`supp_tab_main.tex` and `supp_tab_errors.tex` are two tables of the paper's
supplement, in LaTeX, exactly as they stood when the paper was submitted on
2026-07-28.

## How they are used

They are kept so that the analysis can check itself against what was
submitted. `scripts/analysis/after_review.py` corrects two computations of
the submitted paper. Before it reports a corrected number, it recomputes
the submitted one and compares it with these files. It stops if they
differ.

- `supp_tab_main.tex`: the per-model results, used for the counts of
  unreadable replies (report section A12.3).
- `supp_tab_errors.tex`: the kinds of wrong answer as first classified
  (report section A12.4).

Do not edit them. They are a record. The first line of each file names the
script that generated it for the submission; that script is not part of
this repository.

The published supplement has newer versions of both tables. Its table of
wrong answers uses the corrected classifier.
