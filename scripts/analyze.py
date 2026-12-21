"""Compute the registered endpoints for one set of runs. Evaluation-cohort analyses check the seal first."""
import argparse
import json
import os
import sys

import _path  # noqa: F401
from prt import integrity
from study import analysis, data

RUNS = os.path.join(_path.PKG, "results", "runs")


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--cohort", choices=("dev", "eval"), required=True)
    p.add_argument("--cite", required=True)
    p.add_argument("--forced", required=True)
    p.add_argument("--nocontext", required=True)
    p.add_argument("--replicate", action="append", default=[], help="extra cite runs (other seeds)")
    p.add_argument("--out", required=True)
    a = p.parse_args(argv)
    if a.cohort == "eval":
        if not os.path.exists(os.path.join(_path.PKG, "results", "freeze.json")):
            sys.exit("refusing: no seal")
        problems = integrity.check_seal(_path.PKG)
        if problems:
            sys.exit("refusing: seal broken: " + "; ".join(problems))
    data.verify_pins()
    qs = data.questions()
    dev, ev = data.split(list(qs))
    qids = dev if a.cohort == "dev" else ev
    runs = {k: analysis.load_run(os.path.join(RUNS, getattr(a, k))) for k in ("cite", "forced", "nocontext")}
    for name, run in runs.items():
        if set(run) != set(qids):
            sys.exit(f"run {name} does not cover the {a.cohort} cohort exactly")
    phi2 = data.phi2_correct(list(qs))
    ch = data.chunks()
    prim = analysis.primary(runs["cite"], qids, phi2, ch)
    out = {
        "cohort": a.cohort, "runs": {k: getattr(a, k) for k in ("cite", "forced", "nocontext")}, "replicates": a.replicate,
        "primary": prim, "verdict": analysis.verdict(prim),
        "phi2": {"correct": sum(phi2[q] for q in qids), "n": len(qids)},
        "forced": analysis.accuracy(runs["forced"], qids), "nocontext": analysis.accuracy(runs["nocontext"], qids),
        "cite_coverage": 1 - prim["declined"] / len(qids),
        "cite_selective": analysis.accuracy(runs["cite"], [q for q in qids if not analysis.declined(runs["cite"][q])])
        if prim["declined"] < len(qids) else None,
        "forced_vs_nocontext_mcnemar": analysis.stats.mcnemar_exact(
            [bool(runs["forced"][q]["chosen_correct"]) for q in qids], [bool(runs["nocontext"][q]["chosen_correct"]) for q in qids]),
        "per_type": analysis.per_type(qs, qids, phi2, runs["cite"], runs["forced"]),
        "ppi_recall_all_366": analysis.ppi_recall(),
        "replicate_primary": {r: analysis.primary(analysis.load_run(os.path.join(RUNS, r)), qids, phi2, ch) for r in a.replicate},
    }
    with integrity.open_new(os.path.join(_path.PKG, "results", "analysis", a.out + ".json")) as f:
        json.dump(out, f, indent=1)
    print(json.dumps({k: out[k] for k in ("primary", "verdict", "phi2", "forced", "nocontext", "cite_coverage", "cite_selective",
                                          "forced_vs_nocontext_mcnemar")}, indent=1))


if __name__ == "__main__":
    main()
