"""The scenarios written out in data/scenarios/ are the ones the code generates."""

from __future__ import annotations

import json

from scripts import write_scenarios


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
