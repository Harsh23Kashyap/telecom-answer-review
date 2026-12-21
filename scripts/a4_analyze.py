"""AMENDMENT-4 primary: per-seed agent minus ColBERT top-1 log risk ratio at matched coverage, over the 8 new seeds.

Each seed's ColBERT flag marks as many questions as that seed declined (the sealed analysis.colbert_flag rule).
The interval resamples questions and seeds together (10,000 draws, generator seed 287): one draw picks 326 question
indices and 8 seed indices with replacement and averages the per-seed differences on the drawn questions.
"""
import argparse
import json
import math
import os
import sys

import numpy as np

import _path  # noqa: F401
from prt import integrity
from study import analysis, data, stats

import a4_run

RUNS = os.path.join(_path.PKG, "results", "runs")
TIE = math.log(1.5)
EARLIER = ("eval-cite-t07-s1-a1", "eval-cite-t07-s2-a1")


def two_way(flags, ctrls, error, b=stats.B, seed=stats.BOOT_SEED):
    """flags, ctrls: seeds x questions booleans; error: questions. Returns draws of mean log RR diff and mean log RR."""
    flags, ctrls, error = np.asarray(flags, bool), np.asarray(ctrls, bool), np.asarray(error, bool)
    s, n = flags.shape
    rng = np.random.default_rng(seed)
    diff, lrr = np.empty(b), np.empty(b)
    for r in range(b):
        qi, si = rng.integers(0, n, n), rng.integers(0, s, s)
        e = error[qi]
        d, l = [], []
        for k in si:
            ra, rc = stats.risk_ratio(flags[k, qi], e), stats.risk_ratio(ctrls[k, qi], e)
            d.append(math.log(ra) - math.log(rc))
            l.append(math.log(ra))
        diff[r], lrr[r] = np.nanmean(d), np.nanmean(l)
    return diff, lrr


def decide(ci):
    lo, hi = ci
    if lo > 0:
        return "supported"
    if hi < 0:
        return "not supported"
    if lo > -TIE and hi < TIE:
        return "tie (interval inside log 0.67 to log 1.5)"
    return "inconclusive"


def summarise(run_ids, qids, phi2, ch, b=stats.B):
    error = [not phi2[q] for q in qids]
    per, flags, ctrls = [], [], []
    for rid in run_ids:
        run = analysis.load_run(os.path.join(RUNS, rid))
        if set(run) != set(qids):
            sys.exit(f"{rid} does not cover the cohort exactly")
        prim = analysis.primary(run, qids, phi2, ch)
        flags.append([analysis.declined(run[q]) for q in qids])
        ctrls.append(analysis.colbert_flag(qids, ch, prim["declined"]))
        lo = prim["rr_agent_ci95"][0]
        per.append({"run": rid, **prim, "verdict": analysis.verdict(prim),
                    "meets_target": bool(lo > 1.0 and prim["rr_agent"] >= 1.5),
                    "errors_flagged_agent": prim["table_agent"][0][0], "errors_flagged_colbert": prim["table_colbert"][0][0]})
    diff, lrr = two_way(flags, ctrls, error, b=b)
    point = float(np.mean([p["log_rr_diff"] for p in per]))
    ci = [float(np.nanpercentile(diff, 2.5)), float(np.nanpercentile(diff, 97.5))]
    lpoint = float(np.mean([math.log(p["rr_agent"]) for p in per]))
    lci = [float(np.nanpercentile(lrr, 2.5)), float(np.nanpercentile(lrr, 97.5))]
    fl = np.asarray(flags, bool)
    return {
        "runs": list(run_ids), "seeds": len(run_ids),
        "mean_log_rr_diff": point, "mean_log_rr_diff_ci95": ci, "decision": decide(ci),
        "ratio_of_rr_geometric": math.exp(point), "ratio_of_rr_ci95": [math.exp(c) for c in ci],
        "geometric_mean_rr_agent": math.exp(lpoint), "geometric_mean_rr_agent_ci95": [math.exp(c) for c in lci],
        "seeds_meeting_target": sum(p["meets_target"] for p in per),
        "seeds_with_15_or_more_declines": sum(p["declined"] >= 15 for p in per),
        "declined_per_seed": [p["declined"] for p in per],
        "declined_by_every_seed": int(np.sum(fl.all(axis=0))), "declined_by_at_least_one_seed": int(np.sum(fl.any(axis=0))),
        "per_seed": per,
    }


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--out", default="amendment-4")
    a = p.parse_args(argv)
    problems = a4_run.seal_problems()
    if problems:
        sys.exit("refusing: " + "; ".join(problems))
    data.verify_pins()
    qs = data.questions()
    _, qids = data.split(list(qs))
    phi2 = data.phi2_correct(list(qs))
    ch = data.chunks()
    new = [a4_run.run_id(s) for s in a4_run.SEEDS]
    missing = [r for r in new if not os.path.exists(os.path.join(RUNS, r, "done.json"))]
    if missing:
        sys.exit(f"not finished: {missing}")
    out = {"amendment": "AMENDMENT-4.md", "cohort_n": len(qids), "bootstrap": {"draws": stats.B, "seed": stats.BOOT_SEED,
           "unit": "question x seed"}, "primary": summarise(new, qids, phi2, ch)}
    out["secondary_10_seeds_at_t07"] = summarise(list(EARLIER) + new, qids, phi2, ch)
    with integrity.open_new(os.path.join(_path.PKG, "results", "analysis", a.out + ".json")) as f:
        json.dump(out, f, indent=1)
    pr = out["primary"]
    print(json.dumps({k: pr[k] for k in pr if k != "per_seed"}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
