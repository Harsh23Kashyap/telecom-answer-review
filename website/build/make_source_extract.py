"""Write build/source-extract.json: the per-question inputs the site needs, cut from the released files.

Needs the private clone (private/upstream/data at the pinned commit). Run once; project_data.py reads the
extract, so the site builds without the clone. Kept: question text, options and answer (TeleQnA, MIT),
category, release tag, Phi-2's released outcome, ColBERT scores as numbers, human recall labels. No chunk
text is kept: the code repository carries no license.
"""
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(PKG, "src"))

from study import analysis, data  # noqa: E402

SOURCES = ["366qs.txt", "Retrieval Results.json", "errors_phi2.json", "brian_colbert_eval.json",
           "teddy_colbert_eval.json", "phi2_human_evaluations.json"]


def sha256(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def main():
    data.verify_pins()
    qs = data.questions()
    dev, ev = data.split(list(qs))
    chunks = data.chunks()
    phi2 = data.phi2_correct(list(qs))
    sample, errors, _ = data.human_recall()
    flag = dict(zip(ev, analysis.colbert_flag(ev, chunks, 42)))
    rows = {}
    for qid in ev:
        q = qs[qid]
        human = sample.get(qid, errors.get(qid))
        rows[qid] = {
            "question": data.strip_release(q["question"]),
            "options": [[n, t] for n, t in q["options"]],
            "answer": q["answer"],
            "features": data.features(q),
            "phi2_correct": bool(phi2[qid]),
            "colbert_top1": chunks[qid][0][1],
            "colbert_scores": [s for _, s in chunks[qid]],
            "colbert_low42": bool(flag[qid]),
            "human_recall": human,
        }
    out = {
        "note": "Cut from github.com/Alexgichamba/itu_qna_challenge at 8d45393 by build/make_source_extract.py",
        "sources": {name: sha256(os.path.join(data.UPSTREAM, name)) for name in SOURCES},
        "cohort": ev,
        "questions": rows,
    }
    with open(os.path.join(HERE, "source-extract.json"), "w") as f:
        json.dump(out, f, indent=1, sort_keys=True)
    print("wrote build/source-extract.json:", len(rows), "questions")


if __name__ == "__main__":
    main()
