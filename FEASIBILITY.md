# FEASIBILITY

Checked 2026-12-09 on an Apple M4 Pro (14 cores, 48 GB, macOS 26), sharing the GPU with other jobs.

## Tools

| Tool | Version | How installed |
|---|---|---|
| Python | 3.13.14 (Homebrew) | already present |
| uv | 0.11.31 (Homebrew) | already present |
| numpy, scipy, pytest | 2.2.6, 1.15.3, 8.4.1 | `cd environment && UV_PYTHON=/opt/homebrew/bin/python3.13 uv lock && UV_PROJECT_ENVIRONMENT=.venv uv sync --python /opt/homebrew/bin/python3.13` |
| Ollama | 0.32.1 (Homebrew) | already present; server started per run on 127.0.0.1:11487 |
| curl | system | one call per question, wrapped by `prt.integrity.run_with_receipt` |

Lockfile: `environment/uv.lock` (9 packages). No npm packages, no release binaries beyond Ollama.

## Pinned inputs

- Released files: https://github.com/Alexgichamba/itu_qna_challenge at 8d45393c0f7de103cdb6c21d55a4dc74dc8ec458, shallow clone in `private/upstream` (no LICENSE, so not copied into public files). sha256 of the 11 files used: `environment/inputs.json`; checked by every loader.
- Model: qwen2.5:7b-instruct-q4_K_M in the shared Ollama store (`cache/ollama-models`), manifest sha256 845dbda0ea48ed749caafd9e6037047aa19acfcfd82e704d7ca97d631a0b697e; weights layer re-hashed on 2026-12-09 and equal to its digest 2bada8a7...3730 (4,683,073,952 bytes). License layer: Apache 2.0.
- Not used: the 554-document Zindi corpus (needs a personal token), the authors' LoRA adapter and fine-tuned GTE (no license declared; the GTE loader needs `trust_remote_code`).

## Preflight

- `tests/`: 20 passed (`environment/.venv/bin/python -m pytest -q tests`) on the sealed code, including the seal check, the no-overwrite check and the stop-on-transport-failure check.
- Released-output replay: all exact (see BASELINE_FIDELITY.md).
- Local model, development slice, cite arm, temperature 0: 40 of 40 calls returned HTTP 200 and valid JSON; median 23.1 s per question (prompt about 1,600 to 2,100 tokens) while a second Ollama server from another job used the same GPU. Prompt evaluation ran at 126 to 144 tokens per second.
- Heavy-job queue: on 2026-12-09 at about 01:45 all four heavy slots were taken and about ten jobs were waiting, so wall-clock time for later runs depends on the queue.

## Compute estimate for the sealed runs

At the measured 23 s per question: cite and forced arms about 125 minutes each on 326 questions; nocontext about 15 minutes (2.3 s per question measured on the slice). Runs (1) to (6) in PROTOCOL.md: about 10 to 11 hours of heavy-slot time under contention, less if the GPU is free. Runs (1) to (4) are the minimum for the primary endpoint and the rerun tolerance (about 6.5 hours). Disk: receipts and payloads about 30 KB per question, under 70 MB in total.
