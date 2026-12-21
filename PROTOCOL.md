# PROTOCOL: does a cite-or-abstain agent decline where the Phi-2 system fails?

## Status at registration

UNRUN; locally frozen. Registered 2026-12-09 before any local-model output on the 326 evaluation questions existed (see `results/exposure-ledger.md`). The seal in `results/freeze.json` covers this file, the code in `src/study/` and `scripts/`, the tests in `tests/`, `environment/uv.lock`, `environment/pyproject.toml` and `environment/inputs.json`. The extension has not been run.

## Question

The paper's Phi-2 system (Gichamba et al., Globecom Workshops 2024) must pick an option for every question, and half of its 74 public-set errors are questions where retrieval missed the answer-bearing text (Table VIII). If an agent reading the same 13 retrieved chunks may answer only with a quote it can point to, does it decline on the questions Phi-2 gets wrong, and does that tell us more than the retriever's own score? This is the SOP's comparison question: what decides which system answers a given question correctly. The agent is an open stand-in for a cite-or-abstain RAG agent, not the Apple agent named in the SOP.

## Hypothesis

- H1: on the evaluation cohort, Phi-2's error rate on questions the agent declines is higher than on questions it answers (risk ratio above 1).
- H2: at the same number of flagged questions, the agent's declines flag Phi-2's errors better than the lowest ColBERT top-1 scores (log risk ratio of the agent minus log risk ratio of the ColBERT rule above 0).
- Mechanism: a decline (an explicit abstention, or an answer whose quote cannot be found verbatim in any of the 13 chunks) happens when the chunks do not hold text that supports an option, and missing text is what drives Phi-2's errors. On the development slice the model never abstained explicitly; all 4 of 40 declines were quotes not found in the chunks, so the test is mainly whether failing to quote support marks Phi-2's failures. Predicted pattern if the mechanism holds: H1 and H2 both supported, and declines concentrated on human-labelled retrieval misses (secondary measure S9).

## Data

- 366 public questions: `data/366qs.txt` (TeleQnA-derived, MIT) from https://github.com/Alexgichamba/itu_qna_challenge at commit 8d45393c0f7de103cdb6c21d55a4dc74dc8ec458.
- Evidence: the first 13 of the 20 ColBERT chunks per question in `data/Retrieval Results.json` (the paper's k = 13, chunk size 150). For 67 of the 74 Phi-2 errors this list equals the one in `data/errors_phi2.json`; 6 of the other 7 hold the same 13 chunks in another order and 1 shares 12 of 13.
- Phi-2 outcome per question: wrong if listed in `data/errors_phi2.json` (74), right otherwise (292).
- Abbreviations: `data/abbreviations.txt`, matched as the paper describes (reimplemented in `src/study/abbrev.py`).
- Human recall labels (122-question sample and the 74 errors) and GPT-4o-mini judge labels, for secondary measures.
- Every file is checked against the sha256 values in `environment/inputs.json` before use; a mismatch stops the run.

## Evaluation cohort

The 326 questions left after removing a 40-question development slice. Rule: sort the 366 question ids by number, draw 40 with `random.Random(287).sample`, the rest are the cohort (`src/study/data.py::split`). The slice was used before the seal for prompt wording, the citation rule and the discriminating-power check; it is never part of the endpoint.

## Methods

- Model: qwen2.5:7b-instruct Q4_K_M (Apache 2.0) through Ollama 0.32.1, a private server on 127.0.0.1:11487, weights layer sha256 2bada8a7450677000f678be90653b85d364de7db25eb5ea54136ada5f3933730. JSON output mode, temperature 0, seed 0, context window 8,192 tokens, at most 256 output tokens. One call per question, one gzip receipt per call (kept in `private/runs/`, since prompts quote 3GPP text from an unlicensed repository); decisions without quotes go to `results/runs/<run id>/decisions.jsonl`.
- Arms (prompts in `src/study/agent.py`):
  - cite: chunks, abbreviations, question, options; answer only with an option number, a chunk number and a sentence copied from that chunk, or abstain.
  - forced: same evidence, must pick an option (the paper's setting).
  - nocontext: question and options only, must pick an option.
- Citation rule (cite arm): the quote, after NFKC normalisation, lower-casing, quote-mark removal and whitespace collapsing, must have at least 20 characters and occur verbatim in the cited chunk; a verbatim quote under a wrong chunk number counts as answered and is marked `chunk_mismatch`. Anything else is `unverified`.
- Declined = abstained, unverified or unparsed. Unparsed is reported separately.
- Runs, in priority order: (1) cite, eval, t = 0, seed 0; (2) forced, eval; (3) nocontext, eval; (4) clean rerun of (1) under a new run id; (5) and (6) cite at t = 0.7, seeds 1 and 2.

## Control

The strongest equally informed control is the retriever's own confidence: ColBERT top-1 score for each question, from the same released file the agent reads. The ColBERT rule flags the m lowest-scoring evaluation questions, where m is the number the agent declined (ties broken by mean top-13 score, then question number). H2 compares the two flags at equal m. The nocontext arm controls for answers recalled from pretraining; the forced arm gives a paired accuracy comparison with Phi-2 on identical evidence.

## Primary endpoint

Risk ratio RR = P(Phi-2 wrong | agent declined) / P(Phi-2 wrong | agent answered) on the 326 evaluation questions, from run (1), with a 95% question-bootstrap percentile interval (10,000 resamples, seed 287; Haldane 0.5 added to every cell only when a cell is zero). Numerical target: lower bound above 1.0 and point estimate 1.5 or more.

## Analysis plan

- Independent unit: the question. No clustering is applied: the released files give a source document id only for the 74 errors, so questions cannot be grouped by 3GPP specification for all 326. This is a stated limitation.
- Minimum detectable effect and sample size: n = 326 is every public question outside the slice; it cannot grow. At the slice's decline rate (4 of 40, 10%) and the overall Phi-2 error rate (74 of 366, 20.2%), a simulation (4,000 draws, Katz interval as a fast stand-in for the bootstrap, `scripts/dev_check.py`) gives 80% power for RR of about 2.2: power 31% at RR 1.5, 69% at 2.0, 92% at 2.5 (`results/dev/dev-check-cite-nocontext.json`). At the low end of the decline-rate interval (4%) power at RR 2.0 is 19%, mostly because the 15-decline floor is missed; at the high end (23%) it is 87%. The expected RR if declines track human-labelled retrieval misses is about 2 (in the 122-question sample Phi-2 erred on 11 of 24 misses and 23 of 98 hits, ratio 1.95), so the study is powered for a large effect and may return inconclusive for a moderate one; that is accepted and stated now.
- Floors: at least 15 declined questions for H1 and H2; at least 10 discordant pairs for any McNemar comparison, otherwise counts only.
- Tie: the RR interval lies inside 0.67 to 1.5.
- Decision rule: H1 supported if the lower bound exceeds 1.0; tie as above; otherwise inconclusive. H2 supported if the bootstrap interval of the log-RR difference lies above 0, not supported if it lies below 0, otherwise inconclusive. Fisher's exact test on the 2 x 2 table is reported as a check.
- Inconclusive overall: fewer than 15 declines, or more than 5% unparsed outputs in run (1).
- Seeds: run (1) is deterministic; runs (5) and (6) report RR per seed to show sampling sensitivity. Bootstrap seed 287 throughout.
- Code: `scripts/analyze.py --cohort eval --cite <run 1> --forced <run 2> --nocontext <run 3> --replicate <run 5> --replicate <run 6> --out primary`.

## Secondary measures

- S1: cite coverage (share answered) and selective accuracy (Wilson interval).
- S2: forced and nocontext accuracy; forced minus nocontext with exact McNemar (the paper's ordering).
- S3: forced minus Phi-2 accuracy, paired, with bootstrap interval and exact McNemar, overall and per type: category, release tag (17, 18, other), wh-word (what, which, other), options referring to other options ("all/none/both of the above"), option count (5 or fewer). Holm-adjusted across the 10 type levels. Exploratory.
- S4: per type, cite coverage, cite selective accuracy, and Phi-2 accuracy on cite-answered versus cite-declined questions.
- S5: chunk-mismatch rate among answered cite outputs.
- S6: RR for runs (5) and (6).
- S7: judge audit on the 122 human-labelled questions (judge said found on 20 of 24 human misses).
- S8: prediction-powered recall at k = 13 over all 366 (judge mean over 366 plus the mean human-minus-judge difference over the 122), with its normal 95% interval. Caveat: the 122 hold 34 Phi-2 errors (27.9%) against 20.2% overall, so the sample may not be random.
- S9: among evaluation questions with a human recall label (122 sample and 74 errors), the decline rate for human misses versus hits. Descriptive, because the 74 errors are labelled only because they are errors.

## Costs

Measured on the slice while the GPU was shared: cite 23.1 s per question (median), nocontext 2.3 s. Projected for 326 questions: about 125 minutes each for cite and forced, about 15 minutes for nocontext; runs (1) to (6) about 10.5 hours of heavy-slot time, (1) to (4) about 6.5 hours. No paid service, no network calls during runs.

## Discriminating-power check

Done on the 40-question slice before the seal (`results/dev/`, exposure in `results/exposure-ledger.md`).

- Paper's ordering (context beats options only): with context the model picked the right option on 33 of 40 (cite arm, chosen option before the citation check) against 25 of 40 with options only; 12 questions right only with context, 4 right only without (exact McNemar p = 0.077 at n = 40). Table IV shows a 13 to 25 point gain for every model; a 20-point gain at n = 326 would be resolved.
- Endpoint: the model abstained explicitly on 0 of 40. Under the first citation rule (quote must sit in the cited chunk) 8 of 40 were withheld, but 4 of those 8 quoted text that is verbatim in another of the 13 chunks under a wrong chunk number. Design change made here, before the seal: a verbatim quote found in any of the 13 chunks counts as answered and is marked `chunk_mismatch`. Under the registered rule 4 of 40 are declined (Wilson 95% interval 4% to 23%); Phi-2 was wrong on 2 of these 4 and on 4 of the 36 answered (descriptive only, slice not in the endpoint). Selective accuracy on the 36 answered: 30 of 36.
- Transport failure: the first forced-arm attempt on the slice lost its server after one call (kept as `results/runs/dev-forced-t0` with a note); the runner now stops at the first transport failure.

## Rerun tolerance

Run (4) repeats run (1) from a fresh server start. Tolerance: the cite decision (declined or not, and the chosen option) agrees on at least 97% of the 326 questions (at most 9 differ), the RR point estimate is within 10% (relative) of run (1), and the H1 and H2 verdicts are unchanged. Outside tolerance: both runs are reported and the primary verdict is marked unstable.

## Failure handling

- A crashed or interrupted run keeps its directory and logs; the next attempt uses a new run id and an `AMENDMENT-<n>.md` records why. Results are never overwritten (the runners refuse an existing run id and open every output in exclusive mode).
- No prompt, parser or threshold changes after the seal. A needed change is an amendment with a new seal label, and the original verdict is still reported.
- If the heavy-job lock or the time budget prevents a run, it is listed as unrun with its exact command, never estimated.
- Server errors on a question are recorded as unparsed for that question (counted toward the 5% limit).

## Validation scope

A separate validator should recompute, from `decisions.jsonl` and the released errors file alone, the 2 x 2 tables, both RRs and the matched ColBERT flag; re-check a sample of citations against the receipts; and confirm the cohort is exactly the 326 non-slice questions. It does not re-judge answer correctness beyond option-number equality, and it cannot check the Phi-2 outcomes beyond the released file.

## Unrun

Everything on the evaluation cohort. From `<workspace>/toolkit`, with `PY=../projects/telecom-qa-cite-or-abstain/environment/.venv/bin/python` and `S=../projects/telecom-qa-cite-or-abstain/scripts`:

1. `python3 -m prt heavy -- $PY $S/run_arm.py --arm cite --cohort eval --run-id eval-cite-t0`
2. `python3 -m prt heavy -- $PY $S/run_arm.py --arm forced --cohort eval --run-id eval-forced-t0`
3. `python3 -m prt heavy -- $PY $S/run_arm.py --arm nocontext --cohort eval --run-id eval-nocontext-t0`
4. `python3 -m prt heavy -- $PY $S/run_arm.py --arm cite --cohort eval --run-id eval-cite-t0-rerun`
5. `python3 -m prt heavy -- $PY $S/run_arm.py --arm cite --cohort eval --run-id eval-cite-t07-s1 --temperature 0.7 --seed 1`
6. `python3 -m prt heavy -- $PY $S/run_arm.py --arm cite --cohort eval --run-id eval-cite-t07-s2 --temperature 0.7 --seed 2`
7. `$PY $S/analyze.py --cohort eval --cite eval-cite-t0 --forced eval-forced-t0 --nocontext eval-nocontext-t0 --replicate eval-cite-t07-s1 --replicate eval-cite-t07-s2 --out primary`
8. The same analysis with `--cite eval-cite-t0-rerun --out rerun` for the rerun tolerance.
