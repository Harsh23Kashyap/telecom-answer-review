"""Write public/data.json from validated results only.

Fails if a validation record that is in force did not pass, if a result file changed after it was validated,
or if build/source-extract.json was cut from different released files than the ones the validation read.
"""
import hashlib
import json
import os

PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "public", "data.json")
RUNS = {"cite": "eval-cite-t0-a1", "forced": "eval-forced-t0-a1", "nocontext": "eval-nocontext-t0-a1"}
UPSTREAM_PREFIX = "private/upstream/data/"


def sha256(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def read(rel):
    with open(os.path.join(PKG, rel)) as f:
        return json.load(f)


def validations_in_force():
    results = os.path.join(PKG, "results")
    superseded = set()
    if os.path.exists(os.path.join(results, "validation-disposition.json")):
        superseded = {s["record"] for s in read("results/validation-disposition.json")["superseded"]}
    names = sorted(f for f in os.listdir(results) if f.endswith("-validation.json") and f not in superseded)
    # A partial (interim) record is replaced by the complete record of the same validator and amendment, so its
    # input hashes, taken while a run was still writing, are not asserted again.
    recs = {n: read(f"results/{n}") for n in names}
    full = {(r.get("validator"), r.get("amendment")) for r in recs.values() if not str(r.get("scope", "")).startswith("partial")}
    names = [n for n in names if not (str(recs[n].get("scope", "")).startswith("partial") and (recs[n].get("validator"), recs[n].get("amendment")) in full)]
    assert names, "no validation record in force"
    return names


def check_validations(extract):
    for name in validations_in_force():
        rec = read(f"results/{name}")
        assert rec["passed"] is True, f"{name} did not pass"
        for rel, digest in rec["inputs"].items():
            if rel.startswith(UPSTREAM_PREFIX):
                upstream_name = rel[len(UPSTREAM_PREFIX):]
                if upstream_name in extract["sources"]:
                    assert extract["sources"][upstream_name] == digest, f"source-extract.json was cut from a different {upstream_name}"
                if os.path.exists(os.path.join(PKG, rel)):
                    assert sha256(os.path.join(PKG, rel)) == digest, f"{rel} changed after {name}"
                continue
            assert sha256(os.path.join(PKG, rel)) == digest, f"{rel} changed after {name}"
    for rel in ("results/rerun.json", "results/rerun-amendment-4.json"):
        assert read(rel)["matched"] is True, f"{rel}: the rerun did not match"


def load_run(run_id):
    with open(os.path.join(PKG, "results", "runs", run_id, "decisions.jsonl")) as f:
        return {r["qid"]: r for r in map(json.loads, f)}


def a4_runs():
    return [load_run(run_id) for run_id in read("results/analysis/amendment-4.json")["primary"]["runs"]]


def questions(extract):
    runs = {arm: load_run(run_id) for arm, run_id in RUNS.items()}
    seeds = a4_runs()
    cohort = extract["cohort"]
    by_top1 = sorted(cohort, key=lambda q: (extract["questions"][q]["colbert_top1"], int(q.split()[1])))
    rank = {q: i + 1 for i, q in enumerate(by_top1)}
    rows = []
    for qid in cohort:
        src = extract["questions"][qid]
        cite, forced, noctx = runs["cite"][qid], runs["forced"][qid], runs["nocontext"][qid]
        rows.append({
            "qid": qid,
            "question": src["question"],
            "options": src["options"],
            "answer": src["answer"],
            "features": src["features"],
            "phi2_correct": src["phi2_correct"],
            "colbert_top1": src["colbert_top1"],
            "colbert_scores": src["colbert_scores"],
            "colbert_rank_low": rank[qid],
            "colbert_low42": src["colbert_low42"],
            "human_recall": src["human_recall"],
            "cite": {"status": cite["status"], "answer": cite.get("answer"), "chunk": cite.get("chunk"),
                     "chunk_mismatch": cite.get("chunk_mismatch"), "correct": cite.get("chosen_correct")},
            "forced": {"answer": forced.get("answer"), "correct": forced["chosen_correct"]},
            "nocontext": {"answer": noctx.get("answer"), "correct": noctx["chosen_correct"]},
            "a4_declined": sum(run[qid]["status"] != "answered" for run in seeds),
        })
    return rows


def decodes():
    """The 11 cite-arm decodes behind the forest plot: temperature 0, then seeds 1 to 10 at 0.7."""
    primary = read("results/analysis/primary.json")["primary"]
    a4 = read("results/analysis/amendment-4.json")
    rows = [{"label": "t = 0", "run": RUNS["cite"], "rr_agent": primary["rr_agent"], "rr_agent_ci95": primary["rr_agent_ci95"],
             "rr_colbert": primary["rr_colbert"], "declined": primary["declined"], "sealed_in": "PROTOCOL.md"}]
    for s in a4["secondary_10_seeds_at_t07"]["per_seed"]:
        seed = s["run"].split("-s")[1].split("-")[0]
        rows.append({"label": f"seed {seed}", "run": s["run"], "rr_agent": s["rr_agent"], "rr_agent_ci95": s["rr_agent_ci95"],
                     "rr_colbert": s["rr_colbert"], "declined": s["declined"],
                     "sealed_in": "AMENDMENT-4.md" if s["run"] in a4["primary"]["runs"] else "AMENDMENT-2.md"})
    for r in rows:
        r["meets_target"] = r["rr_agent_ci95"][0] > 1.0 and r["rr_agent"] >= 1.5
    return rows


def main():
    extract = json.load(open(os.path.join(HERE, "source-extract.json")))
    check_validations(extract)
    claims = read("claims.json")["claims"]
    primary = read("results/analysis/primary.json")
    data = {
        "schema": 1,
        "package_version": "1.0.0",
        "claims": [{k: c[k] for k in ("id", "text", "display_values")} for c in claims],
        "claim_labels": {c["id"]: c["label"] for c in claims},
        "runs": RUNS,
        "primary": primary["primary"],
        "verdict": primary["verdict"],
        "forced": primary["forced"],
        "nocontext": primary["nocontext"],
        "phi2": primary["phi2"],
        "cite_selective": primary["cite_selective"],
        "per_type": primary["per_type"],
        "baseline": read("results/baseline/rescore.json"),
        "rerun_matched": read("results/rerun.json")["matched"],
        "rerun_a4_matched": read("results/rerun-amendment-4.json")["matched"],
        "validations": validations_in_force(),
        "a4": {k: v for k, v in read("results/analysis/amendment-4.json")["primary"].items() if k != "per_seed"},
        "decodes": decodes(),
        "attribution": read("results/analysis/posthoc-fix-round-1.json")["attributable_fraction_retrieval"],
        "sources": extract["sources"],
        "questions": questions(extract),
    }
    every = sum(q["a4_declined"] == 8 for q in data["questions"])
    some = sum(q["a4_declined"] >= 1 for q in data["questions"])
    assert (every, some) == (data["a4"]["declined_by_every_seed"], data["a4"]["declined_by_at_least_one_seed"]), (every, some)
    met = [d["label"] for d in data["decodes"] if d["meets_target"]]
    assert len(met) == 4 and sum(d["meets_target"] for d in data["decodes"][3:]) == data["a4"]["seeds_meeting_target"], met
    body = json.dumps(data, sort_keys=True)
    data["data_sha256"] = hashlib.sha256(body.encode()).hexdigest()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as f:
        json.dump(data, f, sort_keys=True, separators=(",", ":"))
    print("wrote website/public/data.json:", len(data["questions"]), "questions,", len(data["claims"]), "claims")


if __name__ == "__main__":
    main()
