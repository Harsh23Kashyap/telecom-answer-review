"""Run one arm of the local stand-in agent over the development slice or the sealed evaluation cohort.

Evaluation runs refuse to start unless results/freeze.json exists and every sealed file is unchanged.
No run directory is ever reused: a repeated run id is an error. A transport failure (server down, HTTP error)
stops the run and leaves failed.json; the attempt is repeated under a new run id.
"""
import argparse
import json
import os
import platform
import subprocess
import sys
import time

import _path  # noqa: F401
from prt import integrity
from study import abbrev, agent, data, ollama

PUBLIC_RUNS = os.path.join(_path.PKG, "results", "runs")
PRIVATE_RUNS = os.path.join(_path.PKG, "private", "runs")


def seal_problems():
    if not os.path.exists(os.path.join(_path.PKG, "results", "freeze.json")):
        return ["no seal: results/freeze.json is missing"]
    return integrity.check_seal(_path.PKG)


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--arm", choices=agent.ARMS, required=True)
    p.add_argument("--cohort", choices=("dev", "eval"), required=True)
    p.add_argument("--run-id", required=True)
    p.add_argument("--temperature", type=float, default=0.0)
    p.add_argument("--seed", type=int, default=0)
    a = p.parse_args(argv)

    if a.cohort == "eval":
        problems = seal_problems()
        if problems:
            sys.exit("refusing to run the evaluation cohort: " + "; ".join(problems))
    pub = os.path.join(PUBLIC_RUNS, a.run_id)
    priv = os.path.join(PRIVATE_RUNS, a.run_id)
    if os.path.exists(pub) or os.path.exists(priv):
        sys.exit(f"refusing to overwrite run {a.run_id}")
    os.makedirs(pub)
    os.makedirs(os.path.join(priv, "payloads"))
    os.makedirs(os.path.join(priv, "receipts"))

    data.verify_pins()
    qs = data.questions()
    dev, ev = data.split(list(qs))
    cohort = dev if a.cohort == "dev" else ev
    ch = data.chunks()
    gloss = abbrev.glossary()
    meta = {"arm": a.arm, "cohort": a.cohort, "n": len(cohort), "temperature": a.temperature, "seed": a.seed,
            "model": ollama.MODEL, "num_ctx": ollama.NUM_CTX, "num_predict": ollama.NUM_PREDICT, "k": data.K,
            "ollama_version": subprocess.run(["ollama", "--version"], capture_output=True, text=True).stdout.strip()
            or subprocess.run(["ollama", "--version"], capture_output=True, text=True).stderr.strip(),
            "machine": platform.platform(), "started": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
            "seal_checked": a.cohort == "eval"}
    with integrity.open_new(os.path.join(pub, "meta.json")) as f:
        json.dump(meta, f, indent=1)

    started = time.time()
    with ollama.Server(os.path.join(priv, "server.log")), integrity.open_new(os.path.join(pub, "decisions.jsonl")) as out:
        for i, qid in enumerate(cohort):
            q = qs[qid]
            texts = [t for t, _ in ch[qid]]
            prompt = agent.build_prompt(a.arm, q, texts, abbrev.find(q["question"], q["options"], gloss), data.strip_release)
            body = ollama.payload(prompt, agent.SYSTEM, a.temperature, a.seed)
            slug = qid.replace(" ", "_")
            t0 = time.time()
            resp, receipt = ollama.call(body, os.path.join(priv, "payloads", slug + ".json"),
                                        os.path.join(priv, "receipts", slug + ".json.gz"))
            if receipt["returncode"] != 0 or resp is None or "error" in resp:
                with integrity.open_new(os.path.join(pub, "failed.json")) as f:
                    json.dump({"qid": qid, "i": i + 1, "returncode": receipt["returncode"], "stderr": receipt["stderr"][-500:],
                               "error": (resp or {}).get("error"), "at": time.strftime("%Y-%m-%dT%H:%M:%S%z")}, f)
                sys.exit(f"transport failure on {qid}; run {a.run_id} kept as failed, repeat under a new run id")
            content = resp.get("message", {}).get("content")
            dec = agent.parse(a.arm, content, len(q["options"]), texts)
            rec = {"qid": qid, "arm": a.arm, **dec, "correct": dec["answer"] == q["answer"] if dec["status"] == "answered" else None,
                   "chosen_correct": dec["answer"] == q["answer"] if dec["answer"] is not None else None,
                   "seconds": round(time.time() - t0, 3), "returncode": receipt["returncode"],
                   "prompt_tokens": (resp or {}).get("prompt_eval_count"), "output_tokens": (resp or {}).get("eval_count")}
            out.write(json.dumps(rec) + "\n")
            out.flush()
            integrity.append_progress(os.path.join(pub, "progress.jsonl"),
                                      {"i": i + 1, "of": len(cohort), "qid": qid, "status": dec["status"], "elapsed": round(time.time() - started, 1)})
    with integrity.open_new(os.path.join(pub, "done.json")) as f:
        json.dump({"finished": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "seconds": round(time.time() - started, 1)}, f)


if __name__ == "__main__":
    main()
