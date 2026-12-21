"""Second implementation for AMENDMENT-4: every decision of every t = 0.7 cite-arm seed, the per-seed and pooled
endpoints, and the attributable-fraction test.

Written from AMENDMENT-4.md, PROTOCOL.md, AMENDMENT-3.md and the raw outputs. It imports nothing from src/ or
scripts/; the parsing and counting helpers come from validate/validate_extension.py (the earlier second
implementation), run under the AMENDMENT-3 reading of the parser. Seeds that are still running are checked on the
decisions written so far; the 8-seed primary is recomputed only when all 8 new seeds are done.

Run: python validate/validate_amendment4.py --out results/<new name>-validation.json
"""
import argparse
import copy
import gzip
import json
import math
import os

import numpy as np

import validate_extension as ve

ve.RULE = "amendment-3"
PKG = ve.PKG
DATA = ve.DATA
NEW_SEEDS = tuple(range(3, 11))
OLD_SEEDS = (1, 2)
TEMPERATURE = 0.7
B, SEED = 10_000, 287
TIE = (math.log(0.67), math.log(1.5))
BOOT_TOL = 0.15   # absolute, on bootstrap bounds of RR and log RR (different random streams)
AF_TOL = 0.03     # absolute, on the attributable-fraction interval
HASHED = ve.HASHED + ["phi2_human_evaluations.json"]


def run_id(seed):
    return f"eval-cite-t07-s{seed}-a4" if seed in NEW_SEEDS else f"eval-cite-t07-s{seed}-a1"


def load():
    d = {"raw": {}, "runs": {}, "progress": {}, "meta": {}, "done": {}, "receipts": {}, "payloads": {}}
    for f in HASHED:
        with open(os.path.join(DATA, f), "rb") as fh:
            d["raw"][f] = fh.read()
    d["pins"] = json.load(open(os.path.join(PKG, "environment", "inputs.json")))["files"]
    for s in OLD_SEEDS + NEW_SEEDS:
        rid = run_id(s)
        pub, priv = os.path.join(PKG, "results", "runs", rid), os.path.join(PKG, "private", "runs", rid)
        if not os.path.exists(os.path.join(pub, "decisions.jsonl")):
            continue
        rows = [json.loads(x) for x in open(os.path.join(pub, "decisions.jsonl")) if x.strip()]
        d["runs"][s] = rows
        d["progress"][s] = [json.loads(x) for x in open(os.path.join(pub, "progress.jsonl")) if x.strip()]
        d["meta"][s] = json.load(open(os.path.join(pub, "meta.json")))
        d["done"][s] = os.path.exists(os.path.join(pub, "done.json"))
        rec, pay = {}, {}
        for r in rows:
            fn = r.get("receipt") or r["qid"].replace(" ", "_") + ".json.gz"
            rp = os.path.join(priv, "receipts", fn)
            pp = os.path.join(priv, "payloads", fn[:-len(".gz")])
            if os.path.exists(rp):
                rec[r["qid"]] = json.load(gzip.open(rp))
            if os.path.exists(pp):
                with open(pp, "rb") as fh:
                    pay[r["qid"]] = fh.read()
        d["receipts"][s], d["payloads"][s] = rec, pay
    rp = os.path.join(PKG, "results", "analysis", "replicates.json")
    d["replicates"] = json.load(open(rp))["replicate_primary"]
    d["posthoc"] = json.load(open(os.path.join(PKG, "results", "analysis", "posthoc-fix-round-1.json")))
    a4 = os.path.join(PKG, "results", "analysis", "amendment-4.json")
    d["a4"] = json.load(open(a4)) if os.path.exists(a4) else None
    return d


def boot_rr(flags, wrong, idx):
    """RR for each bootstrap row of question indices; flags may be 1-D (one flag) or 2-D (seeds x questions)."""
    f, w = flags[..., idx], wrong[idx]
    a = (f & w).sum(-1); b = (f & ~w).sum(-1); c = (~f & w).sum(-1); dd = (~f & ~w).sum(-1)
    a, b, c, dd = (x.astype(float) for x in (a, b, c, dd))
    zero = (a == 0) | (b == 0) | (c == 0) | (dd == 0)
    a, b, c, dd = (np.where(zero, x + .5, x) for x in (a, b, c, dd))
    return (a / (a + b)) / (c / (c + dd))


def colbert_flag(ret, cohort, m):
    key = {}
    for q in cohort:
        ch = sorted(ret[q]["retrieved_chunks"], key=lambda c: int(c["rank"]))
        key[q] = (float(ch[0]["score"]), float(np.mean([float(c["score"]) for c in ch[:ve.K]])), ve.qnum(q))
    low = set(sorted(cohort, key=key.get)[:m])
    return np.array([q in low for q in cohort])


def run_checks(d):
    checks, rec = [], {"seeds": {}}

    def ck(name, ok, detail=""):
        checks.append({"name": name, "ok": bool(ok), "detail": detail})

    for f in HASHED:
        ck(f"sha256 {f} equals environment/inputs.json", ve.sha_bytes(d["raw"][f]) == d["pins"][f])
    qs = json.loads(d["raw"]["366qs.txt"])
    ret = json.loads(d["raw"]["Retrieval Results.json"])
    errs = json.loads(d["raw"]["errors_phi2.json"])
    cohort, slice_ = ve.cohort_ids(qs)
    pos = {q: i for i, q in enumerate(cohort)}
    gold = {q: ve.gold_option(qs[q]) for q in qs}
    top13 = {q: [c["doc_text"] for c in sorted(ret[q]["retrieved_chunks"], key=lambda c: int(c["rank"]))[:ve.K]]
             for q in cohort}
    wrong = np.array([q in errs for q in cohort])
    ck("cohort is 326 non-slice questions; 74 Phi-2 errors in the 366", len(cohort) == 326 and len(errs) == 74
       and not set(cohort) & slice_)
    started = [s for s in NEW_SEEDS if s in d["runs"]]
    ck("seeds 1 and 2 present and complete", all(d["done"].get(s) for s in OLD_SEEDS))

    flags, ctrls, total_rows = {}, {}, 0
    for s in sorted(d["runs"]):
        rows, tag = d["runs"][s], f"seed {s}"
        ids = [r["qid"] for r in rows]
        total_rows += len(rows)
        meta = d["meta"][s]
        ck(f"{tag}: meta n=326, t=0.7, seed {s}, model pinned", meta["n"] == 326 and meta["temperature"] == TEMPERATURE
           and meta["seed"] == s and meta["model"] == ve.MODEL)
        ck(f"{tag}: no duplicate question", len(ids) == len(set(ids)), f"{len(ids)} rows, {len(set(ids))} distinct")
        ck(f"{tag}: every decision is a cohort question", set(ids) <= set(cohort),
           f"{len(set(ids) - set(cohort))} outside")
        ck(f"{tag}: rows follow cohort order", [pos.get(q, -1) for q in ids] == sorted(pos.get(q, -1) for q in ids))
        ck(f"{tag}: done.json iff all 326 decided", d["done"][s] == (set(ids) == set(cohort)),
           f"done {d['done'][s]}, {len(set(ids) & set(cohort))} of 326")
        prog = d["progress"][s]
        ck(f"{tag}: progress qids and statuses equal decisions",
           [p["qid"] for p in prog] == ids and [p["status"] for p in prog] == [r["status"] for r in rows])
        ck(f"{tag}: progress counter equals cohort position", all(p["i"] == pos.get(p["qid"], -2) + 1 for p in prog))
        bad_hash, bad_opts, bad_ctx, mism, wrongflag, missing = [], [], [], [], [], []
        for r in rows:
            q = r["qid"]
            if q not in d["receipts"][s] or q not in d["payloads"][s]:
                missing.append(q); continue
            rcp, raw = d["receipts"][s][q], d["payloads"][s][q]
            if ve.sha_bytes(raw) not in str(rcp.get("input_sha256", "")):
                bad_hash.append(q)
            body = json.loads(raw)
            want = {"temperature": TEMPERATURE, "seed": s, "num_ctx": 8192, "num_predict": 256}
            if body.get("model") != ve.MODEL or any(body["options"].get(k) != v for k, v in want.items()):
                bad_opts.append(q)
            user = body["messages"][-1]["content"]
            if q in top13 and not all(f"[{i + 1}] " in user and t[:60] in user for i, t in enumerate(top13[q])):
                bad_ctx.append(q)
            if q not in top13:
                continue
            status, ans, cm = ve.cite_status(ve.parse_model_reply(rcp), top13[q], ve.option_count(qs[q]))
            if not (status == r["status"] and (status == "abstained" or ans == r.get("answer"))
                    and (status != "answered" or cm == r.get("chunk_mismatch"))):
                mism.append(q)
            if r.get("correct") != ((r["answer"] == gold[q]) if r["status"] == "answered" else None):
                wrongflag.append(q)
        ck(f"{tag}: one receipt and payload per decision", not missing, f"{len(missing)} missing {missing[:3]}")
        ck(f"{tag}: payload sha256 equals the receipt's input hash", not bad_hash, f"{len(bad_hash)} of {len(rows)}")
        ck(f"{tag}: payload model and options are the amended ones", not bad_opts, f"{len(bad_opts)} of {len(rows)}")
        ck(f"{tag}: payload carries the released top-13 chunks", not bad_ctx, f"{len(bad_ctx)} of {len(rows)}")
        ck(f"{tag}: status, option and chunk flag re-derived from receipts equal decisions.jsonl", not mism,
           f"{len(rows) - len(mism)} of {len(rows)} equal {mism[:5]}")
        ck(f"{tag}: 'correct' equals answered and option == released gold", not wrongflag,
           f"{len(wrongflag)} differ {wrongflag[:5]}")
        srec = {"run": run_id(s), "decisions": len(rows), "rederived_equal": len(rows) - len(mism) - len(missing),
                "complete": bool(d["done"][s])}
        if d["done"][s] and set(ids) == set(cohort):
            by = {r["qid"]: r for r in rows}
            flag = np.array([by[q]["status"] != "answered" for q in cohort])
            m = int(flag.sum())
            ctrl = colbert_flag(ret, cohort, m)
            ta, tc = ve.table_of(flag, wrong), ve.table_of(ctrl, wrong)
            ra, rc = ve.rr(ta), ve.rr(tc)
            idx = np.random.default_rng(SEED).integers(0, 326, size=(B, 326))
            rb, cb = boot_rr(flag, wrong, idx), boot_rr(ctrl, wrong, idx)
            rr_ci = [float(np.percentile(rb, 2.5)), float(np.percentile(rb, 97.5))]
            dlog = np.log(rb) - np.log(cb)
            diff_ci = [float(np.percentile(dlog, 2.5)), float(np.percentile(dlog, 97.5))]
            srec.update({"declined": m, "declined_by_status": {k: sum(1 for q in cohort if by[q]["status"] == k)
                                                               for k in ("abstained", "unverified", "unparsed")},
                         "table_agent": ta, "rr_agent": ra, "rr_agent_ci95": rr_ci, "table_colbert": tc,
                         "rr_colbert": rc, "log_rr_diff": math.log(ra) - math.log(rc), "log_rr_diff_ci95": diff_ci,
                         "meets_target": bool(rr_ci[0] > 1 and ra >= 1.5)})
            flags[s], ctrls[s] = flag, ctrl
            if s in OLD_SEEDS:
                rep = d["replicates"][run_id(s)]
                ck(f"{tag}: counts and point estimates equal replicates.json",
                   rep["declined"] == m and rep["table_agent"] == ta and rep["table_colbert"] == tc
                   and ve.close(rep["rr_agent"], ra) and ve.close(rep["log_rr_diff"], srec["log_rr_diff"]),
                   f"RR {ra:.4f} vs {rep['rr_agent']:.4f}; declined {m} vs {rep['declined']}")
                ck(f"{tag}: bootstrap bounds within {BOOT_TOL} of replicates.json",
                   all(abs(x - y) <= BOOT_TOL for x, y in zip(rr_ci + diff_ci, rep["rr_agent_ci95"] + rep["log_rr_diff_ci95"])),
                   f"{[round(x, 3) for x in rr_ci + diff_ci]} vs {[round(x, 3) for x in rep['rr_agent_ci95'] + rep['log_rr_diff_ci95']]}")
        rec["seeds"][s] = srec
    rec["decisions_checked"] = total_rows
    rec["new_seeds_started"], rec["new_seeds_complete"] = started, [s for s in NEW_SEEDS if s in flags]

    # 8-seed primary, only when every new seed is done
    if all(s in flags for s in NEW_SEEDS):
        F = np.array([flags[s] for s in NEW_SEEDS]); C = np.array([ctrls[s] for s in NEW_SEEDS])
        D = np.array([rec["seeds"][s]["log_rr_diff"] for s in NEW_SEEDS])
        rng = np.random.default_rng(SEED)
        qi = rng.integers(0, 326, size=(B, 326)); si = rng.integers(0, len(NEW_SEEDS), size=(B, len(NEW_SEEDS)))
        dd = np.empty(B)
        for b in range(B):
            ra, rc = boot_rr(F, wrong, qi[b][None, :]), boot_rr(C, wrong, qi[b][None, :])
            per = (np.log(ra) - np.log(rc))[:, 0]
            dd[b] = per[si[b]].mean()
        ci = [float(np.percentile(dd, 2.5)), float(np.percentile(dd, 97.5))]
        verdict = ("agent better" if ci[0] > 0 else "ColBERT better" if ci[1] < 0
                   else "tie" if TIE[0] <= ci[0] and ci[1] <= TIE[1] else "inconclusive")
        rec["primary"] = {"mean_log_rr_diff": float(D.mean()), "ci95": ci, "verdict": verdict,
                          "seeds_meeting_target": sum(rec["seeds"][s]["meets_target"] for s in NEW_SEEDS),
                          "declined_by_all": int(F.all(0).sum()), "declined_by_any": int(F.any(0).sum())}
        if len(OLD_SEEDS) == 2 and all(s in rec["seeds"] and "log_rr_diff" in rec["seeds"][s] for s in OLD_SEEDS):
            rec["secondary_10_seeds_mean_log_rr_diff"] = float(np.mean(
                [rec["seeds"][s]["log_rr_diff"] for s in OLD_SEEDS + NEW_SEEDS]))
        if d["a4"] is not None:
            pr = d["a4"]["primary"]
            names = {"agent better": "supported", "ColBERT better": "not supported", "tie": "tie", "inconclusive": "inconclusive"}
            ck("amendment-4.json mean difference equals the recomputed one", ve.close(pr["mean_log_rr_diff"], float(D.mean())),
               f"{pr['mean_log_rr_diff']:.4f} vs {float(D.mean()):.4f}")
            ck(f"amendment-4.json interval within {BOOT_TOL} of the recomputed one",
               all(abs(x - y) <= BOOT_TOL for x, y in zip(pr["mean_log_rr_diff_ci95"], ci)),
               f"{[round(x, 3) for x in pr['mean_log_rr_diff_ci95']]} vs {[round(x, 3) for x in ci]}")
            ck("amendment-4.json decision equals the recomputed one", pr["decision"].startswith(names[verdict]),
               f"{pr['decision']} vs {verdict}")
            ck("amendment-4.json per-seed declines, target count and shared declines equal",
               pr["declined_per_seed"] == [rec["seeds"][s]["declined"] for s in NEW_SEEDS]
               and pr["seeds_meeting_target"] == rec["primary"]["seeds_meeting_target"]
               and pr["declined_by_every_seed"] == rec["primary"]["declined_by_all"]
               and pr["declined_by_at_least_one_seed"] == rec["primary"]["declined_by_any"])
            if "secondary_10_seeds_mean_log_rr_diff" in rec:
                ck("amendment-4.json 10-seed mean difference equals the recomputed one",
                   ve.close(d["a4"]["secondary_10_seeds_at_t07"]["mean_log_rr_diff"], rec["secondary_10_seeds_mean_log_rr_diff"]))
        else:
            ck("amendment-4.json written by the chain", False, "chain finished but no results/analysis/amendment-4.json")
    else:
        rec["primary"] = {"status": "pending", "detail": f"{len(rec['new_seeds_complete'])} of 8 new seeds complete"}

    # attributable fraction (AMENDMENT-4 section), error-file labels
    phe = json.loads(d["raw"]["phi2_human_evaluations.json"])
    human = {**json.loads(d["raw"]["brian_colbert_eval.json"]), **json.loads(d["raw"]["teddy_colbert_eval.json"])}
    em = np.array([str(phe[q]["humaneval_retrieval"]["document_recall"]) == "0" for q in sorted(phe)])
    cm = np.array([int(human[q]["binary_recall"]) == 0 for q in sorted(human) if q not in errs])
    pe = len(errs) / len(qs)

    def af(e_miss, c_miss):
        pme, pmc = e_miss.mean(-1), c_miss.mean(-1)
        pem = pme * pe / (pme * pe + pmc * (1 - pe))
        peh = (1 - pme) * pe / ((1 - pme) * pe + (1 - pmc) * (1 - pe))
        return pme * (1 - peh / pem), pem / peh

    a_hat, rr_miss = af(em, cm)
    rng = np.random.default_rng(SEED)
    ab, _ = af(em[rng.integers(0, len(em), size=(B, len(em)))], cm[rng.integers(0, len(cm), size=(B, len(cm)))])
    af_ci = [float(np.percentile(ab, 2.5)), float(np.percentile(ab, 97.5))]
    ph = d["posthoc"]["attributable_fraction_retrieval"]
    ck("attributable fraction counts: 37 of 74 errors and 13 of 88 correct sample questions are misses",
       (int(em.sum()), len(em), int(cm.sum()), len(cm)) == (ph["errors_with_miss"], ph["errors_labelled"],
                                                           ph["correct_with_miss"], ph["correct_labelled"]),
       f"{int(em.sum())}/{len(em)}, {int(cm.sum())}/{len(cm)}")
    ck("attributable fraction point and RR_miss equal posthoc-fix-round-1.json",
       ve.close(a_hat, ph["af"]) and ve.close(rr_miss, ph["rr_miss"]), f"{a_hat:.4f}, RR_miss {rr_miss:.4f}")
    ck(f"attributable fraction interval within {AF_TOL} of posthoc-fix-round-1.json",
       all(abs(x - y) <= AF_TOL for x, y in zip(af_ci, ph["af_ci95"])),
       f"{[round(x, 3) for x in af_ci]} vs {[round(x, 3) for x in ph['af_ci95']]}")
    rec["attributable_fraction"] = {"af": float(a_hat), "af_ci95": af_ci, "rr_miss": float(rr_miss),
                                    "share_of_draws_below_half": float((ab < 0.5).mean())}
    return checks, rec


def corruptions(d):
    part = max((s for s in NEW_SEEDS if s in d["runs"]), default=1)

    def reorder(x):
        r = x["runs"][part]; r[0], r[1] = r[1], r[0]

    def score_change(x):
        ret = json.loads(x["raw"]["Retrieval Results.json"])
        q = sorted(ret, key=ve.qnum)[5]
        ch = sorted(ret[q]["retrieved_chunks"], key=lambda c: int(c["rank"]))[0]
        ch["score"] = str(float(ch["score"]) - 20)
        x["raw"]["Retrieval Results.json"] = json.dumps(ret).encode()

    def drop_row(x):
        x["runs"][1].pop(17); x["progress"][1].pop(17)

    def duplicate_row(x):
        x["runs"][part].append(copy.deepcopy(x["runs"][part][0]))
        x["progress"][part].append(copy.deepcopy(x["progress"][part][0]))

    def slice_swap(x):
        _, slice_ = ve.cohort_ids(json.loads(x["raw"]["366qs.txt"]))
        x["runs"][2][3]["qid"] = sorted(slice_, key=ve.qnum)[0]

    def flip_correct(x):
        r = next(r for r in x["runs"][part] if r["status"] == "answered"); r["correct"] = not r["correct"]

    def flip_phi2(x):
        e = json.loads(x["raw"]["errors_phi2.json"]); e.pop(sorted(e)[0])
        x["raw"]["errors_phi2.json"] = json.dumps(e).encode()

    def status_flip(x):
        r = next(r for r in x["runs"][1] if r["status"] == "unverified"); r["status"] = "answered"
        next(p for p in x["progress"][1] if p["qid"] == r["qid"])["status"] = "answered"

    def reply_tamper(x):
        q = x["runs"][part][2]["qid"]
        rcp = x["receipts"][part][q]
        outer = json.loads(rcp["stdout"]); outer["message"]["content"] = json.dumps({"answer": "abstain"})
        rcp["stdout"] = json.dumps(outer)
        if x["runs"][part][2]["status"] == "abstained":
            outer["message"]["content"] = json.dumps({"answer": 1, "quote": "x"}); rcp["stdout"] = json.dumps(outer)

    def payload_temperature(x):
        q = x["runs"][part][4]["qid"]
        body = json.loads(x["payloads"][part][q]); body["options"]["temperature"] = 0.0
        x["payloads"][part][q] = json.dumps(body).encode()

    def human_label_flip(x):
        h = json.loads(x["raw"]["phi2_human_evaluations.json"])
        q = next(q for q in sorted(h) if str(h[q]["humaneval_retrieval"]["document_recall"]) == "1")
        h[q]["humaneval_retrieval"]["document_recall"] = "0"
        x["raw"]["phi2_human_evaluations.json"] = json.dumps(h).encode()

    def report_change(x):
        x["replicates"]["eval-cite-t07-s1-a1"]["rr_agent"] *= 1.05

    return [(f"reorder two decision rows (seed {part})", reorder), ("change one ColBERT top-1 score", score_change),
            ("drop one decision (seed 1)", drop_row), (f"duplicate one decision (seed {part})", duplicate_row),
            ("replace a cohort question with a slice question (seed 2)", slice_swap),
            (f"flip one 'correct' label (seed {part})", flip_correct), ("flip one Phi-2 outcome label", flip_phi2),
            ("relabel one unverified decline as answered (seed 1)", status_flip),
            (f"change one model reply in a receipt (seed {part})", reply_tamper),
            (f"set temperature 0 in one payload (seed {part})", payload_temperature),
            ("flip one human retrieval label (hit to miss)", human_label_flip),
            ("inflate the reported seed 1 RR by 5%", report_change)]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    d = load()
    checks, recomputed = run_checks(d)
    passed = all(c["ok"] for c in checks)
    tests = []
    for name, fn in corruptions(d):
        x = copy.deepcopy(d)
        fn(x)
        try:
            failed = [c["name"] for c in run_checks(x)[0] if not c["ok"]]
        except Exception as exc:  # a crash on corrupt input counts as a rejection; record why
            failed = [f"raised {type(exc).__name__}: {exc}"]
        tests.append({"name": name, "rejected": bool(failed), "failed_checks": failed[:6]})
    inputs = {f"private/upstream/data/{f}": ve.sha_bytes(d["raw"][f]) for f in HASHED}
    for s in d["runs"]:
        p = os.path.join("results", "runs", run_id(s), "decisions.jsonl")
        inputs[p] = ve.sha_bytes(open(os.path.join(PKG, p), "rb").read())
    for p in ("results/analysis/replicates.json", "results/analysis/posthoc-fix-round-1.json",
              "results/analysis/amendment-4.json"):
        if os.path.exists(os.path.join(PKG, p)):
            inputs[p] = ve.sha_bytes(open(os.path.join(PKG, p), "rb").read())
    scope = ("all 8 new seeds complete" if recomputed["primary"].get("verdict")
             else f"partial: seeds 1 and 2 complete, new seeds started {recomputed['new_seeds_started']}, "
                  f"complete {recomputed['new_seeds_complete']}; the 8-seed primary is pending")
    out = {"validator": "validate/validate_amendment4.py", "amendment": "AMENDMENT-4.md", "rule": "amendment-3",
           "scope": scope, "inputs": inputs, "passed": passed, "checks": checks, "corruption_tests": tests,
           "recomputed": recomputed,
           "not_checked": ["Phi-2 outcomes beyond the released errors_phi2.json",
                           "decode agreement under a fresh server (see the AMENDMENT-4 rerun record)"]}
    with open(a.out, "x") as f:
        json.dump(out, f, indent=1)
    print(json.dumps({"scope": scope, "passed": passed, "decisions_checked": recomputed["decisions_checked"],
                      "failed": [c for c in checks if not c["ok"]],
                      "corruptions_rejected": sum(t["rejected"] for t in tests), "of": len(tests)}, indent=1))


if __name__ == "__main__":
    main()
