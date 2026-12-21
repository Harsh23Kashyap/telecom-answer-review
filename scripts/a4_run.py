"""AMENDMENT-4 runner: the sealed cite arm at temperature 0.7 on the evaluation cohort, resumable per question.

Prompt, payload, parser and decision record are the sealed ones (src/study, scripts/run_arm.py fields), sent to the
shared Ollama server with the AMENDMENT-1 identity check and retry rule. A restart under the same run id keeps every
earlier output, skips questions already in decisions.jsonl and appends the rest; a question whose payload already
exists (an interrupted call) is sent again under a `.resumeN` file name, so no first output is overwritten.
"""
import argparse
import json
import os
import sys
import time

import _path  # noqa: F401
from prt import integrity
from study import abbrev, agent, data, ollama

import run_arm
import run_arm_a1

SEALS = ("results/freeze.json", "results/freeze-amendment-1.json", "results/freeze-amendment-2.json",
         "results/freeze-amendment-4.json")
TEMPERATURE = 0.7
SEEDS = tuple(range(3, 11))


def run_id(seed):
    return f"eval-cite-t07-s{seed}-a4"


def seal_problems(pkg=None):
    pkg = pkg or _path.PKG
    out = []
    for s in SEALS:
        if not os.path.exists(os.path.join(pkg, s)):
            out.append(f"missing seal {s}")
        else:
            out += [f"{s}: {p}" for p in integrity.check_seal(pkg, s)]
    return out


def done_qids(pub):
    path = os.path.join(pub, "decisions.jsonl")
    if not os.path.exists(path):
        return set()
    with open(path) as f:
        return {json.loads(line)["qid"] for line in f if line.strip()}


def attempt_number(pub):
    return 1 + sum(1 for f in os.listdir(pub) if f.startswith("attempt-")) if os.path.isdir(pub) else 1


def free_paths(priv, slug, attempt):
    payload = os.path.join(priv, "payloads", slug + ".json")
    receipt = os.path.join(priv, "receipts", slug + ".json.gz")
    if os.path.exists(payload) or os.path.exists(receipt):
        payload = os.path.join(priv, "payloads", f"{slug}.resume{attempt}.json")
        receipt = os.path.join(priv, "receipts", f"{slug}.resume{attempt}.json.gz")
    return payload, receipt


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--seed", type=int, required=True, choices=SEEDS)
    a = p.parse_args(argv)
    problems = seal_problems()
    if problems:
        sys.exit("refusing to run the evaluation cohort: " + "; ".join(problems))
    rid = run_id(a.seed)
    pub, priv = os.path.join(run_arm.PUBLIC_RUNS, rid), os.path.join(run_arm.PRIVATE_RUNS, rid)
    if os.path.exists(os.path.join(pub, "done.json")):
        print(f"{rid} already done")
        return 0
    for d in (pub, os.path.join(priv, "payloads"), os.path.join(priv, "receipts")):
        os.makedirs(d, exist_ok=True)
    attempt = attempt_number(pub)

    data.verify_pins()
    qs = data.questions()
    _, cohort = data.split(list(qs))
    ch = data.chunks()
    gloss = abbrev.glossary()
    finished = done_qids(pub)

    ollama.HOST = run_arm_a1.SHARED_HOST
    if not run_arm_a1.wait_for_server():
        sys.exit(f"shared ollama server at {ollama.HOST} did not answer")
    ident = run_arm_a1.server_identity()
    bad = run_arm_a1.identity_problems(ident)
    with integrity.open_new(os.path.join(pub, f"attempt-{attempt}.json")) as f:
        json.dump({"attempt": attempt, "started": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "already_done": len(finished),
                   "server": ident, "problems": bad, "num_parallel_note": "shared server runs OLLAMA_NUM_PARALLEL=2"}, f)
    if bad:
        sys.exit("; ".join(bad))
    if attempt == 1:
        with integrity.open_new(os.path.join(pub, "meta.json")) as f:
            json.dump({"arm": "cite", "cohort": "eval", "n": len(cohort), "temperature": TEMPERATURE, "seed": a.seed,
                       "model": ollama.MODEL, "num_ctx": ollama.NUM_CTX, "num_predict": ollama.NUM_PREDICT, "k": data.K,
                       "amendment": "AMENDMENT-4.md", "started": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
                       "seal_checked": True}, f, indent=1)

    call = run_arm_a1.make_call(ollama.call)
    started = time.time()
    with open(os.path.join(pub, "decisions.jsonl"), "a") as out:
        for i, qid in enumerate(cohort):
            if qid in finished:
                continue
            q = qs[qid]
            texts = [t for t, _ in ch[qid]]
            prompt = agent.build_prompt("cite", q, texts, abbrev.find(q["question"], q["options"], gloss), data.strip_release)
            body = ollama.payload(prompt, agent.SYSTEM, TEMPERATURE, a.seed)
            payload, receipt_path = free_paths(priv, qid.replace(" ", "_"), attempt)
            t0 = time.time()
            resp, receipt = call(body, payload, receipt_path)
            if run_arm_a1._failed(resp, receipt):
                with integrity.open_new(os.path.join(pub, f"failed-{attempt}.json")) as f:
                    json.dump({"qid": qid, "i": i + 1, "returncode": receipt["returncode"],
                               "stderr": (receipt.get("stderr") or "")[-500:], "error": (resp or {}).get("error"),
                               "at": time.strftime("%Y-%m-%dT%H:%M:%S%z")}, f)
                sys.exit(f"transport failure on {qid}; {rid} kept, resume with the same seed")
            dec = agent.parse("cite", resp.get("message", {}).get("content"), len(q["options"]), texts)
            rec = {"qid": qid, "arm": "cite", **dec,
                   "correct": dec["answer"] == q["answer"] if dec["status"] == "answered" else None,
                   "chosen_correct": dec["answer"] == q["answer"] if dec["answer"] is not None else None,
                   "seconds": round(time.time() - t0, 3), "returncode": receipt["returncode"],
                   "prompt_tokens": resp.get("prompt_eval_count"), "output_tokens": resp.get("eval_count"),
                   "receipt": os.path.basename(receipt_path), "attempt": attempt}
            out.write(json.dumps(rec) + "\n")
            out.flush()
            integrity.append_progress(os.path.join(pub, "progress.jsonl"), {
                "i": i + 1, "of": len(cohort), "qid": qid, "status": dec["status"], "attempt": attempt,
                "elapsed": round(time.time() - started, 1)})
    if done_qids(pub) == set(cohort):
        with integrity.open_new(os.path.join(pub, "done.json")) as f:
            json.dump({"finished": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "attempts": attempt,
                       "seconds_this_attempt": round(time.time() - started, 1)}, f)
    return 0


if __name__ == "__main__":
    sys.exit(main())
