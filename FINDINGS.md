# Findings

Paper: Gichamba, Idris, Ebiyau, Nyberg and Mitamura, "ColBERT Retrieval and Ensemble Response Scoring for Language Model Question Answering", IEEE Globecom Workshops 2024 (arXiv:2408.10808). Released files: github.com/Alexgichamba/itu_qna_challenge at commit 8d45393. First written 2026-12-09; rewritten 2026-12-16 after the review round and AMENDMENT-4. Protocol: PROTOCOL.md, locally hash-sealed, with AMENDMENT-1 to AMENDMENT-4.

The decline rule throughout is a verbatim string match: an output counts as answered when it quotes 20 or more characters found in any of the 13 chunks, even under the wrong chunk number. It is not a check that the quote supports the answer.

## Lead result: how much of Phi-2's error retrieval accounts for

Sealed in AMENDMENT-4 as a non-blind test, computed from released files only (no model calls).

- The paper reads Table VIII as "for half of the questions where the Phi-2 QA system failed, no relevant passage was found", so "the main bottleneck in our system is the retrieval pipeline". The count reproduces: 37 of the 74 released Phi-2 errors carry a human "miss" label.
- That share is not the share a perfect retriever would remove, because correct answers also have misses: 13 of the 88 correct questions in the 122-question human sample (14.8%) had a miss. Phi-2 was wrong on an estimated 46% of questions with a miss and 13% of questions with a hit, a risk ratio of 3.57.
- Attributable fraction of Phi-2's errors to retrieval misses: 0.36, 95% interval 0.22 to 0.50 (stratified bootstrap, 10,000 draws, resampling stream 287). The share falls below one half in 98.0% of draws. The second implementation in `validate/validate_amendment4.py` gives 0.36 (0.22 to 0.50) and 97.8%.
- With the 122-question sample's own labels in place of the error file's, the fraction is 0.17 (0.01 to 0.35). The two human label sets disagree on 8 of the 34 sample errors (7 are a hit in the sample and a miss in the error file), so the estimate depends on which labels are used.
- Retrieval misses go with a 3.57-fold error risk and account for about a third of errors, where the raw share suggests half. The study does not measure the other causes, so it cannot say whether retrieval is still the largest single one. The causal reading assumes a question whose miss were fixed would then err at the hit rate.

The paper's counts stand. It reports the share of errors that have a miss; this reports the share a miss explains, which is a different estimand.

## Primary result: AMENDMENT-4, 8 new seeds

AMENDMENT-4 was sealed (`results/freeze-amendment-4.json`, 02:14:24 on 16 December) before any new decode. It reran the cite arm on the same 326 questions with 8 new seeds (3 to 10) at temperature 0.7, after the t = 0 decode and seeds 1 and 2 had been seen; that exposure is stated in the amendment.

- Primary quantity: the per-seed difference, agent minus ColBERT top-1 rule, in log risk ratio at matched flag count, averaged over the 8 seeds. Mean 0.024, 95% question-by-seed bootstrap interval -0.556 to 0.637 (10,000 draws). As a ratio of risk ratios: 1.02 (0.57 to 1.89).
- Under the sealed rule this is inconclusive: the interval spans 0 and is wider than the tie band (log 0.67 to log 1.5, about -0.40 to 0.41). The agent has not been shown to flag Phi-2's errors better or worse than the free ColBERT top-1 score.
- Every per-seed difference interval spans 0; the point differences run from -0.16 to 0.24.
- Beside it, the agent's own flag: the 8 seeds declined 41 to 57 questions each (370 of 2,608 decisions). Phi-2's risk ratio on declined against answered questions ranged from 1.45 to 2.25 by seed, and 3 of 8 seeds (7, 9 and 10) met the sealed target (lower bound above 1.0, point 1.5 or more): 2.25 (1.37 to 3.44), 1.86 (1.07 to 2.94) and 1.80 (1.003 to 2.86). The geometric-mean risk ratio over the 8 seeds is 1.72 (1.05 to 2.57). Baseline: Phi-2 was wrong on 68 of the 326 questions (20.9%).
- Agreement across seeds: 19 questions were declined by all 8 seeds and 94 by at least one.
- Secondary, all 10 seeds at 0.7 (adding seeds 1 and 2): mean difference -0.033 (-0.602 to 0.552), ratio 0.97 (0.55 to 1.74), geometric-mean risk ratio 1.62 (0.997 to 2.41), 3 of 10 seeds meeting the target; 13 questions declined by all 10 and 120 by at least one.

Pooled over seeds, the questions the agent declines carry Phi-2 errors at a higher rate than the ones it answers. The retriever's lowest scores do as well at the same count, and most single seeds do not clear the sealed target.

Evidence label: actual local execution (`results/extension-run-amendment-4.json`, chain exit 0 at 07:42:50); separately implemented local validation re-derived 3,260 of 3,260 decisions over seeds 1 to 10 and rejected 12 of 12 planted corruptions (`results/amendment-4-validation.json`); a rerun of seed 3 from a fresh venv matched 326 of 326 decisions on the same warm shared server (`results/rerun-amendment-4.json`).

## The temperature 0 decode, in context

The protocol's first primary run (`eval-cite-t0-a1`, temperature 0, seed 0) declined 42 of 326: 11 explicit abstentions and 31 quotes not found verbatim in any of the 13 chunks (0 unparsed). Phi-2 was wrong on 15 of the 42 declined (35.7%) and 53 of the 284 answered (18.7%), a risk ratio of 1.91 (95% interval 1.09 to 3.00; Fisher p = 0.015). That decode met the sealed target, but it is 1 of 11 cite-arm decodes: seeds 1 and 2 at 0.7 gave 1.06 (0.53 to 1.74) and 1.54 (0.90 to 2.42), and with the 8 AMENDMENT-4 seeds, 4 of the 11 decodes meet the target. Temperature and seed changed together, so this does not say whether temperature itself moves the result. Against the ColBERT rule at the same count the t = 0 difference was 0.18 (-0.51 to 0.89).

Agent: qwen2.5:7b-instruct Q4_K_M through Ollama 0.32.1, context 8,192 tokens. It is an open stand-in, not the Apple agent named in the SOP, and it is a different and larger model than Phi-2. It read the top 13 chunks of the released retrieval file; those lists match the Phi-2 context in the error file for 67 of the 74 errors (6 more are the same set reordered, 1 shares 12 of 13).

## Control beside it

The control is the retriever's own confidence from the same released file: flag the questions with the lowest ColBERT top-1 score, as many as the agent declined. At t = 0 it flags 13 Phi-2 errors among 42 (31.0%, against 55 of 284 unflagged, 19.4%), a risk ratio of 1.60; the two flags share 10 of their 42 questions. Across the 8 AMENDMENT-4 seeds the ColBERT rule's risk ratio ran from 1.60 to 1.81 and it flagged 13 to 18 errors, against 13 to 18 for the agent, with 10 to 16 questions shared. Only the top-1 score was tested as a control, so this is not shown to be the strongest one available.

## Secondary results on the 326 questions (t = 0 runs)

- Cite arm: 284 of 326 answered (87.1%); 231 of those 284 correct (81.3%, Wilson 95% interval 76.4% to 85.4%).
- Forced arm (must pick an option, same retrieval file; a different model from the paper's, 4-bit, no LoRA, reimplemented abbreviations, a different prompt): 258 of 326 right (79.1%, 74.4% to 83.2%). Phi-2 is also right on 258, but not on the same questions: both right 220, forced only 38, Phi-2 only 38, both wrong 30. Exact McNemar p = 1.0; difference 0.0 points (95% interval -5.2 to 4.9). Read as the PROTOCOL text is written (see Validation), the forced count is 257, with 38 against 39.
- Options only, no chunks: 201 of 326 (61.7%, 56.3% to 66.8%). With chunks the model was right on 82 questions it missed without them and wrong on 25 it got without them (exact McNemar p = 2.9e-8). This repeats the ordering in the paper's Table IV, where every model gains 13 to 25 points from context. The comparison measures the gain from context; it does not separate recall from pretraining.
- Forced arm against Phi-2 by question type (category, release tag, wh-word, options that refer to other options, option count; 12 levels, 30 to 296 questions each): every paired difference has a 95% interval that contains 0 and every Holm-adjusted McNemar p is 1.0. No type-level difference was detected; that is not evidence the two are equal.
- Within-model check (post hoc): with the outcome set to the same model's forced-arm error, the model was wrong on 14 of 42 declined against 54 of 284 answered, risk ratio 1.75 (0.97 to 2.77), Fisher p = 0.042. The interval includes 1.
- Release tag, descriptive (post hoc, no interval): 13 of the 15 Phi-2 errors the t = 0 agent flagged are Release 17 questions. On Release 17, Phi-2 was wrong on 13 of 25 declined against 23 of 109 answered; on Release 18, 1 of 14 against 24 of 125. The corpus is Release 18. The split rests on 14 declined Release 18 questions.
- Chunk mismatch (S5): 50 of the 284 answered outputs quoted text verbatim from a different chunk than the one they cited, and the rule counts them as answered.
- Declines against human recall labels (S9, descriptive): of 145 evaluation questions with a human label, the agent declined 9 of 39 retrieval misses (23.1%) and 12 of 106 hits (11.3%). The predicted mechanism, declines concentrated on missing text, is not supported: 30 of the 39 misses were answered. The labels are error-enriched (the 74 errors carry labels because they are errors), and 7 cohort questions have conflicting labels in the two human files (8 over all 366); the sample label was used.
- Shared declines across the three earlier cite decodes (t = 0, seeds 1 and 2; 42, 55 and 58 declines): 15 questions declined by all three and 101 by at least one.

## Reproduction of the paper's numbers

Released-output replay, counted fresh from the released files (the upstream scripts have no license and were not run):

- Table I: ColBERT binary recall at k = 13, 98 of 122 (80.3%); BM25, 94 of 122 (77.1%), on the same 122 questions. Exact.
- Section IV-A3: the GPT-4o-mini judge finds an answer-bearing chunk in the top 13 for 355 of 366 (96.99%). Exact.
- Tables VII and VIII: Phi-2 errors 9 of 63 overview and 65 of 303 specifications questions; 24 misses and 98 hits in the 122 sample; 37 and 37 in the error set. Exact.
- Table IV: the released Phi-2 errors file gives 292 of 366 (79.8%), 2 questions below the table's 80.3%. The 79.8% equals the paper's Fig. 2 value at k = 13, which is the k the agent reads. The file count is used throughout, so the outcome is the error-file outcome. If the 2 extra file errors sat among the t = 0 declines, the risk ratio would be 1.66 (0.87 to 2.66); if among the answered, 1.99 (1.14 to 3.14).
- Falcon: the released Falcon file gives 222 of 366 (60.7%) against Table IV's 60.1%. Not used in any endpoint.

## Recall judge audit (secondary)

- On the 122 human-labelled questions the judge said "found" on 20 of the 24 human-confirmed misses and on 98 of 98 hits.
- The 122 hold 34 Phi-2 errors (27.9%) against 74 of 366 (20.2%) overall, so the sample is not balanced on error status. Poststratified by Phi-2 error status (weights 74 and 292 of 366), with the 122 bootstrapped inside the 366, prediction-powered recall at k = 13 is 81.0% (95% interval 74.1% to 87.5%). Treating the 74 errors as a census (all human-labelled, recall 50.0%) and correcting only the correct stratum gives 77.0% (70.2% to 83.3%).
- For comparison: 97.0% from the judge alone and 80.3% from the 122 human labels alone. The correction adds little over the human labels, because the judge says "found" on 118 of the 122.

## Validation and rerun

- The first validation failed on 2 of 978 re-derived decisions (`results/extension-validation.json`). The validator was written from the PROTOCOL text, and the sealed parser does two things that text leaves out: it trims " .;:," from both ends of the quote and the chunk, and it takes the first integer in the answer field. Question 9457 (a quote ending in a period the chunk lacks) and question 8901 (an answer given as the list [1, 2, 3, 4, 5]) differ. AMENDMENT-3.md writes the two details out with no change to code or outputs. The second record (`results/amendment-3-validation.json`) passed 58 of 58 checks and rejected 9 of 9 planted corruptions, and its rule re-derives 978 of 978 decisions equal to decisions.jsonl over the cite, forced and options-only arms. Both rules were written after the sealed parser was read.

| Measure (n = 326, t = 0) | Sealed parser (reported) | PROTOCOL text as written |
|---|---|---|
| Declined | 42 (11 abstained, 31 unverified, 0 unparsed) | 43 (11, 31, 1) |
| Phi-2 wrong among declined | 15 of 42 | 15 of 43 |
| Phi-2 wrong among answered | 53 of 284 | 53 of 283 |
| Risk ratio, 95% interval | 1.91 (1.09 to 3.00) | 1.86 (1.07 to 2.93) |
| H1 at t = 0 | target met | target met |
| Forced arm right | 258 of 326 | 257 of 326 |

- AMENDMENT-4 validation: the second implementation re-derived every decision of seeds 1 to 10 from the receipts (3,260 of 3,260 equal), recomputed the 8-seed mean difference (0.024, its own resampling stream giving -0.568 to 0.629) and rejected 12 of 12 planted corruptions, each listed with the checks that caught it.
- Reruns: the t = 0 rerun of all three arms from a fresh environment (uv sync --frozen --no-cache, Python 3.13.14, numpy 2.2.6, scipy 1.15.3) gave 326 of 326 identical decisions in each arm (`results/rerun.json`), and the seed 3 rerun in a fresh venv gave 326 of 326 (`results/rerun-amendment-4.json`; the venv was deleted after). Both ran on the same warm shared Ollama server with its prompt cache and 2-request batching on, not the fresh server start the protocol names, so they confirm the computation and not decode drift on a cold server.

## Errata from the review round

- Holm: PROTOCOL S3 says 10 type levels; 12 were used. Every Holm p is 1.0 under either count.
- R7 (BASELINE_FIDELITY.md, sealed in place, says "forced arm not yet run"): the slice forced arm `dev-forced-t0-a1` has now run with the sealed runner and gives 35 of 40 (87.5%, Wilson 73.9% to 94.5%), inside the 60% to 95% band; options only 25 of 40; 12 against 2 discordant, exact McNemar p = 0.013.
- R4's tolerance was set after the 292 had been seen, so it is a retrospective check.
- Clustering: the retrieval file's chunk fields are doc_text, rank and score, with no document field, so no cluster bootstrap by 3GPP document is possible. A proxy (questions sharing an identical top-1 chunk) gives 321 clusters for 326 questions and a t = 0 interval of 1.10 to 3.03; it is nearly all singletons and adds little.
- Wording withdrawn from the 10 December text: "cite-or-abstain agent" (the rule is a string match), "the same 13 released ColBERT chunks" (67 of 74 checked), "the paper's setting" for the forced arm, "under sampling the result does not hold" (two intervals containing 1 mean the effect was not shown, not that it is absent), "does not beat" for H2 (it has not been shown to beat), "partly borne out" for S9 (not supported) and "puts an interval on the corrected value" for the recall audit.

## What failed

- The AMENDMENT-4 primary is inconclusive: no gain or loss against the ColBERT top-1 rule was shown over 8 seeds.
- 5 of 8 new seeds, and 7 of all 11 cite-arm decodes, miss the sealed target for H1.
- The predicted mechanism (declines concentrated on retrieval misses) did not appear.
- The first validation record failed on 2 of 978 decisions; the t = 0 verdict holds under both readings.
- Earlier attempts that never reached a model are kept with their logs: three queued waits stopped from outside, and one finalize step that wrote `"ran": true` with no outputs (kept unchanged as `results/logs/extension-run.a1-chain-not-started.json`).

## Limits

- One stand-in model, 4-bit, 7B parameters, no fine-tuning, and a decline rule that checks only that a quoted string occurs. Phi-2 itself was not rerun: its outcomes come from the released errors file. Retrieval was not rerun (the 554-document Release 18 corpus is on Zindi behind an account and was not fetched).
- The agent's declines and Phi-2's errors come from different models, so their association may reflect shared question difficulty; it does not show that either model catches its own mistakes.
- n = 326 cannot grow. At this n the 8-seed interval on the difference is still about 1.2 log units wide, so a modest real difference from the ColBERT rule would not be detected.
- Questions are treated as independent; the released files carry no document id for clustering.
- The attributable fraction is post hoc and non-blind, and it moves from 0.36 to 0.17 with the choice of human labels.
- The type-level comparisons are exploratory and Holm-adjusted; the release-tag pattern is post hoc and descriptive.

## Unrun

- A rerun on a cold Ollama server, as the protocol names it: it needs the shared server restarted, which this package may not do. When the orchestrator gives a fresh server window, change the run id suffix in `scripts/a4_rerun.py` from `-rerun` to a new one (for example `-coldrerun`, and the matching `NEW` path in `validate/rerun_a4_chain.sh`), then run `/bin/zsh -f validate/rerun_a4_chain.sh 3` from the package folder. As written the chain finds the existing seed 3 rerun and only compares it.
- The paper's 2,000-question private set (answers not released), any rerun of Phi-2 or of ColBERT retrieval, and the Falcon scorer (needs `trust_remote_code`).
