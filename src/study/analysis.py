"""Endpoints computed from run decisions and the released Phi-2 outcomes."""
import json
import math
import os

import numpy as np

from . import data, stats

FEATURES = ("category", "release", "wh_word", "option_reference", "n_options")


def load_run(run_dir):
    with open(os.path.join(run_dir, "decisions.jsonl")) as f:
        return {r["qid"]: r for r in map(json.loads, f)}


def declined(rec):
    return rec["status"] != "answered"


def colbert_flag(qids, chunks, m):
    """Flag the m questions with the lowest ColBERT top-1 score; ties broken by mean top-13 score, then question number."""
    key = {q: (chunks[q][0][1], float(np.mean([s for _, s in chunks[q]])), int(q.split()[1])) for q in qids}
    low = set(sorted(qids, key=key.get)[:m])
    return [q in low for q in qids]


def primary(cite, qids, phi2_correct, chunks):
    flag = [declined(cite[q]) for q in qids]
    error = [not phi2_correct[q] for q in qids]
    m = int(sum(flag))
    ctrl = colbert_flag(qids, chunks, m)
    boot = stats.bootstrap_rr(flag, error, control=ctrl)
    rr, rr_ctrl = stats.risk_ratio(flag, error), stats.risk_ratio(ctrl, error)
    statuses = [cite[q]["status"] for q in qids]
    return {
        "n": len(qids), "declined": m,
        "declined_by_status": {s: statuses.count(s) for s in ("abstained", "unverified", "unparsed")},
        "table_agent": stats.table(flag, error), "rr_agent": rr, "rr_agent_ci95": boot["rr_ci95"],
        "fisher_p_agent": stats.fisher(flag, error),
        "table_colbert": stats.table(ctrl, error), "rr_colbert": rr_ctrl,
        "log_rr_diff": math.log(rr) - math.log(rr_ctrl), "log_rr_diff_ci95": boot["log_rr_diff_ci95"],
        "overlap_agent_colbert": int(sum(a and b for a, b in zip(flag, ctrl))),
    }


def verdict(p, min_declined=15, max_unparsed=0.05):
    unparsed = p["declined_by_status"]["unparsed"] / p["n"]
    if p["declined"] < min_declined or unparsed > max_unparsed:
        return "inconclusive"
    lo, hi = p["rr_agent_ci95"]
    if lo > 1.0:
        h1 = "supported"
    elif lo >= 0.67 and hi <= 1.5:
        h1 = "tie"
    else:
        h1 = "inconclusive"
    h2 = "supported" if p["log_rr_diff_ci95"][0] > 0 else ("not supported" if p["log_rr_diff_ci95"][1] < 0 else "inconclusive")
    return f"H1 {h1}; H2 {h2}"


def accuracy(run, qids):
    vals = [bool(run[q]["chosen_correct"]) for q in qids]
    k = int(sum(vals))
    return {"correct": k, "n": len(qids), "acc": k / len(qids), "wilson95": stats.wilson(k, len(qids))}


def holm(pvals):
    order = sorted(range(len(pvals)), key=lambda i: pvals[i])
    adj, running = [0.0] * len(pvals), 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (len(pvals) - rank) * pvals[i]))
        adj[i] = running
    return adj


def per_type(qs, qids, phi2_correct, cite, forced):
    rows = []
    for feat in FEATURES:
        levels = sorted({data.features(qs[q])[feat] for q in qids})
        for lvl in levels:
            sub = [q for q in qids if data.features(qs[q])[feat] == lvl]
            ph = [phi2_correct[q] for q in sub]
            fo = [bool(forced[q]["chosen_correct"]) for q in sub]
            answered = [q for q in sub if not declined(cite[q])]
            n10, n01, p = stats.mcnemar_exact(fo, ph)
            diff, ci = stats.bootstrap_mean_diff(fo, ph)
            rows.append({
                "feature": feat, "level": lvl, "n": len(sub), "phi2_acc": float(np.mean(ph)),
                "forced_acc": float(np.mean(fo)), "forced_minus_phi2": diff, "diff_ci95": ci,
                "forced_only": n10, "phi2_only": n01, "mcnemar_p": p,
                "cite_coverage": len(answered) / len(sub),
                "cite_selective_acc": (float(np.mean([cite[q]["correct"] for q in answered])) if answered else None),
                "phi2_acc_on_cite_answered": (float(np.mean([phi2_correct[q] for q in answered])) if answered else None),
                "phi2_acc_on_cite_declined": (float(np.mean([phi2_correct[q] for q in sub if declined(cite[q])]))
                                              if len(answered) < len(sub) else None),
            })
    for r, adj in zip(rows, holm([r["mcnemar_p"] for r in rows])):
        r["mcnemar_p_holm"] = adj
    return rows


def ppi_recall():
    sample, _, _ = data.human_recall()
    judge = data.judge_found()
    lab = sorted(sample)
    est, ci = stats.ppi_mean([judge[q] for q in sorted(judge)], [judge[q] for q in lab], [sample[q] for q in lab])
    human = sum(sample.values())
    return {"judge_only": sum(judge.values()) / len(judge), "human_only": human / len(sample),
            "human_only_wilson95": stats.wilson(human, len(sample)), "ppi": est, "ppi_ci95": ci,
            "judge_found_on_human_misses": [sum(judge[q] for q in lab if sample[q] == 0), sum(1 for q in lab if sample[q] == 0)]}
