"""Discriminating-power check on the development slice, before the seal.

1. Does the local stand-in show the paper's ordering (context beats options only)?
2. Can the primary endpoint be resolved on 326 evaluation questions at the decline rate seen on the slice?
Power uses the Katz log interval as a fast stand-in for the registered bootstrap.
"""
import argparse
import json
import math
import os

import numpy as np

import _path  # noqa: F401
from prt import integrity
from study import analysis, data, stats

RUNS = os.path.join(_path.PKG, "results", "runs")
N_EVAL = 326


def katz_lower(table):
    (a, b), (c, d) = table
    if min(a, b, c, d) == 0:
        a, b, c, d = a + 0.5, b + 0.5, c + 0.5, d + 0.5
    rr = (a / (a + b)) / (c / (c + d))
    se = math.sqrt(1 / a - 1 / (a + b) + 1 / c - 1 / (c + d))
    return math.exp(math.log(rr) - 1.959964 * se)


def power(decline_rate, base_error, rr, n=N_EVAL, reps=4000, seed=287):
    rng = np.random.default_rng(seed)
    p_ans = base_error / (decline_rate * rr + 1 - decline_rate)
    p_dec = min(1.0, rr * p_ans)
    hits = 0
    for _ in range(reps):
        flag = rng.random(n) < decline_rate
        err = np.where(flag, rng.random(n) < p_dec, rng.random(n) < p_ans)
        if flag.sum() >= 15 and katz_lower(stats.table(flag, err)) > 1.0:
            hits += 1
    return hits / reps


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--cite", required=True)
    p.add_argument("--forced", help="omit if the forced slice run is not available; the cite arm's chosen option is used for the ordering check")
    p.add_argument("--nocontext", required=True)
    p.add_argument("--out", required=True)
    a = p.parse_args(argv)
    qs = data.questions()
    dev, _ = data.split(list(qs))
    runs = {k: analysis.load_run(os.path.join(RUNS, getattr(a, k))) for k in ("cite", "forced", "nocontext") if getattr(a, k)}
    phi2 = data.phi2_correct(list(qs))
    context_arm = "forced" if "forced" in runs else "cite"
    fo = [bool(runs[context_arm][q]["chosen_correct"]) for q in dev]
    nc = [bool(runs["nocontext"][q]["chosen_correct"]) for q in dev]
    statuses = [runs["cite"][q]["status"] for q in dev]
    dec = sum(s != "answered" for s in statuses)
    base_error = 1 - sum(phi2.values()) / len(phi2)
    rate = dec / len(dev)
    lo, hi = stats.wilson(dec, len(dev))
    grid = {}
    for d in sorted({round(lo, 3), round(rate, 3), round(hi, 3)}):
        grid[str(d)] = {str(rr): power(max(d, 1e-3), base_error, rr) for rr in (1.5, 2.0, 2.5, 3.0)}
    out = {
        "n_dev": len(dev),
        "context_arm_for_ordering": context_arm,
        "context": analysis.accuracy(runs[context_arm], dev), "nocontext": analysis.accuracy(runs["nocontext"], dev),
        "context_vs_nocontext_mcnemar": stats.mcnemar_exact(fo, nc),
        "cite_status_counts": {s: statuses.count(s) for s in ("answered", "abstained", "unverified", "unparsed")},
        "cite_decline_rate": rate, "cite_decline_rate_wilson95": [lo, hi],
        "cite_selective": analysis.accuracy(runs["cite"], [q for q in dev if statuses[dev.index(q)] == "answered"]),
        "phi2_dev": {"correct": sum(phi2[q] for q in dev), "n": len(dev)},
        "dev_table_declined_vs_phi2_error": stats.table([s != "answered" for s in statuses], [not phi2[q] for q in dev]),
        "phi2_base_error_all_366": base_error,
        "expected_declined_at_326": rate * N_EVAL,
        "power_katz_lower_gt_1": grid,
        "seconds_per_question": {k: float(np.median([r["seconds"] for r in runs[k].values()])) for k in runs},
    }
    with integrity.open_new(os.path.join(_path.PKG, "results", "dev", a.out + ".json")) as f:
        json.dump(out, f, indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
