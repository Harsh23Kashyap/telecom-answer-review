# src

`study/` is the sealed package for the stand-in agent and its analysis.

- `data.py`: loaders for the authors' released files, checked against `environment/inputs.json` (set `STUDY_UPSTREAM_DATA` to the clone's `data/`).
- `abbrev.py`: abbreviation expansion as the paper describes it, written from the description.
- `agent.py`: prompts, output parsing and the verbatim-quote check for the cite, forced and options-only arms.
- `ollama.py`: one receipt per model call, and a private server for the original runner.
- `analysis.py`, `stats.py`: the 2 x 2 tables, risk ratios with question-bootstrap intervals, exact tests and prediction-powered recall.

Every file here is in `results/freeze.json`; any change is an amendment with a new seal.
