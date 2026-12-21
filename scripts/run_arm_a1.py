"""AMENDMENT-1 runner: the sealed scripts/run_arm.py, pointed at the shared Ollama server instead of a private one.

Prompts, options, parser, cohort and outputs are the sealed ones. Two things differ: no server is started or
stopped (the orchestrator runs one shared server on 127.0.0.1:11434), and a transport failure waits for that
server to come back and re-sends the identical body, with every retry logged, before the sealed stop applies.
"""
import json
import os
import sys
import time
import urllib.request

import _path  # noqa: F401
from prt import integrity
from study import ollama

import run_arm

SHARED_HOST = "127.0.0.1:11434"
EXPECTED_VERSION = "0.32.1"
EXPECTED_MANIFEST = "845dbda0ea48ed749caafd9e6037047aa19acfcfd82e704d7ca97d631a0b697e"
MAX_RETRIES = 5
WAIT_LIMIT_S = 30 * 60
POLL_S = 15
AMENDMENT_SEAL = os.path.join("results", "freeze-amendment-1.json")


def _get(path, timeout=5):
    with urllib.request.urlopen(f"http://{SHARED_HOST}{path}", timeout=timeout) as r:
        return json.load(r)


def server_identity():
    version = _get("/api/version")["version"]
    tag = next((m for m in _get("/api/tags")["models"] if m["name"] == ollama.MODEL), None)
    return {"host": SHARED_HOST, "version": version, "manifest": tag["digest"] if tag else None,
            "checked": time.strftime("%Y-%m-%dT%H:%M:%S%z")}


def identity_problems(ident):
    out = []
    if ident["version"] != EXPECTED_VERSION:
        out.append(f"server version {ident['version']} is not {EXPECTED_VERSION}")
    if ident["manifest"] != EXPECTED_MANIFEST:
        out.append(f"{ollama.MODEL} manifest {ident['manifest']} is not the pinned {EXPECTED_MANIFEST}")
    return out


def wait_for_server(limit=WAIT_LIMIT_S, poll=POLL_S, sleep=time.sleep):
    waited = 0
    while waited <= limit:
        try:
            _get("/api/version")
            return True
        except OSError:
            sleep(poll)
            waited += poll
    return False


def _public_dir(private_run_dir):
    return os.path.join(run_arm.PUBLIC_RUNS, os.path.basename(private_run_dir))


def _failed(resp, receipt):
    return receipt["returncode"] != 0 or resp is None or "error" in resp


def make_call(base_call, wait=wait_for_server, max_retries=MAX_RETRIES):
    def call(body, payload_path, receipt_path, timeout=600):
        resp, receipt = base_call(body, payload_path, receipt_path, timeout)
        attempt = 1
        while _failed(resp, receipt) and attempt <= max_retries:
            attempt += 1
            up = wait()
            integrity.append_progress(os.path.join(_public_dir(os.path.dirname(os.path.dirname(payload_path))), "retries.jsonl"), {
                "payload": os.path.basename(payload_path), "attempt": attempt, "returncode": receipt["returncode"],
                "error": (resp or {}).get("error"), "server_back": up, "at": time.strftime("%Y-%m-%dT%H:%M:%S%z")})
            if not up:
                break
            resp, receipt = base_call(body, payload_path[:-len(".json")] + f".retry{attempt}.json",
                                      receipt_path[:-len(".json.gz")] + f".retry{attempt}.json.gz", timeout)
        return resp, receipt
    return call


class SharedServer:
    """Checks the shared server serves the pinned model; starts and stops nothing."""

    def __init__(self, log_path):
        self.log_path = log_path

    def __enter__(self):
        if not wait_for_server():
            raise RuntimeError(f"shared ollama server at {SHARED_HOST} did not answer")
        ident = server_identity()
        problems = identity_problems(ident)
        with integrity.open_new(os.path.join(_public_dir(os.path.dirname(self.log_path)), "server-a1.json")) as f:
            json.dump({**ident, "problems": problems, "num_parallel_note": "shared server runs OLLAMA_NUM_PARALLEL=2"}, f)
        if problems:
            raise RuntimeError("; ".join(problems))
        return self

    def __exit__(self, *exc):
        return False


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if "--cohort" in argv and argv[argv.index("--cohort") + 1] == "eval":
        if not os.path.exists(os.path.join(_path.PKG, AMENDMENT_SEAL)):
            sys.exit("refusing: no amendment seal " + AMENDMENT_SEAL)
        problems = integrity.check_seal(_path.PKG, AMENDMENT_SEAL)
        if problems:
            sys.exit("refusing: amendment seal broken: " + "; ".join(problems))
    ollama.HOST = SHARED_HOST
    ollama.Server = SharedServer
    ollama.call = make_call(ollama.call)
    run_arm.main(argv)


if __name__ == "__main__":
    main()
