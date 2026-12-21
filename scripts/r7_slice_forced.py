"""Fix round 1: the BASELINE_FIDELITY R7 sanity band, from the slice forced run that was missing at the seal (post hoc)."""
import json
import os

import _path  # noqa: F401
from prt import integrity
from study import analysis, data, stats

RUNS = os.path.join(_path.PKG, "results", "runs")


def main():
    qs = data.questions()
    dev, _ = data.split(list(qs))
    f = analysis.load_run(os.path.join(RUNS, "dev-forced-t0-a1"))
    n = analysis.load_run(os.path.join(RUNS, "dev-nocontext-t0"))
    assert set(f) == set(dev) and set(n) == set(dev)
    fo = [bool(f[q]["chosen_correct"]) for q in dev]
    no = [bool(n[q]["chosen_correct"]) for q in dev]
    st = [f[q]["status"] for q in dev]
    out = {"label": "post hoc fill of BASELINE_FIDELITY R7 (fix round 1); slice only, not in any endpoint",
           "forced_run": "dev-forced-t0-a1", "nocontext_run": "dev-nocontext-t0", "n": len(dev),
           "forced_right": sum(fo), "forced_wilson95": stats.wilson(sum(fo), len(dev)), "nocontext_right": sum(no),
           "gain_points": 100 * (sum(fo) - sum(no)) / len(dev), "mcnemar_forced_vs_nocontext": stats.mcnemar_exact(fo, no),
           "band_60_to_95_met": 0.60 <= sum(fo) / len(dev) <= 0.95, "gain_positive": sum(fo) > sum(no),
           "statuses": {s: st.count(s) for s in sorted(set(st))}}
    with integrity.open_new(os.path.join(_path.PKG, "results", "analysis", "r7-slice-forced.json")) as fh:
        json.dump(out, fh, indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
