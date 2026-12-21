"""Fix round 1, no model calls: post hoc checks asked for by the 10 December review. Every item here is non-blind.

Writes results/analysis/posthoc-fix-round-1.json. Reads the sealed t = 0 runs, the two t = 0.7 replicates, the
validation record and the released files; changes none of them.
"""
import collections
import json
import math
import os

import numpy as np

import _path  # noqa: F401
from prt import integrity
from study import analysis, data, stats

RUNS = os.path.join(_path.PKG, "results", "runs")
B, SEED = stats.B, stats.BOOT_SEED


def pct(x):
    return [float(np.nanpercentile(x, 2.5)), float(np.nanpercentile(x, 97.5))]


def forced_vs_phi2(forced, qids, phi2):
    fo = [bool(forced[q]["chosen_correct"]) for q in qids]
    ph = [phi2[q] for q in qids]
    both = sum(a and b for a, b in zip(fo, ph))
    neither = sum((not a) and (not b) for a, b in zip(fo, ph))
    n10, n01, p = stats.mcnemar_exact(fo, ph)
    diff, ci = stats.bootstrap_mean_diff(fo, ph)
    # AMENDMENT-3 text-as-written reading: the list answer on question 8901 is not a choice
    fo_text = [False if q == "question 8901" else v for q, v in zip(qids, fo)]
    t10, t01, tp = stats.mcnemar_exact(fo_text, ph)
    return {"table": {"both_right": both, "forced_only": n10, "phi2_only": n01, "both_wrong": neither},
            "forced_right": sum(fo), "phi2_right": sum(ph), "n": len(qids), "mcnemar_exact_p": p,
            "forced_minus_phi2": diff, "forced_minus_phi2_ci95": ci,
            "text_as_written": {"forced_right": sum(fo_text), "forced_only": t10, "phi2_only": t01, "mcnemar_exact_p": tp}}


def validator_count():
    rec = json.load(open(os.path.join(_path.PKG, "results", "amendment-3-validation.json")))
    rows = [c for c in rec["checks"] if "re-derived from all receipts" in c["name"]]
    differ = sum(int(c["detail"].split(" of ")[0]) for c in rows)
    total = sum(int(c["detail"].split(" of ")[1].split()[0]) for c in rows)
    return {"record": "results/amendment-3-validation.json", "rule": rec["rule"], "decisions_rederived": total,
            "equal_to_decisions_jsonl": total - differ, "arms": [c["name"].split(":")[0] for c in rows]}


def retrieval_fields(qids, ch, cite, phi2):
    raw = json.load(open(os.path.join(data.UPSTREAM, "Retrieval Results.json")))
    fields = sorted({k for r in raw.values() for c in r["retrieved_chunks"] for k in c})
    # proxy clusters: questions whose top-1 chunk text is identical
    top = {q: ch[q][0][0] for q in qids}
    groups = collections.defaultdict(list)
    for q in qids:
        groups[top[q]].append(q)
    cl = list(groups.values())
    flag = {q: analysis.declined(cite[q]) for q in qids}
    rng = np.random.default_rng(SEED)
    rr = []
    for _ in range(B):
        pick = [cl[i] for i in rng.integers(0, len(cl), len(cl))]
        qs = [q for g in pick for q in g]
        rr.append(stats.risk_ratio([flag[q] for q in qs], [not phi2[q] for q in qs]))
    sizes = collections.Counter(len(g) for g in cl)
    return {"chunk_fields": fields, "document_field_present": any("doc" in f and f != "doc_text" for f in fields),
            "proxy": "clusters of questions sharing an identical top-1 chunk text",
            "clusters": len(cl), "cluster_size_counts": {str(k): v for k, v in sorted(sizes.items())},
            "rr_cluster_bootstrap_ci95": pct(rr)}


def shared_declines(runs, qids):
    flags = np.array([[analysis.declined(runs[r][q]) for q in qids] for r in runs], bool)
    k = flags.sum(axis=0)
    return {"runs": list(runs), "declined_per_run": flags.sum(axis=1).tolist(),
            "declined_by_all": int(np.sum(k == len(runs))), "declined_by_exactly": {str(i): int(np.sum(k == i)) for i in range(len(runs) + 1)},
            "pairwise_overlap": {f"{a} & {b}": int(np.sum(flags[i] & flags[j])) for i, a in enumerate(runs) for j, b in enumerate(runs) if i < j}}


def ppi_poststratified(qids_all, phi2):
    sample, errors, _ = data.human_recall()
    judge = data.judge_found()
    err = {q: not phi2[q] for q in qids_all}
    strata = {h: [q for q in qids_all if err[q] == h] for h in (True, False)}
    w = {h: len(strata[h]) / len(qids_all) for h in strata}

    def est(pop):
        out, parts = 0.0, {}
        for h, members in pop.items():
            f = np.mean([judge[q] for q in members])
            lab = [q for q in members if q in sample]
            r = np.mean([sample[q] - judge[q] for q in lab]) if lab else 0.0
            parts[h] = (f + r, len(lab))
            out += w[h] * (f + r)
        return out, parts

    point, parts = est(strata)
    rng = np.random.default_rng(SEED)
    draws = []
    for _ in range(B):
        # resample each stratum's 366-question population; labelled members come along, so the 122 stay inside it
        pop = {h: [m[i] for i in rng.integers(0, len(m), len(m))] for h, m in strata.items()}
        draws.append(est(pop)[0])
    # census of the error stratum (all 74 errors carry a human label) plus PPI on the correct stratum
    rec_err = np.mean([errors[q] for q in strata[True]])
    cen_draws = []
    for _ in range(B):
        e = [strata[True][i] for i in rng.integers(0, len(strata[True]), len(strata[True]))]
        c = [strata[False][i] for i in rng.integers(0, len(strata[False]), len(strata[False]))]
        lab = [q for q in c if q in sample]
        cen_draws.append(w[True] * np.mean([errors[q] for q in e]) +
                         w[False] * (np.mean([judge[q] for q in c]) + np.mean([sample[q] - judge[q] for q in lab])))
    cen = w[True] * rec_err + w[False] * parts[False][0]
    conflicts = sorted(q for q in errors if q in sample and errors[q] != sample[q])
    return {"weights": {"phi2_error": w[True], "phi2_correct": w[False]},
            "stratum_estimates": {"phi2_error": {"ppi": parts[True][0], "labelled": parts[True][1]},
                                  "phi2_correct": {"ppi": parts[False][0], "labelled": parts[False][1]}},
            "poststratified_ppi": float(point), "poststratified_ppi_ci95": pct(draws),
            "error_stratum_census_recall": float(rec_err), "census_plus_ppi": float(cen), "census_plus_ppi_ci95": pct(cen_draws),
            "label_conflicts_sample_vs_error_file": len(conflicts),
            "interval_method": "stratified bootstrap of the 366, labelled questions carried inside their stratum"}


def attributable_fraction(qids_all, phi2):
    sample, errors, _ = data.human_recall()
    err_q = [q for q in qids_all if not phi2[q]]
    cor_q = [q for q in sample if phi2[q]]
    pe = len(err_q) / len(qids_all)

    def af(miss_err, miss_cor):
        pme, pmc = np.mean(miss_err), np.mean(miss_cor)
        p_err_miss = pme * pe / (pme * pe + pmc * (1 - pe))
        p_err_hit = (1 - pme) * pe / ((1 - pme) * pe + (1 - pmc) * (1 - pe))
        rr = p_err_miss / p_err_hit
        return pme * (1 - 1 / rr), pme, pmc, rr, p_err_miss, p_err_hit

    me = np.array([1 - errors[q] for q in err_q], float)
    mc = np.array([1 - sample[q] for q in cor_q], float)
    point = af(me, mc)
    rng = np.random.default_rng(SEED)
    draws = np.array([af(me[rng.integers(0, len(me), len(me))], mc[rng.integers(0, len(mc), len(mc))])[0] for _ in range(B)])
    # the same quantity from the 122-question sample alone (no error-file labels)
    s_err = [q for q in sample if not phi2[q]]
    ms = np.array([1 - sample[q] for q in s_err], float)
    alt = af(ms, mc)
    alt_draws = np.array([af(ms[rng.integers(0, len(ms), len(ms))], mc[rng.integers(0, len(mc), len(mc))])[0] for _ in range(B)])
    cross = collections.Counter((sample[q], errors[q]) for q in s_err)
    return {"definition": "P(miss | error) x (1 - 1/RR_miss), RR_miss = P(error | miss) / P(error | hit)",
            "af": float(point[0]), "af_ci95": pct(draws), "share_of_errors_with_miss": float(point[1]),
            "miss_rate_among_correct": float(point[2]), "rr_miss": float(point[3]),
            "p_error_given_miss": float(point[4]), "p_error_given_hit": float(point[5]),
            "errors_labelled": len(me), "errors_with_miss": int(me.sum()), "correct_labelled": len(mc), "correct_with_miss": int(mc.sum()),
            "share_of_draws_below_half": float(np.mean(draws < 0.5)),
            "sample_only_af": float(alt[0]), "sample_only_af_ci95": pct(alt_draws), "sample_only_errors": len(s_err),
            "sample_only_errors_with_miss": int(ms.sum()),
            "sample_errors_label_crosstab": {f"sample {a} / error file {b}": v for (a, b), v in sorted(cross.items())},
            "note": "non-blind, post hoc; causal reading assumes a fixed miss would err at the hit rate"}


def within_model(cite, forced, qids):
    flag = [analysis.declined(cite[q]) for q in qids]
    err = [not forced[q]["chosen_correct"] for q in qids]
    boot = stats.bootstrap_rr(flag, err)
    return {"outcome": "same model's forced-arm error", "table": stats.table(flag, err), "rr": stats.risk_ratio(flag, err),
            "rr_ci95": boot["rr_ci95"], "fisher_p": stats.fisher(flag, err)}


def discrepant_errors(cite, qids, phi2):
    flag = [analysis.declined(cite[q]) for q in qids]
    err = [not phi2[q] for q in qids]
    out = {}
    for name, where in (("both_in_declined", True), ("both_in_answered", False)):
        e = list(err)
        moved = [i for i, (f, x) in enumerate(zip(flag, e)) if f == where and x][:2]
        for i in moved:
            e[i] = False
        out[name] = {"table": stats.table(flag, e), "rr": stats.risk_ratio(flag, e), "rr_ci95": stats.bootstrap_rr(flag, e)["rr_ci95"]}
    return {"note": "Table IV's 80.3% implies 72 errors, the file lists 74; two file errors treated as correct", **out}


def main():
    data.verify_pins()
    qs = data.questions()
    _, qids = data.split(list(qs))
    phi2 = data.phi2_correct(list(qs))
    ch = data.chunks()
    load = lambda r: analysis.load_run(os.path.join(RUNS, r))
    cite, forced = load("eval-cite-t0-a1"), load("eval-forced-t0-a1")
    reps = {r: load(r) for r in ("eval-cite-t0-a1", "eval-cite-t07-s1-a1", "eval-cite-t07-s2-a1")}
    levels = sum(len({data.features(qs[q])[f] for q in qids}) for f in analysis.FEATURES)
    out = {
        "label": "post hoc, non-blind (fix round 1, 16 December)",
        "forced_vs_phi2_overall": forced_vs_phi2(forced, qids, phi2),
        "validator_rederivation": validator_count(),
        "retrieval_file_and_cluster_proxy": retrieval_fields(qids, ch, cite, phi2),
        "shared_declines": shared_declines(reps, qids),
        "ppi_recall_poststratified": ppi_poststratified(list(qs), phi2),
        "attributable_fraction_retrieval": attributable_fraction(list(qs), phi2),
        "within_model_endpoint_t0": within_model(cite, forced, qids),
        "discrepant_error_placements": discrepant_errors(cite, qids, phi2),
        "holm_type_levels_used": levels,
    }
    with integrity.open_new(os.path.join(_path.PKG, "results", "analysis", "posthoc-fix-round-1.json")) as f:
        json.dump(out, f, indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
