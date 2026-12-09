# Source

Three packages.

| Folder | Contents |
|---|---|
| [`simulation/`](simulation/README.md) | The instrument. It generates the scenarios, builds the prompt a model sees, reads the model's action and computes whether the action helped |
| [`clients/`](clients/README.md) | Clients that send a prompt to a model and return its reply |
| [`utils/`](utils/README.md) | The checkpoint writer that saves one line per model call |

Only `simulation/` is needed to look at scenarios, to score a reply or to
run the analysis. `clients/` and `utils/` are used only by the scripts that
collect new responses.

## How to use it

The code is imported from the repository root, for example
`from src.simulation.library import build_dev_pool`. Run Python from the
root folder so that the import works:

```bash
uv run python -c "from src.simulation.library import build_heldout_pool; print(len(build_heldout_pool()))"
```

The instrument is frozen. Every result in `data/` was collected with exactly
this code, and the tests pin the scenario sets by hash, so a change to
scenario generation fails the tests.
