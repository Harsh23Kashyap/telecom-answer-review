"""Rebuild a run's decisions from its kept receipts with the current parser, into a new run directory.

Used on development-slice runs after a pre-seal parser change; the original run is left untouched.
"""
import argparse
import gzip
import json
import os
import shutil

import _path  # noqa: F401
from prt import integrity
from study import agent, data

RUNS = os.path.join(_path.PKG, "results", "runs")
PRIVATE = os.path.join(_path.PKG, "private", "runs")


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--src", required=True)
    p.add_argument("--dst", required=True)
    a = p.parse_args(argv)
    qs = data.questions()
    ch = data.chunks()
    src = os.path.join(RUNS, a.src)
    with open(os.path.join(src, "decisions.jsonl")) as f:
        old = [json.loads(line) for line in f]
    dst = os.path.join(RUNS, a.dst)
    os.makedirs(dst)
    shutil.copy(os.path.join(src, "meta.json"), os.path.join(dst, "meta.json"))
    with integrity.open_new(os.path.join(dst, "decisions.jsonl")) as out:
        for rec in old:
            q = qs[rec["qid"]]
            with gzip.open(os.path.join(PRIVATE, a.src, "receipts", rec["qid"].replace(" ", "_") + ".json.gz")) as g:
                receipt = json.loads(g.read())
            try:
                content = json.loads(receipt["stdout"])["message"]["content"]
            except (json.JSONDecodeError, KeyError, TypeError):
                content = None
            dec = agent.parse(rec["arm"], content, len(q["options"]), [t for t, _ in ch[rec["qid"]]])
            new = {**{k: rec[k] for k in ("qid", "arm", "seconds", "returncode", "prompt_tokens", "output_tokens")}, **dec,
                   "correct": dec["answer"] == q["answer"] if dec["status"] == "answered" else None,
                   "chosen_correct": dec["answer"] == q["answer"] if dec["answer"] is not None else None,
                   "reparsed_from": a.src}
            out.write(json.dumps(new) + "\n")


if __name__ == "__main__":
    main()
