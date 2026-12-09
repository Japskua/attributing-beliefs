# The instrument

Everything that defines the task: the scenarios, the prompt, how a reply is
read, and how an action is scored. No language model is involved in scoring.

## Files

| File | Contents |
|---|---|
| `core.py` | The simulator. An `Episode` is one scenario: who saw what, where things are, and what the helper may do. `Episode.simulate(action)` plays one action out and returns `success` or `failure` with a step-by-step trace. `validate_episode` is the admissibility check. A test scenario is kept only if a policy that tracks the character's belief succeeds on it and a policy that acts on the true state of the world fails. For note placement and handover, a policy that is shown only what the character saw must fail as well |
| `library.py` | The scenario generator. It builds the three families and renders each scenario as text. The functions in the next table return the fixed scenario sets |
| `runner.py` | What a model sees and how its reply is read. `episode_prompt` builds the prompt, `parse_action` takes the one action out of the reply, `run_episode` sends the prompt to a model and scores the reply with the simulator, and `score_literal` scores the question that asks the model to state the belief |
| `audit.py` | The shortcut audit. A shortcut is a scripted policy that reads the text of a scenario and never works out a belief. `audit_pool` measures every one of them on a scenario set. 39 of them are gates: `assert_pool_sound` reports each gate that succeeds on more than 60% of the scenarios it applies to, and `library.py` refuses to build a scenario set for which it reports any |
| `probe.py` | A trained shallow reader: a decision list fitted on phrases of the development scenarios and tested on the held-out ones. It measures how far phrase matching gets without resolving any belief |

## The three families

- **Note placement.** An object is moved several times. A person watches
  some of the moves and then leaves. The helper may attach one note to a
  container or move the object once. The note helps only where that person
  will look, which is where they last saw the object.
- **Handover.** A person reaches into the container where an object used to
  be. If they did not see it move, they want the object. If they did see it
  move, they want what is in that container now. The two cases look almost
  the same and have opposite right answers.
- **Interception chains.** A meeting is moved up to three times across four
  venues, and each person hears about some of the moves. The first person
  goes where they believe the meeting is. Each further person sets out to
  catch the one before, and goes where they believe that person will turn
  up. The helper must go where the last person in the chain will go.

## The scenario sets

Each function takes no arguments and always returns the same scenarios.

| Function | Scenarios | Used for |
|---|---|---|
| `build_heldout_pool()` | 104 | The paper's results: 24 note placements, 12 handovers with their 12 true-belief twins, and 52 chains with 4 fully informed controls |
| `build_dev_pool()` | 74 | Development. The checks that came before each run used a few of them |
| `build_sealed_pool()` | 12 | Chains of a structure that no reviewing model was shown |
| `build_nonmental_pool()` | 56 | The held-out chains retold about records instead of people's beliefs |
| `build_pilot_set()` | 28 | An early set that the tests still use |

The scenarios that were run on models are also written out as text, in
`data/scenarios/`.

A scenario with `is_control` set is a control: a true-belief twin or a
fully informed chain, where acting on the true state of the world is the
right answer. Controls are reported separately from the tests.

## Scoring one reply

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

To see the prompt of a scenario, call `episode_prompt(episode)` from
`runner.py`.
