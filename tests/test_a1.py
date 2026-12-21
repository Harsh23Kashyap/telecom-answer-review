import pytest


def _setup(tmp_path, monkeypatch):
    import run_arm
    monkeypatch.setattr(run_arm, "PUBLIC_RUNS", str(tmp_path / "pub"))
    (tmp_path / "pub" / "r1").mkdir(parents=True)
    return str(tmp_path / "priv" / "r1" / "payloads" / "question_1.json"), str(tmp_path / "priv" / "r1" / "receipts" / "question_1.json.gz")


def test_retry_resends_identical_body_after_refusal(tmp_path, monkeypatch):
    import run_arm_a1
    payload, receipt = _setup(tmp_path, monkeypatch)
    seen = []

    def base(body, p, r, timeout):
        seen.append((body, p, r))
        if len(seen) == 1:
            return None, {"returncode": 7, "stderr": "Connection refused"}
        return {"message": {"content": "{}"}}, {"returncode": 0}

    call = run_arm_a1.make_call(base, wait=lambda: True)
    resp, rec = call({"k": 1}, payload, receipt)
    assert rec["returncode"] == 0 and len(seen) == 2
    assert seen[0][0] is seen[1][0]
    assert seen[1][1].endswith("question_1.retry2.json") and seen[1][2].endswith("question_1.retry2.json.gz")
    assert (tmp_path / "pub" / "r1" / "retries.jsonl").read_text().count("\n") == 1


def test_retry_gives_up_when_server_stays_down(tmp_path, monkeypatch):
    import run_arm_a1
    payload, receipt = _setup(tmp_path, monkeypatch)
    calls = []

    def base(body, p, r, timeout):
        calls.append(p)
        return None, {"returncode": 7, "stderr": "Connection refused"}

    resp, rec = run_arm_a1.make_call(base, wait=lambda: False)({"k": 1}, payload, receipt)
    assert resp is None and rec["returncode"] == 7 and len(calls) == 1


def test_wait_for_server_respects_limit(monkeypatch):
    import run_arm_a1

    def down(path, timeout=5):
        raise OSError("refused")

    monkeypatch.setattr(run_arm_a1, "_get", down)
    slept = []
    assert run_arm_a1.wait_for_server(limit=30, poll=15, sleep=slept.append) is False
    assert sum(slept) == 45


@pytest.mark.parametrize("ident,ok", [
    ({"version": "0.32.1", "manifest": "845dbda0ea48ed749caafd9e6037047aa19acfcfd82e704d7ca97d631a0b697e"}, True),
    ({"version": "0.33.0", "manifest": "845dbda0ea48ed749caafd9e6037047aa19acfcfd82e704d7ca97d631a0b697e"}, False),
    ({"version": "0.32.1", "manifest": "deadbeef"}, False),
])
def test_identity_check(ident, ok):
    import run_arm_a1
    assert (run_arm_a1.identity_problems(ident) == []) is ok


def test_eval_refuses_without_amendment_seal(tmp_path, monkeypatch):
    import _path
    import run_arm_a1
    monkeypatch.setattr(_path, "PKG", str(tmp_path))
    with pytest.raises(SystemExit) as e:
        run_arm_a1.main(["--arm", "cite", "--cohort", "eval", "--run-id", "x"])
    assert "amendment seal" in str(e.value)
