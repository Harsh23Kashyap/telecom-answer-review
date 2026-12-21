# IDEAS

## Candidates

1. Cite-or-abstain agent versus the released Phi-2 system on identical evidence. A local 7B model reads the same top 13 ColBERT chunks; it must quote a sentence from a numbered chunk that supports its option, or abstain. Per-question pairing with Phi-2's released outcome shows which question types each answers correctly and whether abstention lands on Phi-2's failures. CPU and MPS only; about 30 to 40 minutes per pass over 326 questions (to be measured).
2. Judge audit and prediction-powered recall. Use the 122 human labels to correct the GPT-4o-mini judge over all 366 questions and report recall at k = 13 with a 95% interval. Seconds on CPU.
3. Contamination check. The same local model with options only and no context. If it already scores near the context arm, the comparison measures memory, not reading.
4. Retrieval-score fallback. Flag questions by the released ColBERT top-1 score and test whether low scores predict Phi-2 errors. Cheap, and the natural control for idea 1.
5. Per-type error table for Phi-2 alone: release tag, wh-word, "all/none/both of the above" options, option count, human retrieval hit. Extends Table VII with intervals; descriptive only.
6. Order sensitivity: permute the 13 chunks and measure how often the local model's answer changes. Cheap, but it says little about the paper's system.
7. Judge agreement at other k (5, 10, 20) from the released 20-chunk judge file. Only the judge is available at those k, so no human check is possible.

## Novelty check

Searched 2026-12-09 for about 10 minutes: OpenAlex works citing the paper (13 records, `filter=cites:W4413178899`), plus OpenAlex searches for telecom RAG, TeleQnA, prediction-powered inference, RAG judges and selective answering. The arXiv API returned HTTP 429 and a timeout, so arXiv was not searched directly. Closest five:

| Paper | What it does | Overlap with the chosen idea |
|---|---|---|
| Verified TelcoRAG, EuCNC/6G Summit 2025, https://doi.org/10.1109/eucnc/6gsummit63408.2025.11037160 | Verifies several Phi-2 candidate answers over 3GPP documents; +3% accuracy | Verification for accuracy; no abstention, no per-question comparison |
| Telco-RAG, Globecom 2024, https://arxiv.org/abs/2404.15939 | Retrieval pipeline for 3GPP questions | Accuracy only |
| ARES, NAACL 2024, https://arxiv.org/abs/2311.09476 | LLM judges for RAG corrected by prediction-powered inference | Same correction method as idea 2; different judge and data |
| Selective QA under domain shift, ACL 2020, https://arxiv.org/abs/2006.09462 | Calibrated abstention for extractive QA | Abstention method; no forced-choice partner system, no telecom |
| Know Your Limits, TACL 2025, https://arxiv.org/abs/2407.18418 | Survey of LLM abstention | Background; no telecom study |

None of the 13 citing works abstains or compares question types on this benchmark. Idea 2 applies a known method; idea 1 is new for this system and data.

## Chosen hypothesis

Idea 1 as the primary, with ideas 3 and 4 as its controls and idea 2 as a pre-registered secondary.

Mechanism: Phi-2's errors are concentrated where retrieval failed (37 of 74 errors are human-labelled misses, against 24 of 122 in the human sample). An agent that may answer only with a quote it can point to should decline on exactly those questions, because the supporting text is not in the 13 chunks. So:

- H1: among held-out questions, Phi-2's error rate is higher on the questions the agent declines than on the ones it answers (risk ratio above 1, target 1.5 or more).
- H2: at the same number of flagged questions, the agent's abstention flags Phi-2's errors better than the lowest ColBERT top-1 scores do (log risk-ratio difference above 0).

Outcomes that can be told apart:

- H1 and H2 hold: declining tracks missing evidence beyond what the retriever's own score shows, so a fallback rule built on citations is worth more than one built on scores.
- H1 holds, H2 does not: abstention marks hard questions, but the retriever score already carries that signal.
- H1 interval inside 0.67 to 1.5: the agent declines for reasons unrelated to Phi-2's failures; the per-type table is then the main result.
- Fewer than 15 abstentions or more than 5% unparseable outputs on held-out questions: inconclusive.
