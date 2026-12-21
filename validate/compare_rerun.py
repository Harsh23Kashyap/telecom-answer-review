"""Compare the clean rerun with the sealed runs by PROTOCOL.md "Rerun tolerance"; write results/rerun.json.

Reads only run outputs (decisions.jsonl) and the two analysis files. Imports no producer module.
Registered rule (run 4 against run 1): the cite decision (declined or not, and the chosen option) agrees on
at least 97% of the 326 questions, the RR point estimate is within 10% relative, and the H1 and H2 verdicts
are unchanged. The protocol registers no rerun rule for the forced and nocontext arms; this stage applies the
same 97% per-question agreement to their chosen option and reports it as an added check.
"""
import argparse
import hashlib
import json
import os
import sys

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORIG = {"cite": "eval-cite-t0-a1", "forced": "eval-forced-t0-a1", "nocontext": "eval-nocontext-t0-a1"}
NEW = {arm: rid.replace("-t0-a1", "-t0-rerun-a1") for arm, rid in ORIG.items()}
N_EXPECTED = 326
MIN_AGREE = 0.97
RR_REL_TOL = 0.10


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def rows(run_id):
    path = os.path.join(PKG, "results", "runs", run_id, "decisions.jsonl")
    with open(path) as f:
        out = [json.loads(line) for line in f if line.strip()]
    return {r["qid"]: r for r in out}, path


def decision(r, arm):
    if arm == "cite":
        declined = r["status"] != "answered"
        return ("declined", None) if declined else ("answered", r.get("answer"))
    return (r["status"], r.get("answer"))


def verdicts(text):
    return {"H1": text.split(";")[0].strip(), "H2": text.split(";")[1].strip()}


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--chain-exit", type=int, default=0)
    p.add_argument("--out", default=os.path.join(PKG, "results", "rerun.json"))
    a = p.parse_args(argv)
    if a.chain_exit != 0:
        sys.exit(f"rerun chain exited {a.chain_exit}; no rerun record written")
    inputs, checks, differences = {}, [], []
    agreement = {}
    for arm in ORIG:
        old, po = rows(ORIG[arm])
        new, pn = rows(NEW[arm])
        inputs[os.path.relpath(po, PKG)] = sha(po)
        inputs[os.path.relpath(pn, PKG)] = sha(pn)
        if set(old) != set(new) or len(new) != N_EXPECTED:
            differences.append(f"{arm}: question sets differ or n != {N_EXPECTED} ({len(old)} vs {len(new)})")
            agreement[arm] = None
            continue
        diff = sorted(q for q in old if decision(old[q], arm) != decision(new[q], arm))
        share = 1 - len(diff) / len(old)
        agreement[arm] = {"agree": len(old) - len(diff), "n": len(old), "share": share, "differing_qids": diff}
        ok = share >= MIN_AGREE
        checks.append({"name": f"{arm} per-question decision agreement >= 97%", "ok": ok,
                       "registered": arm == "cite", "detail": f"{len(old) - len(diff)} of {len(old)}"})
        if not ok:
            differences.append(f"{arm}: {len(diff)} of {len(old)} decisions differ")
    pa = os.path.join(PKG, "results", "analysis", "primary.json")
    ra = os.path.join(PKG, "results", "analysis", "rerun.json")
    prim, rer = json.load(open(pa)), json.load(open(ra))
    inputs["results/analysis/primary.json"], inputs["results/analysis/rerun.json"] = sha(pa), sha(ra)
    rr0, rr1 = prim["primary"]["rr_agent"], rer["primary"]["rr_agent"]
    rel = abs(rr1 - rr0) / rr0
    checks.append({"name": "RR point within 10% relative", "ok": rel <= RR_REL_TOL, "registered": True,
                   "detail": f"{rr0:.4f} vs {rr1:.4f} ({100 * rel:.1f}%)"})
    if rel > RR_REL_TOL:
        differences.append(f"RR {rr0:.4f} vs {rr1:.4f}, {100 * rel:.1f}% relative")
    v0, v1 = verdicts(prim["verdict"]), verdicts(rer["verdict"])
    for h in ("H1", "H2"):
        checks.append({"name": f"{h} verdict unchanged", "ok": v0[h] == v1[h], "registered": True,
                       "detail": f"{v0[h]} / {v1[h]}"})
        if v0[h] != v1[h]:
            differences.append(f"{h}: {v0[h]} vs {v1[h]}")
    side = {k: {"sealed": prim["primary"].get(k), "rerun": rer["primary"].get(k)}
            for k in ("declined", "declined_by_status", "table_agent", "rr_agent", "rr_agent_ci95",
                      "table_colbert", "log_rr_diff_ci95", "overlap_agent_colbert")}
    for k in ("forced", "nocontext", "cite_selective", "cite_coverage", "forced_vs_nocontext_mcnemar"):
        side[k] = {"sealed": prim.get(k), "rerun": rer.get(k)}
    rec = {
        "label": "clean rerun",
        "environment": ("fresh venv private/rerun-env/.venv built by uv sync --frozen --no-cache from environment/uv.lock; "
                        "PYTHONDONTWRITEBYTECODE=1, UV_NO_CACHE=1, PIP_NO_CACHE_DIR=1; same shared Ollama 0.32.1 server "
                        "(pinned manifest checked by the runner); the server's own prompt cache could not be turned off "
                        "because studies may not restart the shared server"),
        "commands": ["zsh -f validate/rerun_chain.sh (see the file; arms via scripts/run_arm_a1.py with run ids "
                     + ", ".join(NEW.values()) + "; scripts/analyze.py --out rerun)"],
        "compared": ["results/runs/<arm>/decisions.jsonl: status and answer per qid",
                     "results/analysis/*.json: primary.rr_agent", "results/analysis/*.json: verdict (H1, H2)"],
        "excluded_fields": ["seconds", "elapsed", "prompt_tokens", "output_tokens", "started", "finished",
                            "bootstrap intervals (reported side by side, not a tolerance item)"],
        "tolerances": {"cite_decision_agreement_min": MIN_AGREE, "rr_relative_max": RR_REL_TOL,
                       "verdicts": "unchanged", "forced_and_nocontext_agreement_min (added, not registered)": MIN_AGREE},
        "inputs": inputs,
        "checks": checks,
        "agreement": agreement,
        "side_by_side": side,
        "matched": not differences and all(c["ok"] for c in checks),
        "differences": differences,
    }
    with open(a.out, "x") as f:
        json.dump(rec, f, indent=1)
    print(json.dumps({"matched": rec["matched"], "differences": differences}))


if __name__ == "__main__":
    main()
