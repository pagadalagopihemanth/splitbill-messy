import runpy
import tempfile


def test_demo_prints_correct_settlement(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    monkeypatch.setenv("SPLITBILL_DB", str(tmp_path / "unused.db"))
    runpy.run_module("app.demo", run_name="__main__")
    output = capsys.readouterr().out
    assert "Dev pays Asha \u20b934.00" in output
    assert "Rhea pays Asha \u20b933.00" in output
