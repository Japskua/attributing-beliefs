# Tests

```bash
uv run pytest tests -q
```

221 tests, about fifteen seconds, no API key and no network.

| File | What it checks |
|---|---|
| `test_simulation.py` | The instrument. It rebuilds every scenario set and compares it with a stored SHA-256 hash. It runs the admissibility check on every scenario: a policy that tracks the character's belief must succeed, and policies that ignore it must fail. It holds all 39 gated shortcut policies at or below 60% on the scenarios each applies to. It also checks how a reply is parsed and how the prompt of each condition is built |
| `test_after_review.py` | The script that collected the two runs made after peer review, `scripts/run_after_review.py`, against a stand-in for the model API: it sends the declared request, scores only the answer and never the reasoning text, and never spends past its budget. It also checks helper functions of `scripts/analysis/after_review.py` |
| `test_scenarios.py` | That the scenarios written out in `data/scenarios/` are exactly the ones the code generates, and that every scenario with a result row is among them. It also scores every stored reply again and requires the stored action, outcome and trace, which ties the 10,695 result rows to these scenarios |
| `test_probe_errors.py` | That `data/results/simulation/probe_errors/report.json` is exactly what `scripts/analysis/probe_errors.py` computes from the stored responses |

## How to read a failure

- A hash mismatch in `test_simulation.py` means that scenario generation
  changed. The stored responses were collected on the scenarios as they
  are, so a change there breaks the link between the data and the code.
- A shortcut above 60% means that a policy which ignores beliefs now solves
  too much of a scenario set.
- A failure in `test_probe_errors.py` means that the stored report and the
  stored responses no longer agree.

The classes in `test_simulation.py` named after a round or a version, such
as `TestRound8` or `TestFreezeV7`, hold the checks added after each round
of the adversarial review that the paper describes.
