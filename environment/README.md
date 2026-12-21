# Environment

Fresh machine setup (macOS on Apple silicon was used; any machine that runs Ollama works).

1. Python 3.13 and uv 0.11 or later. From this directory: `uv sync --python 3.13` (installs the pins in `uv.lock`: numpy 2.2.6, scipy 1.15.3, pytest 8.4.1) into `environment/.venv`.
2. Ollama 0.32.1. Pull the model once into a models directory: `OLLAMA_MODELS=<dir> ollama pull qwen2.5:7b-instruct-q4_K_M`, then check the weights layer digest against `inputs.json` (`sha256:2bada8a7...3730`, 4,683,073,952 bytes; Apache 2.0). Set `MODELS_DIR` in `src/study/ollama.py` to that directory. The runner starts its own server on 127.0.0.1:11487 with `OLLAMA_NOPRUNE=1` and stops it at the end.
3. Released inputs: `git clone https://github.com/Alexgichamba/itu_qna_challenge` and `git checkout 8d45393c0f7de103cdb6c21d55a4dc74dc8ec458`. The repository has no license, so its files are not redistributed here. Point `STUDY_UPSTREAM_DATA` at its `data/` directory. Every loader checks the sha256 values in `inputs.json` and stops on a mismatch.
4. Tests: `environment/.venv/bin/python -m pytest -q tests` (from the package root).

Commands (from the package root):

- Re-score the released outputs: `environment/.venv/bin/python scripts/baseline_rescore.py`
- One arm: `environment/.venv/bin/python scripts/run_arm.py --arm cite|forced|nocontext --cohort dev|eval --run-id <new id> [--temperature 0.7 --seed 1]`
- Endpoints: `environment/.venv/bin/python scripts/analyze.py --cohort eval --cite <id> --forced <id> --nocontext <id> --out <name>`

The corpus of 554 3GPP documents is not needed: the study uses the released top 20 ColBERT chunks per question (`data/Retrieval Results.json`, first 13 used).
