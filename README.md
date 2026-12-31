# Retrieval misses and quote-or-abstain declines on released TeleQnA ColBERT outputs

[Open the website](https://harsh-telecom-answer-review.dhruv249983.chatgpt.site) · [Browse the source](https://github.com/Harsh23Kashyap/telecom-answer-review)

**Project guide:** [Results and limitations](FINDINGS.md) · [Study plan](PROTOCOL.md) · [Website setup](website/README.md)

A reproduction and two extensions of Gichamba, Idris, Ebiyau, Nyberg and Mitamura, "ColBERT Retrieval and Ensemble Response Scoring for Language Model Question Answering", IEEE Globecom Workshops 2024 (arXiv:2408.10808, DOI 10.1109/GCWkshp64532.2024.11100297). The paper answers multiple-choice telecom questions (TeleQnA, 3GPP standards) with ColBERT retrieval over the challenge organisers' 554 Release 18 documents and a fine-tuned Phi-2. Its system always picks an option and never abstains.

## Questions

1. The paper reads Table VIII as half of Phi-2's errors having no relevant passage. How much of Phi-2's error does a retrieval miss account for, once misses on correct answers are counted too?
2. If an answering agent may only answer with a quote found verbatim in the retrieved chunks, or decline, do its declines point at the questions Phi-2 gets wrong better than the retriever's own top-1 score does?

## Finding

- Lead, computed from released files only (sealed in AMENDMENT-4 as a non-blind test): 37 of the 74 released Phi-2 errors have a human "miss" label, as the paper says, but so do 13 of the 88 correct questions in the 122-question human sample. Misses account for 0.36 of Phi-2's errors (95% interval 0.22 to 0.50; below one half in 98% of bootstrap draws). With the sample's own labels in place of the error file's, the share is 0.17 (0.01 to 0.35); the two human label sets disagree on 8 of the 34 sample errors, so the size depends on the labels; the direction holds under both. The paper's counts stand; it reports the share of errors that have a miss, and this reports the share a miss explains, a different estimand.
- Primary, AMENDMENT-4 (sealed before decoding): a local agent (qwen2.5:7b-instruct, 4-bit, Ollama 0.32.1) read the same 13 released ColBERT chunks per question on 326 public questions, at temperature 0.7 with 8 new seeds. Agent minus the ColBERT top-1 rule at the same flag count, mean log risk ratio 0.024 (95% question-by-seed interval -0.556 to 0.637), a ratio of risk ratios of 1.02 (0.57 to 1.89): inconclusive under the sealed rule. The agent declined 41 to 57 questions per seed; Phi-2's risk ratio on declined against answered questions ran from 1.45 to 2.25, with a geometric mean of 1.72 (1.05 to 2.57), and 3 of 8 seeds met the sealed target. Phi-2 was wrong on 68 of the 326 questions overall (20.9%).
- The first temperature 0 decode gave a risk ratio of 1.91 (1.09 to 3.00), but it is 1 of 11 cite decodes: seeds 1 and 2 at 0.7 gave 1.06 (0.53 to 1.74) and 1.54 (0.90 to 2.42), and 4 of 11 decodes meet the target.
- The decline rule is a verbatim string match (20 or more characters found in any of the 13 chunks), not a check that the quote supports the answer.
- Limits: one open stand-in model, larger than Phi-2; Phi-2 and retrieval were not rerun (their outcomes come from the released files); n = 326 cannot grow; questions are treated as independent (the retrieval file has no document field, so no document cluster bootstrap); both reruns used the same warm shared model server.

`FINDINGS.md` has every number, failure, erratum and limit. Every displayed number and its JSON pointer: `CLAIMS.md` and `claims.json` (36 claims; `validate/check_claims.py` re-reads them).

## What was reproduced

Released-output replay, counted fresh from the authors' released files (their scripts carry no license and were not run):

- Table I counts: ColBERT recall at k = 13, 98 of 122 (80.3%); BM25, 94 of 122 (77.0%). The counts reproduce. The earlier 77.1% BM25 label is corrected here: 94 / 122 is 77.049%, which rounds to 77.0% at one decimal place. The historical claim ledger retains its original wording.
- The GPT-4o-mini judge figure: 355 of 366 (96.99%). Exact.
- Tables VII and VIII: exact.
- Table IV: the released Phi-2 errors file gives 292 of 366 (79.8%) against the table's 80.3%; 79.8% equals the paper's Fig. 2 value at k = 13. The released Falcon file gives 222 of 366 (60.7%) against Table IV's 60.1%.

## What was extended and measured

- The attributable-fraction test and the 8-seed AMENDMENT-4 run above.
- Three t = 0 arms on the same chunks: quote-or-abstain, forced (must pick: 258 of 326, Phi-2 also 258, with 38 right only for each; exact McNemar p = 1.0) and options only (201 of 326).
- A within-model check: the same model's declines against its own forced-arm errors, risk ratio 1.75 (0.97 to 2.77).
- An audit of the recall judge: it said "found" on 20 of the 24 questions human labels mark as retrieval misses. Poststratified prediction-powered recall over all 366 questions is 81.0% (74.1% to 87.5%), against 97.0% from the judge alone.

## The application

`website/` is a static site that opens on the 366 released Phi-2 outcomes, then the recount of the paper's figures, the retrieval-miss section, a forest of the 11 cite decodes and a question bench: filter by type (including the 19 questions declined by all 8 seeds), read the evidence for a question, pin up to three and export a case file that `website/tools/check_export.py` checks against the site data.

## Historical research commands

The following commands describe the original research environment and require the private licensed-input context. They were not re-executed as new model experiments for publication. For the public saved-output viewer, use the website build below.

```
cd environment && uv sync --frozen && cd ..
environment/.venv/bin/python -m pytest -q tests
environment/.venv/bin/python validate/validate_extension.py --rule amendment-3 --out "$(mktemp -d)/validation.json"
environment/.venv/bin/python validate/validate_amendment4.py --out "$(mktemp -d)/a4-validation.json"
python3 validate/check_claims.py
```

Pass each validator a new `--out` path so the kept records are not overwritten. The baseline and the validators need the authors' released files (`environment/inputs.json` lists them with sha256; the validators read them from `private/upstream/data`, which is not part of the public release). The model runs need a local Ollama server with `qwen2.5:7b-instruct-q4_K_M`; each AMENDMENT-4 seed took 35 to 62 minutes on an Apple M4 Pro with the shared server, and each t = 0 cite run about 2 hours. Commands are in `PROTOCOL.md`, `AMENDMENT-1.md` to `AMENDMENT-4.md` and `HANDOFF.md`; the reruns are `validate/rerun_chain.sh` (t = 0 arms) and `validate/rerun_a4_chain.sh 3` (seed 3).

## Build and preview the site

```
cd website
npm ci
SITE_URL=https://<host>/ npm run build
npm run check
npm run preview
```

## Evidence labels

`released-output replay` for the paper's numbers; `actual local execution` for the model runs; `separately implemented local validation` for the second implementations (3,260 of 3,260 AMENDMENT-4 decisions re-derived, 12 of 12 planted corruptions rejected; the first t = 0 record differed on 3 arm-specific decisions across 2 questions (975 of 978 matched; see the counting correction in `PUBLICATION_NOTES.md`)); `clean rerun` for the fresh-environment reruns (326 of 326 decisions equal in each t = 0 arm and for seed 3, on the same warm shared server); `authored diagnostic` for post hoc counts; `locally QA checked` for the site; [public website](https://harsh-telecom-answer-review.dhruv249983.chatgpt.site) for hosting.

The original claims C20 and C35, findings and Amendment 3 remain preserved. Their summaries conflate two affected questions with three arm-specific decisions. The website explains this beside the original claims; the amended parser still matches all 978 saved decisions.

## Licenses and credits

Our code: MIT (`LICENSE`). Questions: TeleQnA, MIT. Paper: CC BY 4.0. The authors' repository (github.com/Alexgichamba/itu_qna_challenge, commit 8d45393) has no license, so no code or chunk text from it is copied here; only counts and labels are read. Site system: tasteskill 2.5.1 (MIT); design review method: unslop (CC BY 4.0); fonts Fraunces and Figtree (SIL OFL 1.1). Details: `DATA_AND_LICENSES.md` and `THIRD_PARTY_NOTICES.md`.

## Affiliation

This is independent work. It is not affiliated with or endorsed by the paper's authors, Carnegie Mellon University or the TeleQnA maintainers.

## Running the scripts from this repository

The scripts import one helper module, prt.integrity (file hashes and run receipts), which is included in vendor/prt/. Run them from the repository root with PYTHONPATH=vendor, for example `PYTHONPATH=vendor python3 -B scripts/<script>.py`. Where a command above sets PYTHONPATH=../../toolkit, use PYTHONPATH=vendor instead.
