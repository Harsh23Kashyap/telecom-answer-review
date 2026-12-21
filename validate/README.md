# validate

A second implementation, written from PROTOCOL.md and the raw outputs; it imports nothing from `src/` or `scripts/`.

- `validate_extension.py`: re-derives every decision from the receipts, recomputes every registered number and runs 9 planted corruptions. `--rule protocol` follows the PROTOCOL text (the first record, which failed on 2 of 978 decisions); `--rule amendment-3` adds the two parser details in AMENDMENT-3.md (the second record, which passed 58 of 58 checks). Always pass `--out` with a new path so the kept records are not overwritten.
- `compare_rerun.py`: compares the clean rerun with the sealed runs by the registered tolerance and writes `results/rerun.json`.
- `rerun_chain.sh`: the clean rerun in a fresh environment, then the two t = 0.7 replicates.
- `validate_amendment4.py`: AMENDMENT-4. Re-derives every decision of every t = 0.7 seed (1 and 2, and the new 3 to 10) from its receipt, checks membership, order, hashes and options, recomputes per-seed RR and agent minus ColBERT, the 8-seed primary once all 8 are done, and the attributable fraction; 12 planted corruptions. Seeds still running are checked on the decisions written so far.
- `rerun_a4_chain.sh` and `compare_rerun_a4.py`: clean rerun of one AMENDMENT-4 seed in a fresh venv (`private/a4-rerun-env`, removed at the end), compared by the PROTOCOL.md tolerance into `results/rerun-amendment-4.json`. The run itself goes through `scripts/a4_rerun.py`, the sealed runner with a `-rerun` run id.
- `check_claims.py`: re-reads every JSON pointer in `claims.json` and prints the display values it could not match (36 claims, 0 broken on 16 December).
