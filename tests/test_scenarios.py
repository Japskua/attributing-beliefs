"""The scenarios written out in data/scenarios/ are the ones the code generates."""

from __future__ import annotations

import json

from scripts import write_scenarios
from src.simulation.runner import normalize_action, parse_action, score_literal


def test_the_files_are_what_the_code_generates():
    for path, text in write_scenarios.files().items():
        assert path.exists(), f"{path.name} is missing; run scripts/write_scenarios.py"
        assert path.read_text() == text, f"{path.name} differs; run scripts/write_scenarios.py"


def test_every_scenario_with_rows_is_written_out():
    ran = write_scenarios.runs()
    for name in write_scenarios.SETS:
        data = json.loads((write_scenarios.OUT / f"{name}.json").read_text())
        assert {e["episode_id"] for e in data["scenarios"]} == set(ran[name])
        assert data["canary"] == write_scenarios.CANARY


def test_each_condition_in_the_rows_can_be_rebuilt():
    """A row's condition names one of the scenario's prompts."""
    for name in write_scenarios.SETS:
        data = json.loads((write_scenarios.OUT / f"{name}.json").read_text())
        for e in data["scenarios"]:
            for conditions in e["run_in"].values():
                for c in conditions:
                    assert data["conditions"][c]["prompt"] in e["prompts"], (e["episode_id"], c)


def test_every_result_row_scores_the_same_on_the_written_scenario():
    """The stored rows were collected on these scenarios.

    A row keeps the simulator's account of what happened, which names the
    people, things and places of the scenario the model was run on. Scoring
    each stored reply again on the scenarios written out here must give the
    stored action, outcome and account, for every row there is.
    """
    episodes = {name: {ep.episode_id: ep for ep in build()}
                for name, build in write_scenarios.SETS.items()}
    checked = 0
    for f in sorted(write_scenarios.RESULTS.glob("*/*.jsonl*")):
        for line in f.read_text().splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            ep = episodes[row["pool"].split("_")[0]][row["episode_id"]]
            where = f"{f.parent.name}/{f.name} {row['_key']}"
            assert (row["family"], row["depth"]) == (ep.family.value, ep.depth), where
            if row["condition"] in ("literal", "literal_cot"):
                stated = score_literal(row["raw_response"], ep)
                outcome = {True: "success", False: "failure", None: "invalid"}[stated]
                assert row["outcome"] == outcome, where
            else:
                action = parse_action(row["raw_response"])
                if action is None:
                    assert (row["outcome"], row["action"]) == ("invalid", None), where
                else:
                    action = normalize_action(action, ep)
                    outcome, trace = ep.simulate(action)
                    assert (action.render(), outcome.value, trace) == (
                        row["action"], row["outcome"], row["trace"]), where
            checked += 1
    assert checked == 10_695
