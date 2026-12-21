# AMENDMENT-1: send the sealed requests to the shared Ollama server

Written 2026-12-09 10:52 +0530, before any evaluation-cohort question had been sent to a model. The protocol seal (`results/freeze.json`, label `protocol`) is unchanged and still checks. This amendment has its own seal, `results/freeze-amendment-1.json` (label `amendment-1`).

## What happened

- PROTOCOL.md Methods registers a private Ollama server on 127.0.0.1:11487 that the runner starts and stops for each run. After the seal (02:05) the machine-wide rule changed: one Ollama server, started by the orchestrator on 127.0.0.1:11434, is shared by every study, and no study starts or stops another one. The sealed runner cannot be used as written without breaking that rule.
- Two queued attempts at run (1) under the sealed runner were stopped from outside while still waiting for a heavy slot, before any run directory or model call existed: queued 07:54:03, stopped 07:58:32 (exit 143); queued 08:05:36, stopped 10:37:36 (exit 143). Logs: `results/logs/eval-cite-t0.attempt2.log`, `results/logs/eval-cite-t0.attempt3.log`, `results/logs/chain.log`. The run id `eval-cite-t0` was never created.
- The shared server is sometimes restarted by other processes. The sealed runner stops at the first transport failure, so a restart during a 2-hour arm would end the arm.

## Change

1. `scripts/run_arm_a1.py` runs the sealed `scripts/run_arm.py` unchanged with three substitutions: the host is 127.0.0.1:11434; the server context starts and stops nothing, and refuses to run unless the server reports version 0.32.1 and the pinned manifest `845dbda0ea48ed749caafd9e6037047aa19acfcfd82e704d7ca97d631a0b697e` for qwen2.5:7b-instruct-q4_K_M (written to `results/runs/<run id>/server-a1.json`); a transport failure (curl error, unreadable reply or a server error field) waits for `/api/version` to answer (15 s polls, 30 minutes at most) and re-sends the identical body, up to 5 retries. Each retry has its own payload and receipt file (`.retryN`) and a line in `results/runs/<run id>/retries.jsonl`. After the last retry the sealed stop applies (`failed.json`, exit).
2. Run ids gain the suffix `-a1`: `eval-cite-t0-a1`, `eval-forced-t0-a1`, `eval-nocontext-t0-a1`.
3. `scripts/a1_chain.sh` runs items 1 to 3 of PROTOCOL.md Unrun in order through `prt heavy`, then `scripts/analyze.py` (sealed, unchanged) with `--out primary`, then `scripts/a1_finalize.py`, which writes `results/extension-run.json` whether the chain finished or failed.
4. `tests/test_a1.py`: identical body re-sent after a refusal, retry stops when the server stays down, wait limit, identity check, refusal without the amendment seal.

## What does not change

Model, weights, prompts, JSON mode, temperature 0, seed 0, context window 8,192, 256 output tokens, citation rule, parser, cohort, bootstrap (10,000 resamples, seed 287), primary endpoint, decision rule, floors and rerun tolerance. A failed request returned no model text, so a retry adds no output and drops none.

## Known difference

The shared server runs with `OLLAMA_NUM_PARALLEL=2`, so a request from this study may be batched with another study's request. llama.cpp batching can change floating-point results, so temperature-0 outputs may differ slightly from a private single-request server. The registered rerun (item 4, same runner) measures this against the 97% agreement tolerance.

## Analysis order

Item 7 of PROTOCOL.md Unrun names the t = 0.7 replicates (items 5 and 6). They are not part of this chain. The analysis is run with the three runs above as `primary`; S6 (replicate RR) is reported as unrun until items 5 and 6 exist, and their analysis is then written under a new output name.
