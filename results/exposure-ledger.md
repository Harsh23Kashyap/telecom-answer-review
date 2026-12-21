# Exposure ledger

What was looked at before the seal, so later readers can judge how blind the evaluation is.

| Date | What was seen | Questions | Effect on design |
|---|---|---|---|
| 2026-12-09 (reading stage) | Released Phi-2 outcomes, human recall labels and judge labels, as aggregate counts (Tables I, VII, VIII; 292 of 366; judge 20 of 24 on human misses) | all 366 (released files) | Motivated the hypothesis; these are the paper's own outputs, not results of this study |
| 2026-12-09 (this stage) | `scripts/baseline_rescore.py` output: the same aggregate counts, plus 34 Phi-2 errors among the 122 human-sampled questions | all 366 (released files) | None beyond the reading stage |
| 2026-12-09 (this stage) | Per-question outputs of the local model on the slice: cite (`dev-cite-t0`, reparsed as `dev-cite-t0-v2` under the final citation rule) and nocontext (`dev-nocontext-t0`), temperature 0, seed 0; the forced attempt `dev-forced-t0` produced only transport failures | the 40 development questions only (`data.split`, seed 287) | Led to one design change before the seal: a verbatim quote under a wrong chunk number counts as answered. Also used for the power check |
| 2026-12-09 (this stage) | Phi-2 outcome on the 4 slice questions the agent declined (2 wrong) and the 36 it answered (4 wrong) | 40 development questions | None; reported in PROTOCOL.md as descriptive |
| 2026-12-09 (this stage) | Smoke test of `scripts/analyze.py` on the slice, cite run passed as the forced run (`results/analysis/smoke-dev-cite-as-forced.json`): on the slice the ColBERT rule flagged the same 2 x 2 table as the agent | 40 development questions | None; confirms the analysis code runs |
| 2026-12-09 (this stage) | Nothing from the local model on the 326 evaluation questions | 0 of 326 | |
| 2026-12-09 to 12-10 (execute to final) | Every output of `eval-cite-t0-a1`, `eval-forced-t0-a1`, `eval-nocontext-t0-a1`, their clean rerun, and the t = 0.7 replicates `eval-cite-t07-s1-a1` and `eval-cite-t07-s2-a1` | all 326 | Read by the 10 December review; led to AMENDMENT-4 |
| 2026-12-16 (fix round 1, before the AMENDMENT-4 seal at 02:14:24) | The three cite-run summaries above (declines 42, 55, 58; RR and agent minus ColBERT differences), re-derived by a dry run of `scripts/a4_analyze.py` on seeds 1 and 2 | all 326 | AMENDMENT-4 is not blind to them; seeds 3 to 10 had produced no output |
| 2026-12-16 (after the AMENDMENT-4 seal) | `results/analysis/posthoc-fix-round-1.json`: forced vs Phi-2 paired table, shared declines, poststratified PPI, attributable fraction, within-model endpoint | all 326 or 366 | Post hoc, non-blind; changes no sealed rule |
