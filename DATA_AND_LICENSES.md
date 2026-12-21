# Data and licences

| Item | Source | Licence | How it is used here |
|---|---|---|---|
| Our code (`src/`, `scripts/`, `tests/`, `validate/`, `website/src`, `website/build`, `website/tools`) | this project | MIT (`LICENSE`) | all of it |
| Paper, Gichamba et al. 2024 | arXiv:2408.10808 | CC BY 4.0 | cited by table and section; not copied |
| Questions, options, answers, categories | TeleQnA, https://github.com/netop-team/TeleQnA | MIT, copyright (c) 2023 Netop-team | question text shown on the site |
| Released outputs: ColBERT top-20 chunks, Phi-2 and Falcon errors, human recall labels, judge labels | https://github.com/Alexgichamba/itu_qna_challenge at commit 8d45393c0f7de103cdb6c21d55a4dc74dc8ec458 | no licence file | read in place from a private clone and checked against `environment/inputs.json`; only counts, labels and scores enter public files (`website/build/source-extract.json`); no code or chunk text is copied |
| Model weights, qwen2.5:7b-instruct Q4_K_M | Ollama library, weights layer `sha256:2bada8a7...3730` (full digest in `environment/inputs.json`) | Apache 2.0 | local inference only; not redistributed |
| 3GPP Release 18 corpus (554 documents) | ITU challenge on Zindi | organisers' terms, behind an account | not fetched and not used |
| Model call receipts (`private/runs/`) | this project | private | prompts quote chunk text from the unlicensed repository, so they stay private; the public `results/` carries decisions, analyses and validation records |
| tasteskill 2.5.1 page system | https://github.com/leonxlnx/taste-skill | MIT | copied unchanged into `website/public/assets/` |
| Fraunces and Figtree typefaces | @fontsource-variable packages 5.3.1 | SIL OFL 1.1 | bundled in the built site |
| unslop method | https://github.com/heydamir/unslop | CC BY 4.0 | followed in `website/UNSLOP_REVIEW.md`; no file copied |

Python dependencies are pinned in `environment/uv.lock` (numpy 2.2.6 BSD, scipy 1.15.3 BSD, pytest 8.4.1 MIT). Site build tools (Vite, TypeScript) are development dependencies only.
