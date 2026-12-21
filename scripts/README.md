# scripts

Entry points, run from the package root with `environment/.venv/bin/python`.

- `baseline_rescore.py`: released-output replay of Table I, the 96.99% judge figure, Table IV Phi-2, Tables VII and VIII. Writes `results/baseline/rescore.json`.
- `dev_check.py`: the pre-seal check on the 40-question development slice (ordering and power).
- `run_arm.py`: the sealed runner for one arm (cite, forced, nocontext). It refuses evaluation runs unless the seal holds and never reuses a run id.
- `run_arm_a1.py`: AMENDMENT-1 wrapper that points the sealed runner at a shared Ollama server on 127.0.0.1:11434.
- `a1_chain.sh`, `a2_chain.sh`, `a1_finalize.py`, `a2_finalize.py`: the AMENDMENT-1 and AMENDMENT-2 chains and the records they write.
- `analyze.py`: registered endpoints for a set of runs (`--out primary`, `rerun`, `replicates`).
- `reparse_run.py`: rebuilds a development run's decisions from its receipts into a new run directory.
- `secondary_s5_s9.py`: secondaries S5 and S9 on the sealed cite run (written after the seal, not sealed).

Files named in `results/freeze.json` are sealed; change them only through a new amendment.

## Fix round 1 (16 December)

- `posthoc_fix_round_1.py`: the post hoc, non-blind no-GPU fixes and the attributable-fraction test; writes `results/analysis/posthoc-fix-round-1.json`.
- `r7_slice_forced.py`: scores the 40-question forced slice run `dev-forced-t0-a1`; writes `results/analysis/r7-slice-forced.json`.
- `a4_run.py`, `a4_chain.sh`: AMENDMENT-4, the sealed cite arm at temperature 0.7 for seeds 3 to 10, resumable per seed and per question, against the shared Ollama server.
- `a4_analyze.py`, `a4_finalize.py`: the 8-seed primary into `results/analysis/amendment-4.json` and the run record `results/extension-run-amendment-4.json`.
- `a4_rerun.py`: the same sealed runner under a `-rerun` run id, used by `validate/rerun_a4_chain.sh`.
