"""Registered secondaries S5 and S9 for the sealed cite run, written after the seal (analyze.py does not compute them)."""
import argparse
import json
import os

import _path  # noqa: F401
from study import analysis, data

RUNS = os.path.join(_path.PKG, "results", "runs")


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--cite", required=True)
    p.add_argument("--out", required=True)
    a = p.parse_args(argv)
    data.verify_pins()
    cite = analysis.load_run(os.path.join(RUNS, a.cite))
    qids = sorted(cite)
    answered = [q for q in qids if not analysis.declined(cite[q])]
    mismatch = sum(1 for q in answered if cite[q]["chunk_mismatch"])
    sample, errors, _ = data.human_recall()
    # The 122 sample label wins where a question carries both labels; disagreements are counted.
    label, conflicts = {}, 0
    for q in qids:
        if q in sample:
            label[q] = sample[q]
            if q in errors and errors[q] != sample[q]:
                conflicts += 1
        elif q in errors:
            label[q] = errors[q]
    out = {"cite_run": a.cite, "n": len(qids),
           "S5_chunk_mismatch_among_answered": [mismatch, len(answered)],
           "S9": {"labelled_eval_questions": len(label), "label_conflicts_sample_vs_errors": conflicts}}
    for name, val in (("human_miss", 0), ("human_hit", 1)):
        sub = [q for q in label if label[q] == val]
        out["S9"][name] = {"declined": sum(1 for q in sub if analysis.declined(cite[q])), "n": len(sub)}
    path = os.path.join(_path.PKG, "results", "analysis", f"{a.out}.json")
    with open(path, "x") as f:
        json.dump(out, f, indent=1)
    print(json.dumps(out))


if __name__ == "__main__":
    main()
