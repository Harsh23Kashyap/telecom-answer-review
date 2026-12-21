"""Independent validator for the sealed extension run (PROTOCOL.md "Validation scope").

Written from PROTOCOL.md, the raw run outputs and the released upstream files only; it imports nothing from
src/study or scripts/. It recomputes the cohort, the correctness of every decision, the cite-arm citation rule
from the gzip receipts, the 2 x 2 tables, both risk ratios, the matched ColBERT flag, the secondary counts and
the prediction-powered recall, then compares them with results/analysis/primary.json. The same checks are run
on planted corruptions of the inputs, each of which must be rejected.

Run: environment/.venv/bin/python validate/validate_extension.py [--out results/extension-validation.json]
"""
import argparse
import copy
import gzip
import hashlib
import json
import math
import os
import random
import re
import unicodedata

import numpy as np
from scipy import stats

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(PKG, "private", "upstream", "data")
RUNS = {"cite": "eval-cite-t0-a1", "forced": "eval-forced-t0-a1", "nocontext": "eval-nocontext-t0-a1"}
K = 13
N_COHORT = 326
B = 10_000
SEED = 287
HASHED = ["366qs.txt", "Retrieval Results.json", "errors_phi2.json", "gpt-4o-question-topk-analysis.json",
          "brian_colbert_eval.json", "teddy_colbert_eval.json"]
MODEL = "qwen2.5:7b-instruct-q4_K_M"
OPTIONS = {"temperature": 0.0, "seed": 0, "num_ctx": 8192, "num_predict": 256}
QUOTE_MARKS = "\"'`\u201c\u201d\u2018\u2019\u00ab\u00bb\u2032\u2033"
BOOT_TOL = 0.15  # absolute tolerance on bootstrap bounds (different random streams from the producer)


def sha_bytes(b):
    return hashlib.sha256(b).hexdigest()


def qnum(qid):
    return int(qid.split()[-1])


# "protocol" reads the PROTOCOL.md Methods text as written; "amendment-3" adds the two details in AMENDMENT-3.md.
RULE = "protocol"


def norm(s):
    s = unicodedata.normalize("NFKC", s).lower()
    s = s.translate({ord(c): None for c in QUOTE_MARKS})
    s = re.sub(r"\s+", " ", s).strip()
    return s.strip(" .;:,") if RULE == "amendment-3" else s


def to_option(ans):
    if RULE == "amendment-3":
        m = re.search(r"\d+", str(ans))
        return int(m.group(0)) if m else None
    if isinstance(ans, bool):
        return None
    try:
        return int(ans)
    except (TypeError, ValueError):
        return None


# Loading

def load():
    d = {"raw": {}, "runs": {}, "progress": {}, "receipts": {}, "payloads": {}}
    for f in HASHED:
        with open(os.path.join(DATA, f), "rb") as fh:
            d["raw"][f] = fh.read()
    d["pins"] = json.load(open(os.path.join(PKG, "environment", "inputs.json")))["files"]
    for arm, rid in RUNS.items():
        base = os.path.join(PKG, "results", "runs", rid)
        with open(os.path.join(base, "decisions.jsonl"), "rb") as fh:
            d["raw"][f"{rid}/decisions.jsonl"] = fh.read()
        d["progress"][arm] = [json.loads(x) for x in open(os.path.join(base, "progress.jsonl")) if x.strip()]
        d["runs"][arm] = [json.loads(x) for x in d["raw"][f"{rid}/decisions.jsonl"].decode().splitlines() if x.strip()]
        d["meta_" + arm] = json.load(open(os.path.join(base, "meta.json")))
        priv = os.path.join(PKG, "private", "runs", rid)
        rec, pay = {}, {}
        for fn in sorted(os.listdir(os.path.join(priv, "receipts"))):
            if ".retry" in fn:
                continue
            qid = "question " + fn.split("_")[1].split(".")[0]
            rec[qid] = json.load(gzip.open(os.path.join(priv, "receipts", fn)))
            with open(os.path.join(priv, "payloads", fn[:-len(".gz")]), "rb") as fh:
                pay[qid] = fh.read()
        d["receipts"][arm], d["payloads"][arm] = rec, pay
    d["primary"] = json.load(open(os.path.join(PKG, "results", "analysis", "primary.json")))
    return d


# Recomputation helpers

def gold_option(entry):
    m = re.match(r"\s*option\s+(\d+)", entry["answer"], re.I)
    return int(m.group(1))


def cohort_ids(qs):
    ids = sorted(qs, key=qnum)
    slice_ = set(random.Random(SEED).sample(ids, 40))
    return [q for q in ids if q not in slice_], slice_


def parse_model_reply(receipt):
    """Return the model's JSON object from a receipt, or None when unparseable."""
    if str(receipt.get("returncode")) != "0":
        return None
    try:
        outer = json.loads(receipt["stdout"])
        return json.loads(outer["message"]["content"])
    except (ValueError, KeyError, TypeError):
        return None


def option_count(entry):
    return sum(1 for k in entry if re.fullmatch(r"option \d+", k))


def cite_status(reply, chunks, n_opt):
    """PROTOCOL.md citation rule applied to one reply; returns (status, answer, chunk_mismatch)."""
    if not isinstance(reply, dict) or "answer" not in reply:
        return "unparsed", None, False
    ans = reply["answer"]
    if isinstance(ans, str) and ans.strip().lower() == "abstain":
        return "abstained", None, False
    ans = to_option(ans)
    if ans is None or not 1 <= ans <= n_opt:
        return "unparsed", None, False
    quote = norm(str(reply.get("quote", "")))
    if len(quote) < 20:
        return "unverified", ans, False
    c = to_option(reply.get("chunk"))
    normed = [norm(t) for t in chunks]
    if c is not None and 1 <= c <= len(normed) and quote in normed[c - 1]:
        return "answered", ans, False
    if any(quote in t for t in normed):
        return "answered", ans, True
    return "unverified", ans, False


def rr(table):
    (a, b), (c, d) = table
    if 0 in (a, b, c, d):
        a, b, c, d = a + .5, b + .5, c + .5, d + .5
    return (a / (a + b)) / (c / (c + d))


def table_of(flag, wrong):
    a = int(np.sum(flag & wrong)); b = int(np.sum(flag & ~wrong))
    c = int(np.sum(~flag & wrong)); d = int(np.sum(~flag & ~wrong))
    return [[a, b], [c, d]]


def wilson(k, n, z=1.959963984540054):
    p = k / n
    den = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return [mid - half, mid + half]


def close(x, y, tol=1e-9):
    if isinstance(x, (list, tuple)):
        return len(x) == len(y) and all(close(a, b, tol) for a, b in zip(x, y))
    return abs(float(x) - float(y)) <= tol * max(1.0, abs(float(y)))


# The checks

def run_checks(d):
    checks, rec = [], {}

    def ck(name, ok, detail=""):
        checks.append({"name": name, "ok": bool(ok), "detail": detail})

    # hashes of released inputs
    for f in HASHED:
        ck(f"sha256 {f} equals environment/inputs.json", sha_bytes(d["raw"][f]) == d["pins"][f])
    qs = json.loads(d["raw"]["366qs.txt"])
    ret = json.loads(d["raw"]["Retrieval Results.json"])
    errs = json.loads(d["raw"]["errors_phi2.json"])
    judge = json.loads(d["raw"]["gpt-4o-question-topk-analysis.json"])
    human = {**json.loads(d["raw"]["brian_colbert_eval.json"]), **json.loads(d["raw"]["teddy_colbert_eval.json"])}
    ck("366 questions, 74 Phi-2 errors", len(qs) == 366 and len(errs) == 74 and set(errs) <= set(qs),
       f"{len(qs)} questions, {len(errs)} errors")

    # cohort
    cohort, slice_ = cohort_ids(qs)
    ck("cohort is 326 non-slice questions", len(cohort) == N_COHORT and not (set(cohort) & slice_))
    for arm, rows in d["runs"].items():
        ids = [r["qid"] for r in rows]
        ck(f"{arm}: decisions cover exactly the cohort, once each",
           len(ids) == len(set(ids)) == N_COHORT and set(ids) == set(cohort), f"{len(ids)} rows, {len(set(ids))} distinct")
        prog = [p["qid"] for p in d["progress"][arm]]
        ck(f"{arm}: decisions order equals progress.jsonl order", ids == prog)
        ck(f"{arm}: progress counters 1..326", [p["i"] for p in d["progress"][arm]] == list(range(1, N_COHORT + 1)))
        ck(f"{arm}: progress status equals decisions status",
           [p["status"] for p in d["progress"][arm]] == [r["status"] for r in rows])
        ck(f"{arm}: one receipt and payload per decision", set(d["receipts"][arm]) == set(ids) == set(d["payloads"][arm]))
        meta = d["meta_" + arm]
        ck(f"{arm}: meta n=326, t=0, seed 0, model pinned",
           meta["n"] == N_COHORT and meta["temperature"] == 0 and meta["seed"] == 0 and meta["model"] == MODEL)

    if not all(c["ok"] for c in checks if "decisions cover exactly the cohort" in c["name"]):
        return checks, {}  # membership is wrong, so every later count would be on the wrong questions
    gold = {q: gold_option(qs[q]) for q in qs}
    by = {arm: {r["qid"]: r for r in rows} for arm, rows in d["runs"].items()}

    # payload and receipt integrity, and the evidence the model saw
    top13 = {q: [c["doc_text"] for c in sorted(ret[q]["retrieved_chunks"], key=lambda c: int(c["rank"]))[:K]] for q in qs}
    bad_hash, bad_opts, bad_ctx = [], [], []
    for arm in RUNS:
        for q, raw in d["payloads"][arm].items():
            rcp = d["receipts"][arm][q]
            if sha_bytes(raw) not in str(rcp.get("input_sha256", "")):
                bad_hash.append(f"{arm}:{q}")
            body = json.loads(raw)
            if body.get("model") != MODEL or any(body["options"].get(k) != v for k, v in OPTIONS.items()):
                bad_opts.append(f"{arm}:{q}")
            user = body["messages"][-1]["content"]
            if arm != "nocontext":
                if not all(f"[{i + 1}] " in user and t[:60] in user for i, t in enumerate(top13[q])):
                    bad_ctx.append(f"{arm}:{q}")
            elif "Context:" in user:
                bad_ctx.append(f"{arm}:{q}")
    ck("payload sha256 equals the receipt's input hash (978 calls)", not bad_hash, f"{len(bad_hash)} mismatched {bad_hash[:5]}")
    ck("payload model and options are the registered ones", not bad_opts, f"{len(bad_opts)} differ {bad_opts[:5]}")
    ck("context arms carry the released top-13 chunks; nocontext carries none", not bad_ctx, f"{len(bad_ctx)} differ {bad_ctx[:5]}")

    # re-derive every decision from the receipts
    derived = {arm: {} for arm in RUNS}
    for arm in RUNS:
        mism = []
        for q in cohort:
            r = by[arm].get(q)
            if r is None:
                mism.append(q); continue
            reply = parse_model_reply(d["receipts"][arm][q])
            n_opt = option_count(qs[q])
            if arm == "cite":
                status, ans, cm = cite_status(reply, top13[q], n_opt)
                same = (status == r["status"] and (status == "abstained" or ans == r.get("answer"))
                        and (status != "answered" or cm == r.get("chunk_mismatch")))
            else:
                raw_ans = reply.get("answer") if isinstance(reply, dict) else None
                ans = None if isinstance(raw_ans, str) and raw_ans.strip().lower().startswith("abstain") else to_option(raw_ans)
                status = "answered" if ans is not None and 1 <= ans <= n_opt else "unparsed"
                same = status == r["status"] and (status != "answered" or ans == r.get("answer"))
            derived[arm][q] = (status, ans)
            if not same:
                mism.append(q)
        ck(f"{arm}: status and option re-derived from all receipts equal decisions.jsonl", not mism,
           f"{len(mism)} of {N_COHORT} differ {mism[:5]}")
        wrongflag = [q for q in cohort if q in by[arm] and
                     bool(by[arm][q].get("correct")) != (by[arm][q]["status"] == "answered" and by[arm][q].get("answer") == gold[q])]
        ck(f"{arm}: 'correct' equals answered and option == released gold", not wrongflag, f"{len(wrongflag)} differ {wrongflag[:5]}")

    # primary endpoint
    cite = by["cite"]
    declined = np.array([cite[q]["status"] != "answered" for q in cohort])
    wrong = np.array([q in errs for q in cohort])
    t_agent = table_of(declined, wrong)
    rr_agent = rr(t_agent)
    status_counts = {s: sum(1 for q in cohort if cite[q]["status"] == s) for s in ("abstained", "unverified", "unparsed")}

    # ColBERT rule at matched m
    m = int(declined.sum())
    top1 = {q: float(sorted(ret[q]["retrieved_chunks"], key=lambda c: int(c["rank"]))[0]["score"]) for q in cohort}
    mean13 = {q: float(np.mean([float(c["score"]) for c in sorted(ret[q]["retrieved_chunks"], key=lambda c: int(c["rank"]))[:K]])) for q in cohort}
    order = sorted(cohort, key=lambda q: (top1[q], mean13[q], qnum(q)))
    flagged = set(order[:m])
    colflag = np.array([q in flagged for q in cohort])
    t_col = table_of(colflag, wrong)
    rr_col = rr(t_col)
    overlap = int(np.sum(colflag & declined))

    # bootstrap (question resampling, numpy stream seeded 287)
    rng = np.random.default_rng(SEED)
    idx = rng.integers(0, N_COHORT, size=(B, N_COHORT))
    rr_b, diff_b = np.empty(B), np.empty(B)
    for i in range(B):
        dd, ww, cc = declined[idx[i]], wrong[idx[i]], colflag[idx[i]]
        ra, rc = rr(table_of(dd, ww)), rr(table_of(cc, ww))
        rr_b[i], diff_b[i] = ra, math.log(ra) - math.log(rc)
    rr_ci = [float(np.percentile(rr_b, 2.5)), float(np.percentile(rr_b, 97.5))]
    diff_ci = [float(np.percentile(diff_b, 2.5)), float(np.percentile(diff_b, 97.5))]
    fisher_p = float(stats.fisher_exact(t_agent, alternative="two-sided")[1])
    h1 = "H1 supported" if m >= 15 and rr_ci[0] > 1 else ("H1 tie" if 0.67 <= rr_ci[0] and rr_ci[1] <= 1.5 else "H1 inconclusive")
    h2 = ("H2 supported" if diff_ci[0] > 0 else "H2 not supported" if diff_ci[1] < 0 else "H2 inconclusive")

    # the endpoint recomputed from the receipts under this run's rule, independent of decisions.jsonl
    dd_ = np.array([derived["cite"].get(q, ("unparsed", None))[0] != "answered" for q in cohort])
    t_d = table_of(dd_, wrong)
    rng2 = np.random.default_rng(SEED)
    idx2 = rng2.integers(0, N_COHORT, size=(B, N_COHORT))
    rr_d_b = np.array([rr(table_of(dd_[i], wrong[i])) for i in idx2])
    rr_d_ci = [float(np.percentile(rr_d_b, 2.5)), float(np.percentile(rr_d_b, 97.5))]
    forced_d = sum(1 for q in cohort if derived["forced"].get(q, ("", None))[0] == "answered"
                   and derived["forced"][q][1] == gold[q])
    from_receipts = {"rule": RULE, "declined": int(dd_.sum()),
                     "declined_by_status": {s_: sum(1 for q in cohort if derived["cite"][q][0] == s_) for s_ in ("abstained", "unverified", "unparsed")},
                     "table_agent": t_d, "rr_agent": rr(t_d), "rr_agent_ci95": rr_d_ci,
                     "h1": "H1 supported" if int(dd_.sum()) >= 15 and rr_d_ci[0] > 1 else "H1 not supported at the registered rule",
                     "forced_right": forced_d}

    # secondaries
    phi2_right = int(np.sum(~wrong))
    acc = {arm: sum(1 for q in cohort if by[arm][q].get("correct")) for arm in ("forced", "nocontext")}
    answered = [q for q in cohort if cite[q]["status"] == "answered"]
    sel = sum(1 for q in answered if cite[q].get("correct"))
    f_only = sum(1 for q in cohort if by["forced"][q].get("correct") and not by["nocontext"][q].get("correct"))
    n_only = sum(1 for q in cohort if by["nocontext"][q].get("correct") and not by["forced"][q].get("correct"))
    mcn_p = float(stats.binomtest(f_only, f_only + n_only, 0.5).pvalue)
    mismatch_n = sum(1 for q in answered if cite[q].get("chunk_mismatch"))

    # PPI recall at k = 13 over 366
    jfound = {q: int(any(str(c["relevance"]) == "1" and int(c["rank"]) <= K for c in judge[q]["retrieved_chunks"])) for q in judge}
    hq = sorted(human)
    h = np.array([human[q]["binary_recall"] for q in hq], float)
    jh = np.array([jfound[q] for q in hq], float)
    jall = np.array(list(jfound.values()), float)
    ppi = float(jall.mean() + (h - jh).mean())
    se = math.sqrt(jall.var(ddof=1) / len(jall) + (h - jh).var(ddof=1) / len(h))
    ppi_ci = [ppi - 1.959963984540054 * se, ppi + 1.959963984540054 * se]
    jm = [int(jh[i]) for i in range(len(hq)) if h[i] == 0]

    # per type (rules read from PROTOCOL.md S3; wh-word and option-reference rules are this validator's reading)
    def feat(q):
        e = qs[q]
        rel = re.search(r"\[3GPP Release (\d+)\]", e["question"])
        rel = rel.group(1) if rel and rel.group(1) in ("17", "18") else "other"
        first = e["question"].strip().split()[0].lower().strip("?,:")
        wh = first if first in ("what", "which") else "other"
        opts = " ".join(str(v) for k, v in e.items() if re.fullmatch(r"option \d+", k)).lower()
        ref = "yes" if re.search(r"\b(all|none|both)\b[^.]{0,30}\b(above|options?)\b", opts) else "no"
        n_opt = "5" if option_count(e) == 5 else "fewer than 5"
        return {"category": e["category"], "release": rel, "wh_word": wh, "option_reference": ref, "n_options": n_opt}
    feats = {q: feat(q) for q in cohort}
    pt_bad, pt_soft = [], []
    for row in d["primary"].get("per_type", []):
        qq = [q for q in cohort if feats[q][row["feature"]] == row["level"]]
        n = len(qq)
        ph = sum(1 for q in qq if q not in errs) / n if n else None
        fa = sum(1 for q in qq if by["forced"][q].get("correct")) / n if n else None
        fo = sum(1 for q in qq if by["forced"][q].get("correct") and q in errs)
        po = sum(1 for q in qq if not by["forced"][q].get("correct") and q not in errs)
        cov = sum(1 for q in qq if cite[q]["status"] == "answered") / n if n else None
        ok = n == row["n"] and close(ph, row["phi2_acc"]) and close(fa, row["forced_acc"]) and fo == row["forced_only"] \
            and po == row["phi2_only"] and close(cov, row["cite_coverage"])
        if not ok:
            (pt_soft if row["feature"] in ("wh_word", "option_reference") else pt_bad).append(
                f"{row['feature']}={row['level']}: n {n} vs {row['n']}")
    ck("per-type counts for category, release and option count (S3, S4)", not pt_bad, f"{len(pt_bad)} rows differ {pt_bad}")

    # compare with the producer's reported numbers
    p = d["primary"]
    pp = p["primary"]
    ck("n = 326 and declined count", pp["n"] == N_COHORT and pp["declined"] == m, f"declined {m}")
    ck("declined by status", pp["declined_by_status"] == status_counts, json.dumps(status_counts))
    ck("agent 2 x 2 table", pp["table_agent"] == t_agent, json.dumps(t_agent))
    ck("RR agent point estimate", close(pp["rr_agent"], rr_agent), f"{rr_agent:.6f}")
    ck("RR agent bootstrap interval within tolerance", close(pp["rr_agent_ci95"], rr_ci, 0) or
       all(abs(a - b) <= BOOT_TOL for a, b in zip(pp["rr_agent_ci95"], rr_ci)), f"recomputed {rr_ci}")
    ck("Fisher exact p", close(pp["fisher_p_agent"], fisher_p, 1e-6), f"{fisher_p:.6g}")
    ck("ColBERT matched-m table", pp["table_colbert"] == t_col, json.dumps(t_col))
    ck("RR ColBERT point estimate", close(pp["rr_colbert"], rr_col), f"{rr_col:.6f}")
    ck("log RR difference point", close(pp["log_rr_diff"], math.log(rr_agent) - math.log(rr_col)))
    ck("log RR difference interval within tolerance",
       all(abs(a - b) <= BOOT_TOL for a, b in zip(pp["log_rr_diff_ci95"], diff_ci)), f"recomputed {diff_ci}")
    ck("overlap of the two flags", pp["overlap_agent_colbert"] == overlap, str(overlap))
    ck("verdict", p["verdict"] == f"{h1}; {h2}", f"{h1}; {h2}")
    ck("Phi-2 right on cohort", p["phi2"]["correct"] == phi2_right and p["phi2"]["n"] == N_COHORT, str(phi2_right))
    for arm in ("forced", "nocontext"):
        ck(f"{arm} accuracy and Wilson interval", p[arm]["correct"] == acc[arm] and close(p[arm]["wilson95"], wilson(acc[arm], N_COHORT), 1e-6),
           f"{acc[arm]} of {N_COHORT}")
    ck("cite coverage", close(p["cite_coverage"], len(answered) / N_COHORT), f"{len(answered)} of {N_COHORT}")
    ck("cite selective accuracy and Wilson interval", p["cite_selective"]["correct"] == sel and p["cite_selective"]["n"] == len(answered)
       and close(p["cite_selective"]["wilson95"], wilson(sel, len(answered)), 1e-6), f"{sel} of {len(answered)}")
    ck("forced vs nocontext McNemar", p["forced_vs_nocontext_mcnemar"][:2] == [f_only, n_only]
       and close(p["forced_vs_nocontext_mcnemar"][2], mcn_p, 1e-6), f"{f_only} vs {n_only}, p {mcn_p:.3g}")
    pr = p["ppi_recall_all_366"]
    ck("judge-only recall 355/366", close(pr["judge_only"], jall.mean()) and int(jall.sum()) == 355, f"{int(jall.sum())} of {len(jall)}")
    ck("human-only recall over 122", len(hq) == 122 and close(pr["human_only"], h.mean()), f"{int(h.sum())} of {len(h)}")
    ck("PPI recall point and interval", close(pr["ppi"], ppi) and close(pr["ppi_ci95"], ppi_ci, 1e-6), f"{ppi:.4f} {ppi_ci}")
    ck("judge said found on human misses", pr["judge_found_on_human_misses"] == [sum(jm), len(jm)], f"{sum(jm)} of {len(jm)}")

    rec = {"primary_endpoint": rr_agent, "rr_agent_ci95": rr_ci, "table_agent": t_agent, "declined": m,
           "declined_by_status": status_counts, "fisher_p": fisher_p, "table_colbert": t_col, "rr_colbert": rr_col,
           "log_rr_diff_ci95": diff_ci, "overlap": overlap, "verdict": f"{h1}; {h2}",
           "phi2_right": phi2_right, "forced_right": acc["forced"], "nocontext_right": acc["nocontext"],
           "cite_answered": len(answered), "cite_selective_right": sel, "chunk_mismatch_among_answered": mismatch_n,
           "forced_vs_nocontext_discordant": [f_only, n_only], "mcnemar_p": mcn_p,
           "ppi_recall": ppi, "ppi_ci95": ppi_ci, "per_type_soft_differences": pt_soft,
           "endpoint_from_receipts": from_receipts}
    return checks, rec


# Planted corruptions

def _rewrite(d, arm):
    rid = RUNS[arm]
    d["raw"][f"{rid}/decisions.jsonl"] = ("\n".join(json.dumps(r) for r in d["runs"][arm]) + "\n").encode()


def corruptions(d):
    def reorder(x):
        r = x["runs"]["cite"]; r[0], r[1] = r[1], r[0]; _rewrite(x, "cite")

    def score_change(x):
        ret = json.loads(x["raw"]["Retrieval Results.json"])
        q = sorted(ret, key=qnum)[5]
        ch = sorted(ret[q]["retrieved_chunks"], key=lambda c: int(c["rank"]))[0]
        ch["score"] = str(float(ch["score"]) - 20)
        x["raw"]["Retrieval Results.json"] = json.dumps(ret).encode()

    def answer_change(x):
        r = next(r for r in x["runs"]["cite"] if r["status"] == "answered")
        r["answer"] = r["answer"] % 4 + 1; _rewrite(x, "cite")

    def membership_drop(x):
        x["runs"]["forced"].pop(17); x["progress"]["forced"].pop(17); _rewrite(x, "forced")

    def membership_swap(x):
        qs = json.loads(x["raw"]["366qs.txt"])
        _, slice_ = cohort_ids(qs)
        x["runs"]["nocontext"][3]["qid"] = sorted(slice_, key=qnum)[0]; _rewrite(x, "nocontext")

    def label_flip_correct(x):
        r = x["runs"]["forced"][10]; r["correct"] = not r["correct"]; _rewrite(x, "forced")

    def label_flip_phi2(x):
        e = json.loads(x["raw"]["errors_phi2.json"]); e.pop(sorted(e)[0])
        x["raw"]["errors_phi2.json"] = json.dumps(e).encode()

    def status_flip(x):
        r = next(r for r in x["runs"]["cite"] if r["status"] == "unverified")
        r["status"] = "answered"; _rewrite(x, "cite")
        for p in x["progress"]["cite"]:
            if p["qid"] == r["qid"]:
                p["status"] = "answered"

    def report_change(x):
        x["primary"]["primary"]["rr_agent"] *= 1.05

    return [("reorder two cite decision rows", reorder), ("change one ColBERT top-1 score", score_change),
            ("change one cite answer option", answer_change), ("drop one forced decision", membership_drop),
            ("replace a cohort question with a slice question", membership_swap),
            ("flip one forced 'correct' label", label_flip_correct), ("flip one Phi-2 outcome label", label_flip_phi2),
            ("relabel one unverified cite decline as answered", status_flip), ("inflate the reported RR by 5%", report_change)]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(PKG, "results", "extension-validation.json"))
    ap.add_argument("--rule", choices=("protocol", "amendment-3"), default="protocol")
    a = ap.parse_args(argv)
    global RULE
    RULE = a.rule
    d = load()
    checks, recomputed = run_checks(d)
    passed = all(c["ok"] for c in checks)
    tests = []
    for name, fn in corruptions(d):
        x = copy.deepcopy(d)
        fn(x)
        try:
            cks, _ = run_checks(x)
            failed = [c["name"] for c in cks if not c["ok"]]
        except Exception as exc:  # a crash on corrupt input also counts as a rejection; record why
            failed = [f"raised {type(exc).__name__}: {exc}"]
        tests.append({"name": name, "rejected": bool(failed), "failed_checks": failed[:6]})
    inputs = {f"private/upstream/data/{f}": sha_bytes(d["raw"][f]) for f in HASHED}
    inputs.update({f"results/runs/{k}": sha_bytes(v) for k, v in d["raw"].items() if k.endswith("decisions.jsonl")})
    with open(os.path.join(PKG, "results", "analysis", "primary.json"), "rb") as fh:
        inputs["results/analysis/primary.json"] = sha_bytes(fh.read())
    out = {"validator": "validate/validate_extension.py", "rule": RULE, "inputs": inputs, "passed": passed,
           "checks": checks, "corruption_tests": tests, "recomputed": recomputed,
           "not_checked": ["Phi-2 outcomes beyond the released errors_phi2.json",
                           "answer correctness beyond option-number equality with the released gold answer",
                           "wh-word and option-reference per-type rows: PROTOCOL.md does not fix the exact rule; "
                           "differences under this validator's reading are listed in recomputed.per_type_soft_differences",
                           "per-type bootstrap intervals and Holm-adjusted p values"]}
    with open(a.out, "x") as f:
        json.dump(out, f, indent=1)
    print(json.dumps({"passed": passed, "failed": [c for c in checks if not c["ok"]],
                      "corruptions_rejected": sum(t["rejected"] for t in tests), "of": len(tests)}, indent=1))


if __name__ == "__main__":
    main()
