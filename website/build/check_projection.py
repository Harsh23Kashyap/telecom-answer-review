"""Compare every field in dist/data.json back to claims.json, results/ and build/source-extract.json. Exit 1 on any difference."""
import hashlib
import json
import os
import sys

PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
HERE = os.path.dirname(os.path.abspath(__file__))
DIST = os.path.join(HERE, "..", "dist", "data.json")


def read(rel):
    with open(os.path.join(PKG, rel)) as f:
        return json.load(f)


def main():
    data = json.load(open(DIST))
    problems = []
    claims = {c["id"]: c for c in read("claims.json")["claims"]}
    if len(data["claims"]) != len(claims):
        problems.append("claim count differs from claims.json")
    for c in data["claims"]:
        src = claims.get(c["id"])
        if not src:
            problems.append(f"claim {c['id']} not in claims.json")
        elif src["text"] != c["text"] or src["display_values"] != c["display_values"]:
            problems.append(f"claim {c['id']} differs from claims.json")
    primary = read("results/analysis/primary.json")
    for key in ("primary", "verdict", "forced", "nocontext", "phi2", "cite_selective", "per_type"):
        if data[key] != primary[key]:
            problems.append(f"{key} differs from results/analysis/primary.json")
    if data["baseline"] != read("results/baseline/rescore.json"):
        problems.append("baseline differs from results/baseline/rescore.json")
    if data["rerun_matched"] is not True or read("results/rerun.json")["matched"] is not True:
        problems.append("rerun match flag differs")

    a4 = read("results/analysis/amendment-4.json")
    if data["a4"] != {k: v for k, v in a4["primary"].items() if k != "per_seed"}:
        problems.append("a4 differs from results/analysis/amendment-4.json")
    if data["attribution"] != read("results/analysis/posthoc-fix-round-1.json")["attributable_fraction_retrieval"]:
        problems.append("attribution differs from results/analysis/posthoc-fix-round-1.json")
    if data["rerun_a4_matched"] is not True or read("results/rerun-amendment-4.json")["matched"] is not True:
        problems.append("AMENDMENT-4 rerun match flag differs")
    per_seed = {s["run"]: s for s in a4["secondary_10_seeds_at_t07"]["per_seed"]}
    p0 = primary["primary"]
    for d in data["decodes"]:
        src = p0 if d["run"] == data["runs"]["cite"] else per_seed.get(d["run"])
        if not src or [d["rr_agent"], d["rr_agent_ci95"], d["rr_colbert"], d["declined"]] != [src["rr_agent"], src["rr_agent_ci95"], src["rr_colbert"], src["declined"]]:
            problems.append(f"decode {d['label']} differs from its analysis file")
        if d["run"] in per_seed and d["run"] in a4["primary"]["runs"] and d["meets_target"] != per_seed[d["run"]]["meets_target"]:
            problems.append(f"decode {d['label']}: meets_target differs")
    seed_runs = {}
    for run_id in a4["primary"]["runs"]:
        with open(os.path.join(PKG, "results", "runs", run_id, "decisions.jsonl")) as f:
            seed_runs[run_id] = {r["qid"]: r["status"] for r in map(json.loads, f)}

    extract = json.load(open(os.path.join(HERE, "source-extract.json")))
    runs = {}
    for arm, run_id in data["runs"].items():
        with open(os.path.join(PKG, "results", "runs", run_id, "decisions.jsonl")) as f:
            runs[arm] = {r["qid"]: r for r in map(json.loads, f)}
    if [q["qid"] for q in data["questions"]] != extract["cohort"]:
        problems.append("question order differs from the cohort")
    declined = wrong_declined = 0
    for q in data["questions"]:
        src = extract["questions"][q["qid"]]
        for key in ("question", "options", "answer", "features", "phi2_correct", "colbert_top1", "colbert_scores", "colbert_low42", "human_recall"):
            if q[key] != src[key]:
                problems.append(f"{q['qid']}: {key} differs from the extract")
        if q["a4_declined"] != sum(st[q["qid"]] != "answered" for st in seed_runs.values()):
            problems.append(f"{q['qid']}: a4_declined differs from the 8 seed runs")
        cite = runs["cite"][q["qid"]]
        if q["cite"]["status"] != cite["status"] or q["cite"]["answer"] != cite.get("answer") or q["cite"]["correct"] != cite.get("chosen_correct"):
            problems.append(f"{q['qid']}: cite decision differs")
        for arm in ("forced", "nocontext"):
            if q[arm]["answer"] != runs[arm][q["qid"]].get("answer") or q[arm]["correct"] != runs[arm][q["qid"]]["chosen_correct"]:
                problems.append(f"{q['qid']}: {arm} decision differs")
        if q["cite"]["status"] != "answered":
            declined += 1
            wrong_declined += not q["phi2_correct"]
    p = primary["primary"]
    if declined != p["declined"] or wrong_declined != p["table_agent"][0][0]:
        problems.append(f"recount from rows gives {wrong_declined} of {declined}, primary.json says {p['table_agent'][0][0]} of {p['declined']}")

    body = {k: v for k, v in data.items() if k != "data_sha256"}
    if hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest() != data["data_sha256"]:
        problems.append("data_sha256 does not match the file")
    for line in problems[:40]:
        print("FAIL", line)
    print("projection check", "FAIL" if problems else "PASS", f"({len(data['questions'])} questions, {len(data['claims'])} claims)")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
