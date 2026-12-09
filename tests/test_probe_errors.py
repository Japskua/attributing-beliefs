"""§A13.1: the committed readout is what the frozen data produces."""

import json

from scripts.analysis import probe_errors


def test_readout_is_current(tmp_path, monkeypatch, capsys):
    committed = json.loads((probe_errors.OUT / "report.json").read_text())
    monkeypatch.setattr(probe_errors, "OUT", tmp_path)
    probe_errors.main()          # also runs the §A12.4 reproduction check
    capsys.readouterr()
    assert json.loads((tmp_path / "report.json").read_text()) == committed


def test_readings_match_the_declared_thresholds():
    report = json.loads((probe_errors.OUT / "report.json").read_text())
    kept = {m: v["share_kept"]
            for name in ("cot", "after_review_cot")
            for m, v in report["probes"][name].items()
            if v["share_kept"] is not None}
    keeps = sorted(m for m, s in kept.items() if s > probe_errors.KEEPS_ERROR)
    assert keeps == report["readings"]["elicitation"]["keeps_error"]
    assert "nemotron-3-ultra" in keeps
    assert report["readings"]["filler"]["left_in_place"] is True
