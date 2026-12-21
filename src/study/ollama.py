"""A private Ollama server on 127.0.0.1 for one run, and one receipt per model call."""
import json
import os
import subprocess
import time
import urllib.request

from prt import integrity

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
MODELS_DIR = os.path.join(ROOT, "cache", "ollama-models")
HOST = "127.0.0.1:11487"
MODEL = "qwen2.5:7b-instruct-q4_K_M"
NUM_CTX = 8192
NUM_PREDICT = 256


def clean_env():
    env = {"PATH": "/opt/homebrew/bin:/usr/bin:/bin", "HOME": os.environ.get("HOME", "/tmp"),
           "OLLAMA_HOST": HOST, "OLLAMA_MODELS": MODELS_DIR, "OLLAMA_NOPRUNE": "1", "OLLAMA_NO_CLOUD": "1",
           "OLLAMA_NUM_PARALLEL": "1", "OLLAMA_KEEP_ALIVE": "30m"}
    return env


class Server:
    def __init__(self, log_path):
        self.log_path = log_path
        self.proc = None

    def __enter__(self):
        self.log = open(self.log_path, "a")
        self.proc = subprocess.Popen(["ollama", "serve"], env=clean_env(), stdout=self.log, stderr=subprocess.STDOUT)
        for _ in range(120):
            try:
                with urllib.request.urlopen(f"http://{HOST}/api/tags", timeout=2) as r:
                    tags = json.load(r)
                if not any(m["name"] == MODEL for m in tags.get("models", [])):
                    raise RuntimeError(f"{MODEL} not in {MODELS_DIR}")
                return self
            except (OSError, ValueError):
                time.sleep(0.5)
        raise RuntimeError("ollama server did not start")

    def __exit__(self, *exc):
        self.proc.terminate()
        try:
            self.proc.wait(timeout=30)
        except subprocess.TimeoutExpired:
            self.proc.kill()
        self.log.close()


def payload(prompt, system, temperature, seed):
    return {"model": MODEL, "stream": False, "format": "json",
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}],
            "options": {"temperature": temperature, "seed": seed, "num_ctx": NUM_CTX, "num_predict": NUM_PREDICT}}


def call(body, payload_path, receipt_path, timeout=600):
    with integrity.open_new(payload_path) as f:
        json.dump(body, f)
    cmd = ["curl", "-sS", "--max-time", str(timeout), f"http://{HOST}/api/chat", "-H", "Content-Type: application/json",
           "-d", "@" + payload_path]
    receipt = integrity.run_with_receipt(cmd, receipt_path, timeout=timeout + 30, env=clean_env(), inputs=[payload_path])
    if receipt["returncode"] != 0:
        return None, receipt
    try:
        resp = json.loads(receipt["stdout"])
    except json.JSONDecodeError:
        return None, receipt
    return resp, receipt
