# AMENDMENT-2: re-queue a stopped wait, and record "ran" only after the runner starts

Written 2026-12-09 11:57 +0530, before any evaluation-cohort question had been sent to a model. The protocol seal (`results/freeze.json`) and the AMENDMENT-1 seal (`results/freeze-amendment-1.json`) are unchanged and still check. This amendment has its own seal, `results/freeze-amendment-2.json` (label `amendment-2`).

## What happened

- `scripts/a1_chain.sh` was started detached at 10:52:43. Its heavy wrapper for run (1) waited for memory and was stopped from outside at 11:54:11 (exit 143) while still waiting, as the two earlier waits under the sealed runner were. The runner never started: `results/runs/eval-cite-t0-a1` does not exist and no model call was made (log: `results/logs/eval-cite-t0-a1.log`, `results/logs/a1-chain.log`).
- `scripts/a1_finalize.py` then wrote `results/extension-run.json` with `"ran": true`, `"exit_code": 143`, no outputs and 0 receipts. "ran" was wrong: nothing ran. The file is kept unchanged as `results/logs/extension-run.a1-chain-not-started.json` so the gate does not read a false record.
- Over the same period the machine-wide heavy queue was changed several times (admission by live free memory and a declared `PRT_HEAVY_GB`), and waiting wrappers were stopped at those changes so that jobs re-queue under the new rule.

## Change

1. `scripts/a2_chain.sh` runs the AMENDMENT-1 runner (`scripts/run_arm_a1.py`, unchanged) for items 1 to 3 of PROTOCOL.md Unrun, with the same run ids (`eval-cite-t0-a1`, `eval-forced-t0-a1`, `eval-nocontext-t0-a1`). If a heavy wrapper exits non-zero and the run directory does not exist, the runner never started, so the same command is queued again (at most 30 times, each wait logged as `results/logs/<run id>.a2-q<n>.log`). Once a run directory exists, a non-zero exit stops the chain and the failure is kept, as before.
2. The chain declares `PRT_HEAVY_GB=6` (the 4-bit 7B model at an 8,192-token context on the shared server) so the queue can admit it by memory.
3. `scripts/a2_finalize.py` writes `results/extension-run.json` as `scripts/a1_finalize.py` does, but sets `"ran"` from whether `results/runs/eval-cite-t0-a1/meta.json` exists (the sealed runner writes it before the first model call).
4. `tests/test_a2.py`: the record says not ran with no cohort run directory, and ran once the runner has written meta.json.

## What does not change

Everything listed under "What does not change" in AMENDMENT-1.md, the AMENDMENT-1 runner and its retry rule, the registered analysis (`scripts/analyze.py --out primary`), and the order of runs.
