"""Released-output replay of Table I, the 96.99% judge figure, Table IV(a) Phi-2, Table VII and Table VIII."""
import json
import os
import sys

import _path  # noqa: F401
from prt import integrity
from study import data

OUT = os.path.join(_path.PKG, "results", "baseline", "rescore.json")


def rescore():
    data.verify_pins()
    qs = data.questions()
    qids = list(qs)
    sample, err_labels, bm25 = data.human_recall()
    judge = data.judge_found()
    correct = data.phi2_correct(qids)
    errors = [q for q in qids if not correct[q]]
    by_cat = {}
    for q in qids:
        c = by_cat.setdefault(qs[q]["category"], {"questions": 0, "phi2_errors": 0})
        c["questions"] += 1
        c["phi2_errors"] += int(not correct[q])
    on_sample = [q for q in sample]
    return {
        "R1_colbert_human_hits": [sum(sample.values()), len(sample)],
        "R2_bm25_human_hits": [sum(bm25.values()), len(bm25)],
        "R2_same_questions_as_R1": set(bm25) == set(sample),
        "R3_judge_found_top13": [sum(judge.values()), len(judge)],
        "R4_phi2_correct": [len(qids) - len(errors), len(qids)],
        "R5_errors_by_category": by_cat,
        "R6_sample_misses_hits": [len(sample) - sum(sample.values()), sum(sample.values())],
        "R6_error_set_misses_hits": [len(err_labels) - sum(err_labels.values()), sum(err_labels.values())],
        "judge_on_human_misses_found": [sum(judge[q] for q in on_sample if sample[q] == 0), sum(1 for q in on_sample if sample[q] == 0)],
        "judge_on_human_hits_found": [sum(judge[q] for q in on_sample if sample[q] == 1), sum(1 for q in on_sample if sample[q] == 1)],
        "phi2_errors_in_sample": [sum(1 for q in on_sample if not correct[q]), len(on_sample)],
    }


def main():
    result = rescore()
    with integrity.open_new(OUT, "x") as f:
        json.dump(result, f, indent=1)
        f.write("\n")
    json.dump(result, sys.stdout, indent=1)
    print()


if __name__ == "__main__":
    main()
