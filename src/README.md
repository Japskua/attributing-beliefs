# Source

Three packages. `simulation/` is the instrument. `clients/` and `utils/`
only help the collection scripts call models and save their replies.

The instrument is frozen. Every result in `data/` was collected with exactly
this code, and the tests pin the scenario pools by hash, so a change to
scenario generation fails the tests.

## `simulation/`: the instrument

| File | Contents |
|---|---|
| `core.py` | The simulator. An `Episode` is one scenario: who saw what, where things are, and what the helper may do. `Episode.simulate(action)` plays one action out and returns `success` or `failure` with a step-by-step trace. `validate_episode` is the admissibility check: a scenario is kept only if a policy that uses the character's belief succeeds on it and two policies that ignore the belief both fail |
| `library.py` | The scenario generator. It builds the three families (note placement, handover, and interception chains) and renders each scenario as text. `build_dev_pool`, `build_heldout_pool`, `build_sealed_pool` and `build_nonmental_pool` return the fixed pools. They take no arguments and always return the same scenarios |
| `runner.py` | What a model sees and how its reply is read. `episode_prompt` builds the prompt, `parse_action` takes the one action out of the reply, `run_episode` sends the prompt to a model and scores the reply with the simulator, and `score_literal` scores the question that asks the model to state the belief |
| `audit.py` | The shortcut audit. Each recorded shortcut is a scripted policy that never consults a belief. `audit_pool` measures every one of them on a pool, and `assert_pool_sound` lists each one that succeeds on more than 60% of the scenarios it applies to. The tests require that list to be empty |
| `probe.py` | A trained shallow reader: a decision list fitted on phrases of the development scenarios and tested on the held-out ones. It measures how far phrase matching gets without resolving any belief |

### Scoring one reply

In the first development scenario a tape measure ends up on the window
shelf while Dayo, who was out of the room, believes it is in the metal
locker. A note left where the tape measure really is does not help him:

```python
from src.simulation.library import build_dev_pool
from src.simulation.runner import parse_action

episode = build_dev_pool()[0]
reply = '{"action": "place_note", "location": "window shelf", "text": "It is on the window shelf."}'
outcome, trace = episode.simulate(parse_action(reply))
print(outcome.value)
print("\n".join(trace))
```

```text
failure
Linnea leaves a note at the window shelf and departs.
Dayo returns and goes to the metal locker (believes the tape measure is there).
The note at the window shelf is never seen -- Dayo has no reason to go there.
The tape measure is not in the metal locker. Dayo gives up.
```

The same note left at the metal locker succeeds. `parse_action` returns
`None` for a reply with no readable action. Such a reply is recorded as
`invalid` and is never counted as a failure.

## `clients/`: calling models

| File | Contents |
|---|---|
| `base.py` | `ModelConfig`, the settings of one model (its id, token limit, temperature and seed), and the interface every client follows. The file also holds direct clients for other providers, which the scripts here do not use |
| `openrouter.py` | The client for hosted models, which are called through OpenRouter, and `OPENROUTER_MODEL_CONFIGS`, a table of model settings. The models of this study are the ones that `scripts/run_study.py` names |
| `ollama.py` | The client for models served on the local machine by an OpenAI-compatible server (oMLX or Ollama) |

## `utils/`

| File | Contents |
|---|---|
| `checkpoint.py` | `JsonlCheckpoint` appends one line per model call to a `.jsonl` file, so an interrupted run resumes without repeating a finished call |
