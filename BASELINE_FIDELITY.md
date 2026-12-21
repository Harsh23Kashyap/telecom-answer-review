# BASELINE_FIDELITY

Reported, Ours and Tolerance were written on 2026-12-09 before `scripts/baseline_rescore.py` and the development-slice model runs were executed. The reading stage had already counted some of these numbers with a throwaway diagnostic (recorded in CONTINUATION.md), so the re-scoring tolerances below are not blind for those rows; the local-model rows are.

## Reported

Paper: arXiv:2408.10808 v2 (Globecom Workshops 2024).

| Row | Paper figure | Where |
|---|---|---|
| R1 | ColBERT binary recall at k = 13, human: 98 of 122 (80.3%) | Table I |
| R2 | BM25 binary recall at k = 13, human: 94 of 122 (77.1%) | Table I |
| R3 | GPT-4o-mini judge: an answer-bearing chunk in the top 13 for 96.99% of 366 | Sec. IV-A3 |
| R4 | Phi-2 system accuracy on the 366 public questions: 80.3% | Table IV(a) |
| R5 | Phi-2 errors by category: overview 9 (of 63), specifications 65 (of 303) | Table VII |
| R6 | Binary recall in the 122 sample: 24 misses, 98 hits; in the Phi-2 error set: 37 misses, 37 hits | Table VIII |
| R7 | Accuracy with context, abbreviations and options, other models: 83.3% to 86.6%; options only: 55.2% to 71.6% | Table IV(a), IV(b) |

## Ours

- R1 to R6: released-output replay. `scripts/baseline_rescore.py` is written fresh for this package (the upstream scripts are unlicensed and not run). It reads the released JSON files at commit 8d45393 (hashes in `environment/inputs.json`) and counts. No model is run. Phi-2 accuracy is derived as 1 minus (listed errors / 366).
- R7: actual local execution on the 40-question development slice only. qwen2.5:7b-instruct Q4_K_M through Ollama 0.32.1, temperature 0, seed 0, on the same released top 13 ColBERT chunks with abbreviation expansion (forced arm) and with options only (nocontext arm). Differences from the paper: a different and larger model than Phi-2, no fine-tuning, JSON output, and abbreviation matching reimplemented from the paper's description. This row checks that the local stand-in reproduces the paper's ordering (context beats options only), not a paper number.

## Tolerance

- R1, R2, R3, R5, R6: exact count equality (0 questions difference).
- R4: the released errors file is expected to give 292 of 366 (79.8%), 2 questions below the 80.3% in Table IV; this was already seen in the reading stage. Tolerance: the file count must be exactly 292; the 2-question gap to Table IV is recorded as a known discrepancy and both numbers are reported.
- R7, sanity band fixed in advance: forced-arm accuracy on the 40 development questions between 60% and 95%, and forced minus nocontext accuracy above 0 points (the paper's ordering, where every model in Table IV gains 13 to 25 points from context). If the gain is not positive, the design changes before the seal.

## Verdict

Filled 2026-12-09 after the runs. Outputs: `results/baseline/rescore.json` (released-output replay) and `results/dev/dev-check-cite-nocontext.json` (actual local execution, slice only).

| Row | Ours | Verdict |
|---|---|---|
| R1 | 98 of 122 | exact |
| R2 | 94 of 122, same 122 questions as R1 | exact |
| R3 | 355 of 366 = 96.99% | exact |
| R4 | 292 of 366 = 79.8% from the errors file | within the stated tolerance (file count exactly 292); 2 questions below Table IV's 80.3%, equal to the Fig. 2 value at k = 13; both reported |
| R5 | overview 9 of 63, specifications 65 of 303 | exact |
| R6 | sample 24 misses and 98 hits; error set 37 and 37 | exact |
| R7 | see below | ordering reproduced in direction; forced arm not yet run |

R7 detail. The forced arm on the slice did not complete before the seal: the first attempt lost its Ollama server after one call (`results/runs/dev-forced-t0`, kept with a note), and the repeat (`dev-forced-t0-r2`) was still waiting for a heavy-job slot at 02:04 and was cancelled at 02:06 without starting, so no `dev-forced-t0-r2` directory exists. In its place the ordering check uses the cite arm's chosen option, which sees the same chunks, abbreviations and options as the forced arm: 33 of 40 (82.5%, inside the 60% to 95% band) against 25 of 40 with options only (62.5%), a gain of 20 points with 12 questions right only with context and 4 right only without (exact McNemar p = 0.077). This substitution is a deviation from the Ours line above and is recorded here rather than hidden. The forced arm on the slice remains unrun: `cd <workspace>/toolkit && python3 -m prt heavy -- ../projects/telecom-qa-cite-or-abstain/environment/.venv/bin/python ../projects/telecom-qa-cite-or-abstain/scripts/run_arm.py --arm forced --cohort dev --run-id dev-forced-t0-r3`.

Additional context, not a paper figure: the 122 human-labelled questions contain 34 Phi-2 errors (27.9%) against 74 of 366 (20.2%) overall.
