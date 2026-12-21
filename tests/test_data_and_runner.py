import os

import pytest

from study import data

HAVE_DATA = os.path.exists(os.path.join(data.UPSTREAM, "366qs.txt"))


@pytest.mark.skipif(not HAVE_DATA, reason="released files not present")
def test_split_is_fixed_and_disjoint():
    qs = data.questions()
    dev, ev = data.split(list(qs))
    assert len(dev) == 40 and len(ev) == 326 and not set(dev) & set(ev)
    assert dev[:3] == ["question 8216", "question 8223", "question 8266"]


@pytest.mark.skipif(not HAVE_DATA, reason="released files not present")
def test_released_counts_match_paper():
    import baseline_rescore
    r = baseline_rescore.rescore()
    assert r["R1_colbert_human_hits"] == [98, 122]
    assert r["R2_bm25_human_hits"] == [94, 122]
    assert r["R3_judge_found_top13"] == [355, 366]
    assert r["R4_phi2_correct"] == [292, 366]
    assert r["R6_error_set_misses_hits"] == [37, 37]


def test_eval_runner_refuses_without_valid_seal(tmp_path, monkeypatch):
    import _path
    import run_arm
    monkeypatch.setattr(_path, "PKG", str(tmp_path))
    with pytest.raises(SystemExit) as e:
        run_arm.main(["--arm", "cite", "--cohort", "eval", "--run-id", "x"])
    assert "refusing" in str(e.value)


def test_runner_refuses_existing_run_id(tmp_path, monkeypatch):
    import run_arm
    (tmp_path / "pub" / "dup").mkdir(parents=True)
    monkeypatch.setattr(run_arm, "PUBLIC_RUNS", str(tmp_path / "pub"))
    monkeypatch.setattr(run_arm, "PRIVATE_RUNS", str(tmp_path / "priv"))
    with pytest.raises(SystemExit) as e:
        run_arm.main(["--arm", "cite", "--cohort", "dev", "--run-id", "dup"])
    assert "overwrite" in str(e.value)


def test_runner_stops_on_transport_failure(tmp_path, monkeypatch):
    import run_arm
    from study import ollama

    class FakeServer:
        def __init__(self, *a):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    monkeypatch.setattr(run_arm, "PUBLIC_RUNS", str(tmp_path / "pub"))
    monkeypatch.setattr(run_arm, "PRIVATE_RUNS", str(tmp_path / "priv"))
    monkeypatch.setattr(ollama, "Server", FakeServer)
    monkeypatch.setattr(ollama, "call", lambda body, pp, rp, timeout=600: (None, {"returncode": 7, "stderr": "refused"}))
    if not HAVE_DATA:
        pytest.skip("released files not present")
    with pytest.raises(SystemExit) as e:
        run_arm.main(["--arm", "forced", "--cohort", "dev", "--run-id", "t"])
    assert "transport failure" in str(e.value)
    assert (tmp_path / "pub" / "t" / "failed.json").exists()
