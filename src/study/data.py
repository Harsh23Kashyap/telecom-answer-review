"""Loaders for the released files of github.com/Alexgichamba/itu_qna_challenge at a pinned commit.

The files are read in place from the private clone and checked against environment/inputs.json.
"""
import hashlib
import json
import os
import random
import re

PKG = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
UPSTREAM = os.environ.get("STUDY_UPSTREAM_DATA", os.path.join(PKG, "private", "upstream", "data"))
PINS = os.path.join(PKG, "environment", "inputs.json")
K = 13
DEV_SIZE = 40
SPLIT_SEED = 287

OPTION_REFERENCE = re.compile(r"(?i)\b(all of the above|none of the above|all the above|both option|neither option|options? \d (and|&) \d)")
RELEASE = re.compile(r"\[3GPP Release (\d+)\]")


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def verify_pins():
    with open(PINS) as f:
        pins = json.load(f)["files"]
    bad = [name for name, digest in pins.items() if _sha256(os.path.join(UPSTREAM, name)) != digest]
    if bad:
        raise RuntimeError(f"input files differ from environment/inputs.json: {bad}")


def _load(name):
    with open(os.path.join(UPSTREAM, name), encoding="utf-8") as f:
        return json.load(f)


def option_number(text):
    m = re.match(r"\s*option\s*(\d+)", text, re.I)
    return int(m.group(1)) if m else None


def questions():
    """qid -> question record with options as a list of (number, text)."""
    out = {}
    for qid, q in _load("366qs.txt").items():
        options = [(int(k.split()[1]), v) for k, v in q.items() if re.fullmatch(r"option \d+", k)]
        out[qid] = {
            "question": q["question"],
            "options": sorted(options),
            "answer": option_number(q["answer"]),
            "category": q["category"],
        }
    return out


def chunks(k=K):
    """qid -> list of (text, colbert_score) for the top k chunks in data/Retrieval Results.json."""
    data = _load("Retrieval Results.json")
    out = {}
    for qid, rec in data.items():
        ranked = sorted(rec["retrieved_chunks"], key=lambda c: c["rank"])[:k]
        out[qid] = [(c["doc_text"], float(c["score"])) for c in ranked]
    return out


def phi2_correct(qids):
    """The released errors file lists every wrong Phi-2 answer; every other public question was answered correctly."""
    errors = set(_load("errors_phi2.json"))
    missing = errors - set(qids)
    if missing:
        raise RuntimeError(f"error ids not among the questions: {sorted(missing)[:5]}")
    return {qid: qid not in errors for qid in qids}


def human_recall():
    """Human binary recall at k = 13: the 122-question sample, and the 74 Phi-2 errors labelled separately."""
    sample = {}
    for name in ("brian_colbert_eval.json", "teddy_colbert_eval.json"):
        for qid, rec in _load(name).items():
            sample[qid] = int(rec["binary_recall"])
    errors = {qid: int(rec["humaneval_retrieval"]["document_recall"]) for qid, rec in _load("phi2_human_evaluations.json").items()}
    bm25 = {qid: int(rec["binary_recall"]) for qid, rec in _load("alex_bm25_eval.json").items()}
    return sample, errors, bm25


def judge_found(k=K):
    """qid -> 1 if the GPT-4o-mini judge marked any of the top k chunks relevant."""
    out = {}
    for qid, rec in _load("gpt-4o-question-topk-analysis.json").items():
        top = [c for c in rec["retrieved_chunks"] if int(c["rank"]) <= k]
        out[qid] = int(any(str(c["relevance"]).strip() == "1" for c in top))
    return out


def features(q):
    m = RELEASE.search(q["question"])
    release = m.group(1) if m else "none"
    first = re.match(r"\s*(\w+)", RELEASE.sub("", q["question"]))
    wh = first.group(1).lower() if first else ""
    return {
        "category": q["category"],
        "release": release if release in ("17", "18") else "other",
        "wh_word": wh if wh in ("what", "which") else "other",
        "option_reference": "yes" if any(OPTION_REFERENCE.search(t) for _, t in q["options"]) else "no",
        "n_options": "5" if len(q["options"]) == 5 else "fewer than 5",
    }


def split(qids):
    """Fixed development slice of 40 questions; the other 326 form the evaluation cohort."""
    ordered = sorted(qids, key=lambda s: int(s.split()[1]))
    dev = sorted(random.Random(SPLIT_SEED).sample(ordered, DEV_SIZE), key=lambda s: int(s.split()[1]))
    dev_set = set(dev)
    return dev, [q for q in ordered if q not in dev_set]


def strip_release(text):
    return RELEASE.sub("", text).strip()
