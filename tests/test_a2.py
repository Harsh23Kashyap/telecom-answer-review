def test_record_says_not_ran_without_cohort_meta(tmp_path, monkeypatch):
    import _path
    import a2_finalize
    monkeypatch.setattr(_path, "PKG", str(tmp_path))
    rec = a2_finalize.record(143, "scripts/a2_chain.sh", "s", "f")
    assert rec["ran"] is False and rec["outputs"] == [] and rec["failure_kept"] is True


def test_record_says_ran_once_runner_started(tmp_path, monkeypatch):
    import _path
    import a2_finalize
    monkeypatch.setattr(_path, "PKG", str(tmp_path))
    run = tmp_path / "results" / "runs" / "eval-cite-t0-a1"
    run.mkdir(parents=True)
    (run / "meta.json").write_text("{}")
    (run / "decisions.jsonl").write_text("")
    rec = a2_finalize.record(0, "scripts/a2_chain.sh", "s", "f")
    assert rec["ran"] is True and "results/runs/eval-cite-t0-a1/decisions.jsonl" in rec["outputs"]
    assert "failure_kept" not in rec
