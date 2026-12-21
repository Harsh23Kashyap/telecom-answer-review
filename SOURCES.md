# Sources

All accessed 2026-12-09.

## Paper

- Gichamba, Idris, Ebiyau, Nyberg, Mitamura, "ColBERT Retrieval and Ensemble Response Scoring for Language Model Question Answering", IEEE Globecom Workshops 2024, DOI 10.1109/GCWkshp64532.2024.11100297.
  - Read version: arXiv:2408.10808 v2 (13 Oct 2024), https://arxiv.org/abs/2408.10808. PDF sha256 a7fb82a50478015ac84d607887c96c4739331f26cee9e1310d5ed5b2525ca6d4; source bundle (https://arxiv.org/e-print/2408.10808) sha256 5c372ff53f53c61e3fee4191e2a2f44cb6afae856d8823ecbfab0d8349d2ea3f.
  - License: CC BY 4.0 (http://creativecommons.org/licenses/by/4.0/, linked from the arXiv abstract page). Used for: the method, all 8 tables, both figures and the reported numbers.

## Code and released outputs

- https://github.com/Alexgichamba/itu_qna_challenge, commit 8d45393c0f7de103cdb6c21d55a4dc74dc8ec458 (11 Feb 2025).
  - License: none (no LICENSE file). Kept in a private clone; not redistributed.
  - Used for: reading the recall-judging, human-labelling, error-analysis and answer-scoring scripts.
  - Released outputs used for re-scoring: `data/brian_colbert_eval.json`, `data/teddy_colbert_eval.json`, `data/alex_bm25_eval.json` (human binary recall, 122 questions), `data/gpt-4o-question-topk-analysis.json` (GPT-4o-mini relevance label for each of 20 chunks per question, 366 questions), `data/Retrieval Results.json`, `data/errors_phi2.json` (74 Phi-2 errors), `data/phi2_human_evaluations.json`, `data/falcon_responses.json`, `data/errors_falcon.csv`.
- 3GPP Release 18 document collection (554 documents) used by the paper: distributed only through the Zindi competition API with a personal token. Not downloaded.

## Data

- TeleQnA, https://github.com/netop-team/TeleQnA, MIT License (LICENSE read, "Copyright (c) 2023 Netop-team"). The 366 public evaluation questions in `data/366qs.txt` of the code repository are TeleQnA questions. Used for: question text, options, answers, categories and release tags.

## Models named by the paper

Checked through the Hugging Face model API; none downloaded in this stage.

| Model | Revision | License |
|---|---|---|
| microsoft/phi-2 | 810d367871c1d460086d9f82db8696f2e0a0fcd0 | MIT |
| tiiuae/falcon-7b-instruct | 8782b5c5d8c9290412416618f36a133653e85285 | Apache 2.0 |
| colbert-ir/colbertv2.0 | c1e84128e85ef755c096a95bdb06b47793b13acf | MIT |
| alexgichamba/phi-2-finetuned-qa-lora-r32-a16_longcontext | 685be29049bd5d18c31e101818aaea9ca814cc6d | none declared |
| alexgichamba/gte-large-en-v1.5-triplet-finetuned-for-telco-qa | 6f85bcbb43f6e8ad9db3f95e8f621c56f115312e | none declared |

## Candidate papers screened

The candidate list in SELECTION.md came from OpenAlex works records (https://api.openalex.org, author ids A5052956256 and A5063241234, works from 2023 on). Each candidate's first page and repository LICENSE were read at the URLs listed in SELECTION.md.
