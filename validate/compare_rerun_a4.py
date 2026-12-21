"""Compare the clean rerun of one AMENDMENT-4 seed with the sealed seed; write results/rerun-amendment-4.json.

Rule (PROTOCOL.md "Rerun tolerance", applied to the seed): the cite decision (declined or not, and the option)
agrees on at least 97% of the 326 questions, the RR point is within 10% relative, and the H1 and H2 verdicts are
unchanged. Imports no producer module; the first record results/rerun.json is not touched.
"""
import argparse
import json
import math
import os

import numpy as np

import validate_amendment4 as va
import validate_extension as ve

PKG = ve.PKG


def summary(rows, cohort, wrong, ret):
    by = {r["qid"]: r for r in rows}
    flag = np.array([by[q]["status"] != "answered" for q in cohort])
    m = int(flag.sum())
    ctrl = va.colbert_flag(ret, cohort, m)
    idx = np.random.default_rng(va.SEED).integers(0, 326, size=(va.B, 326))
    rb, cb = va.boot_rr(flag, wrong, idx), va.boot_rr(ctrl, wrong, idx)
    rr_ci = [float(np.percentile(rb, 2.5)), float(np.percentile(rb, 97.5))]
    dl = np.log(rb) - np.log(cb)
    d_ci = [float(np.percentile(dl, 2.5)), float(np.percentile(dl, 97.5))]
    ra, rc = ve.rr(ve.table_of(flag, wrong)), ve.rr(ve.table_of(ctrl, wrong))
    h1 = "H1 supported" if m >= 15 and rr_ci[0] > 1 else ("H1 tie" if 0.67 <= rr_ci[0] and rr_ci[1] <= 1.5 else "H1 inconclusive")
    h2 = "H2 supported" if d_ci[0] > 0 else "H2 not supported" if d_ci[1] < 0 else "H2 inconclusive"
    return {"declined": m, "table_agent": ve.table_of(flag, wrong), "rr_agent": ra, "rr_agent_ci95": rr_ci,
            "log_rr_diff": math.log(ra) - math.log(rc), "log_rr_diff_ci95": d_ci, "verdict": f"{h1}; {h2}"}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=3)
    ap.add_argument("--out", default=os.path.join(PKG, "results", "rerun-amendment-4.json"))
    a = ap.parse_args(argv)
    raw = {f: open(os.path.join(ve.DATA, f), "rb").read() for f in ("366qs.txt", "Retrieval Results.json", "errors_phi2.json")}
    pins = json.load(open(os.path.join(PKG, "environment", "inputs.json")))["files"]
    assert all(ve.sha_bytes(v) == pins[f] for f, v in raw.items()), "released inputs differ from their pins"
    qs, ret, errs = (json.loads(raw[f]) for f in ("366qs.txt", "Retrieval Results.json", "errors_phi2.json"))
    cohort, _ = ve.cohort_ids(qs)
    wrong = np.array([q in errs for q in cohort])
    ids = {"sealed": f"eval-cite-t07-s{a.seed}-a4", "rerun": f"eval-cite-t07-s{a.seed}-a4-rerun"}
    rows, inputs = {}, {}
    for k, rid in ids.items():
        p = os.path.join("results", "runs", rid, "decisions.jsonl")
        b = open(os.path.join(PKG, p), "rb").read()
        inputs[p] = ve.sha_bytes(b)
        rows[k] = [json.loads(x) for x in b.decode().splitlines() if x.strip()]
    differences, checks = [], []
    for k in ids:
        q = [r["qid"] for r in rows[k]]
        if sorted(q) != sorted(cohort):
            differences.append(f"{k}: does not cover the 326 cohort questions once each")
    if not differences:
        old, new = ({r["qid"]: r for r in rows[k]} for k in ("sealed", "rerun"))

        def dec(r):
            return ("declined", None) if r["status"] != "answered" else ("answered", r["answer"])

        diff = sorted((q for q in cohort if dec(old[q]) != dec(new[q])), key=ve.qnum)
        share = 1 - len(diff) / 326
        checks.append({"name": "cite decision agreement >= 97%", "ok": share >= 0.97, "detail": f"{326 - len(diff)} of 326"})
        s_old, s_new = summary(rows["sealed"], cohort, wrong, ret), summary(rows["rerun"], cohort, wrong, ret)
        rel = abs(s_new["rr_agent"] - s_old["rr_agent"]) / s_old["rr_agent"]
        checks.append({"name": "RR point within 10% relative", "ok": rel <= 0.10,
                       "detail": f"{s_old['rr_agent']:.4f} vs {s_new['rr_agent']:.4f} ({100 * rel:.1f}%)"})
        checks.append({"name": "H1 and H2 verdicts unchanged", "ok": s_old["verdict"] == s_new["verdict"],
                       "detail": f"{s_old['verdict']} vs {s_new['verdict']}"})
        same_status = sum(1 for q in cohort if old[q]["status"] == new[q]["status"])
        checks.append({"name": "exact status agreement (reported, not a tolerance item)", "ok": True,
                       "detail": f"{same_status} of 326"})
        differences += [c["name"] + ": " + c["detail"] for c in checks if not c["ok"]]
        side = {"sealed": s_old, "rerun": s_new, "differing_qids": diff}
    else:
        side = {}
    out = {"label": "clean rerun", "seed": a.seed, "amendment": "AMENDMENT-4.md",
           "environment": ("fresh venv private/a4-rerun-env/.venv built by uv sync --frozen --no-cache from "
                           "environment/uv.lock, deleted after this comparison; PYTHONDONTWRITEBYTECODE=1, UV_NO_CACHE=1, "
                           "PIP_NO_CACHE_DIR=1; same shared Ollama server (identity checked by the sealed runner), whose "
                           "prompt cache and 2-request batching cannot be turned off without restarting it, which this "
                           "package may not do; ran while the sealed chain was decoding"),
           "commands": ["zsh -f validate/rerun_a4_chain.sh 3 (scripts/a4_rerun.py = sealed a4_run.main with run id "
                        "suffix -rerun)", "validate/compare_rerun_a4.py --seed 3"],
           "compared": ["results/runs/<run>/decisions.jsonl: declined or not, and option, per qid",
                        "per-seed RR point, H1 and H2 verdicts (recomputed here from decisions)"],
           "excluded_fields": ["seconds", "elapsed", "prompt_tokens", "output_tokens", "attempt", "receipt",
                               "bootstrap intervals (reported side by side)"],
           "tolerances": {"cite_decision_agreement_min": 0.97, "rr_relative_max": 0.10, "verdicts": "unchanged"},
           "inputs": inputs, "checks": checks, "side_by_side": side,
           "matched": not differences, "differences": differences}
    with open(a.out, "x") as f:
        json.dump(out, f, indent=1)
    print(json.dumps({"matched": out["matched"], "checks": checks}, indent=1))


if __name__ == "__main__":
    main()
