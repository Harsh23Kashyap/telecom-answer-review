# AMENDMENT-4: eight more cite-arm seeds at temperature 0.7, and a primary that compares the agent with ColBERT at matched coverage

Written 2026-12-16 before any of the new decodes. The seals in `results/freeze.json`, `results/freeze-amendment-1.json` and `results/freeze-amendment-2.json` are unchanged and still check; AMENDMENT-3 changed no code. This amendment has its own seal, `results/freeze-amendment-4.json` (label `amendment-4`).

## What is already known (this amendment is not blind)

Three cite-arm decodes on the 326 evaluation questions exist and have been read:

| Run | Declined | RR (95% question bootstrap) | Agent minus ColBERT log RR (95%) |
|---|---|---|---|
| t = 0, seed 0 (`eval-cite-t0-a1`, the registered primary) | 42 | 1.91 (1.09 to 3.00) | 0.18 (-0.51 to 0.89) |
| t = 0.7, seed 1 (`eval-cite-t07-s1-a1`) | 55 | 1.06 (0.53 to 1.74) | -0.44 (-1.14 to 0.15) |
| t = 0.7, seed 2 (`eval-cite-t07-s2-a1`) | 58 | 1.54 (0.90 to 2.42) | -0.08 (-0.72 to 0.54) |

Only the first meets the registered target, and PROTOCOL.md gives no rule for how the replicates bear on the verdict. A 10-model review (10 December) asked for more seeds and for a primary that asks the useful question directly: does the agent's decline flag Phi-2's errors better than the ColBERT top-1 score already does, once the two flag the same number of questions? The new seeds are 3 to 10. Seeds 1 and 2 enter only the secondary pooled summary, because their results were seen before this amendment.

## Change

1. New decodes. `scripts/a4_run.py` runs the sealed cite arm (prompt, payload, parser and decision fields of `src/study/agent.py`, `src/study/ollama.py` and `scripts/run_arm.py`) at temperature 0.7 with Ollama seeds 3, 4, 5, 6, 7, 8, 9 and 10, run ids `eval-cite-t07-s<seed>-a4`, on the same 326 questions, model, weights, context window (8,192) and output limit (256). Requests go to the shared server at 127.0.0.1:11434 with the AMENDMENT-1 identity check (version 0.32.1, pinned manifest) and retry rule; the runner starts, stops and restarts nothing.
2. Resumable per seed and per question. A restart under the same seed keeps every earlier file, skips questions already in `decisions.jsonl` and appends the rest. A question whose payload already exists (a call interrupted mid-flight) is sent again under `<question>.resume<attempt>.json`, so no first output is overwritten. Each start writes `attempt-<n>.json` with the server identity. A transport failure after the AMENDMENT-1 retries writes `failed-<attempt>.json` and the chain resumes the same seed (at most 30 tries per seed).
3. `scripts/a4_chain.sh` runs the 8 seeds in order through `python3 -m prt heavy` with `PRT_SHARED_MODEL=1` and `PRT_HEAVY_GB=6`, using a uv venv built from `environment/uv.lock` outside `environment/` (`private/a4-env/.venv`), then `scripts/a4_analyze.py`, then `scripts/a4_finalize.py`, which writes `results/extension-run-amendment-4.json`. The earlier `results/extension-run.json` is a first record and is not touched.
4. `tests/test_a4.py`: resume paths, seal refusal, seed list, decision rule, bootstrap sanity, finalize record.

## AMENDMENT-4 primary

For seed s, let m_s be the number of questions the agent declined (abstained, unverified or unparsed, the sealed rule). The ColBERT control flags the m_s questions with the lowest ColBERT top-1 score (the sealed `analysis.colbert_flag` tie rule). The per-seed quantity is D_s = log RR(agent flag) minus log RR(ColBERT flag), with RR as in PROTOCOL.md (Phi-2 error rate among flagged over the rest, Haldane 0.5 only when a cell is zero).

- Primary estimate: the mean of D_s over the 8 new seeds.
- Interval: 95% percentile interval from a question-by-seed bootstrap, 10,000 draws, generator seed 287. Each draw picks 326 question indices and 8 seed indices with replacement and averages D_s over the drawn seeds on the drawn questions (each seed's flags held fixed, as in the sealed H2 bootstrap).
- Decision rule: agent better than ColBERT if the lower bound is above 0; ColBERT better if the upper bound is below 0; tie if the interval lies inside log(0.67) to log(1.5), the PROTOCOL.md tie band; otherwise inconclusive.
- Reported beside it: per-seed RR with its PROTOCOL.md interval and H1 verdict, the share of the 8 seeds meeting the registered target (lower bound above 1.0 and point 1.5 or more), the geometric mean RR over seeds with the same two-way interval, per-seed decline counts, and the number of questions declined by every seed and by at least one.
- Secondary: the same summary over 10 seeds at t = 0.7 (seeds 1 and 2 added). Not blind.
- The t = 0 run stays the registered PROTOCOL.md primary and is reported unchanged; this amendment adds a comparison across 8 sampled decodes beside it and does not replace it.

## Attributable fraction for "retrieval is the main bottleneck" (no model calls, non-blind)

The paper attributes about half of Phi-2's public-set errors to retrieval misses (Table VIII). The share of errors with a miss is not the share that a perfect retriever would remove. The attributable fraction is AF = P(miss | error) x (1 - 1/RR_miss), with RR_miss = P(error | miss) / P(error | hit). P(miss | error) comes from the human labels on the 74 errors (`phi2_human_evaluations.json`), P(miss | correct) from the correct questions in the 122-question human sample, and P(error) = 74/366; Bayes' rule gives the two conditional error rates. Interval: stratified bootstrap (errors and correct sample questions resampled separately), 10,000 draws, seed 287. The component counts were read before this amendment (PROTOCOL.md cites 11 of 24 misses and 23 of 98 hits), so the test is non-blind and post hoc. AF reads causally only under the assumption that a question with a fixed miss would then err at the hit-question rate.

## What does not change

Everything under "What does not change" in AMENDMENT-1.md, the AMENDMENT-1 retry rule, the PROTOCOL.md primary, its verdict and its analysis, and the AMENDMENT-3 reading of the parser. PROTOCOL.md and AMENDMENT-1 to 3 are not edited.

## Known differences

- The shared server batches up to 2 requests (`OLLAMA_NUM_PARALLEL=2`) and keeps its prompt cache, so a seed's outputs may depend on what else is queued; a clean rerun of at least one seed is owed by the validate stage and its agreement is reported, not assumed.
- Temperature and seed change together relative to the t = 0 run, so a gap between t = 0 and t = 0.7 is not attributed to either alone.
