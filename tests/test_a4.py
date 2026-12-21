import json

import numpy as np


def test_free_paths_never_reuse_an_existing_payload(tmp_path):
    import a4_run
    (tmp_path / "payloads").mkdir()
    (tmp_path / "receipts").mkdir()
    p, r = a4_run.free_paths(str(tmp_path), "question_1", 2)
    assert p.endswith("payloads/question_1.json") and r.endswith("receipts/question_1.json.gz")
    (tmp_path / "payloads" / "question_1.json").write_text("{}")
    p, r = a4_run.free_paths(str(tmp_path), "question_1", 2)
    assert p.endswith("question_1.resume2.json") and r.endswith("question_1.resume2.json.gz")


def test_resume_reads_done_questions_and_counts_attempts(tmp_path):
    import a4_run
    (tmp_path / "decisions.jsonl").write_text(json.dumps({"qid": "question 1"}) + "\n" + json.dumps({"qid": "question 5"}) + "\n")
    assert a4_run.done_qids(str(tmp_path)) == {"question 1", "question 5"}
    assert a4_run.attempt_number(str(tmp_path)) == 1
    (tmp_path / "attempt-1.json").write_text("{}")
    assert a4_run.attempt_number(str(tmp_path)) == 2


def test_refuses_without_amendment_4_seal(tmp_path):
    import a4_run
    assert any("freeze-amendment-4" in p for p in a4_run.seal_problems(str(tmp_path)))


def test_seeds_are_the_eight_new_ones():
    import a4_run
    assert a4_run.SEEDS == (3, 4, 5, 6, 7, 8, 9, 10)
    assert a4_run.run_id(3) == "eval-cite-t07-s3-a4"


def test_decision_rule():
    import a4_analyze
    assert a4_analyze.decide([0.01, 0.5]) == "supported"
    assert a4_analyze.decide([-0.5, -0.01]) == "not supported"
    assert a4_analyze.decide([-0.2, 0.2]).startswith("tie")
    assert a4_analyze.decide([-0.6, 0.3]) == "inconclusive"


def test_two_way_bootstrap_is_zero_when_flags_equal_control():
    import a4_analyze
    rng = np.random.default_rng(0)
    error = rng.random(200) < 0.2
    flags = rng.random((4, 200)) < 0.15
    diff, lrr = a4_analyze.two_way(flags, flags.copy(), error, b=200)
    assert np.allclose(diff, 0.0) and np.isfinite(lrr).all()


def test_finalize_record_without_runs_says_not_ran(tmp_path, monkeypatch):
    import _path
    import a4_finalize
    monkeypatch.setattr(_path, "PKG", str(tmp_path))
    rec = a4_finalize.record(1, "scripts/a4_chain.sh", "s", "f")
    assert rec["ran"] is False and rec["outputs"] == [] and rec["failure_kept"] is True
