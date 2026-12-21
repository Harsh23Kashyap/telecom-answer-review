# GAP: Gichamba et al., Globecom Workshops 2024 (arXiv:2408.10808)

## Demonstrated

- A Phi-2 system with ColBERTv2 retrieval (top 13 chunks of 150 tokens), abbreviation expansion and a LoRA adapter answers 81.9% of the 2,000 private TeleQnA-style questions and 80.3% of the 366 public ones (Table IV). It always picks one option; nothing in the paper abstains.
- On a 122-question human sample, ColBERT puts an answer-bearing chunk in the top 13 for 98 of 122 questions (80.3%) and BM25 for 94 of 122 (77.1%) (Table I).
- A GPT-4o-mini chunk judge says the top 13 hold an answer-bearing chunk for 355 of 366 questions (96.99%). The authors call this "grossly overestimated due to a significant number of false positives" but give no corrected figure.
- Of the 74 Phi-2 errors, humans label 37 as retrieval misses (Table VIII), against 24 of 122 in the human sample. The authors conclude that retrieval is "the main bottleneck".
- Table VII splits the errors by the two TeleQnA categories only (9 of 63 overview questions, 65 of 303 specification questions) and calls the difference "not significant enough".
- Assumptions: the public 366 come from the same distribution as the training questions; the 122 human-labelled questions are described as random; one annotator per question, no overlap.

## Reproducible here

- Exact re-scoring from released files, CPU only: Table I (98/122, 94/122), the 96.99% judge figure (355/366), Table VII and Table VIII counts, and the Phi-2 per-question outcome for all 366 questions (74 listed errors; the other 292 are correct).
- Not reproducible: the 81.9% and 57.3% private-set figures (answers unreleased); any rerun of Phi-2 retrieval (the 554-document corpus is on Zindi behind a personal token); the Falcon scorer as released (needs `trust_remote_code`).
- Reproducible with a substitute: a local 7B open-weight model (qwen2.5:7b-instruct, Q4_K_M, through Ollama) reading the same released top 13 ColBERT chunks per question (`data/Retrieval Results.json`; for 67 of the 74 errors the chunk list is identical to the one Phi-2 saw, and for 6 of the other 7 it is the same set in a different order).

## Weakness

1. The recall figure from the judge is known to be inflated, yet the paper reports no corrected estimate for all 366 questions. On the 122 human-labelled questions the judge said "found" on 20 of the 24 human misses.
2. The system must answer every question. When retrieval misses (37 of 74 errors), the model guesses. The paper does not test whether a system that can decline would flag those questions.
3. The error analysis covers two categories and does not ask which question types the system answers well or badly (release tag, wh-word, "all/none/both of the above" options, retrieval hit).
4. The 122-question sample holds 34 Phi-2 errors (27.9%) against 74 of 366 overall (20.2%), so "random" may not hold. Any correction built on it carries that caveat.
5. Small discrepancies between the released files and Table IV: Phi-2 file 292/366 = 79.8% (Table IV 80.3%); Falcon file 222/366 = 60.7% (Table IV 60.1%).

## Prior work

- Later work on the same challenge: Verified TelcoRAG (EuCNC/6G Summit 2025, https://doi.org/10.1109/eucnc/6gsummit63408.2025.11037160) cites this paper and adds a verification step over candidate Phi-2 answers to raise accuracy; it does not abstain or analyse question types (abstract read through OpenAlex W4411688974).
- Telco-RAG (Bornea et al., Globecom 2024, https://arxiv.org/abs/2404.15939) and Telco-oRAG (https://arxiv.org/abs/2505.11856) improve telecom retrieval; both report accuracy only.
- Correcting an LLM judge with a small human-labelled set is known: prediction-powered inference (Angelopoulos et al., Science 2023, https://doi.org/10.1126/science.adi6000) and its use for RAG evaluation in ARES (Saad-Falcon et al., NAACL 2024, https://arxiv.org/abs/2311.09476). Applying it to this paper's judge is an application, not a new method.
- Selective answering is studied in general QA (Kamath, Jia and Liang, ACL 2020, https://arxiv.org/abs/2006.09462; survey by Wen et al., TACL 2025, https://arxiv.org/abs/2407.18418). None of these pairs an abstaining agent with a released forced-choice system per question on identical retrieved evidence in this domain.

## Outcomes

- Useful: on the held-out questions, the questions a cite-or-abstain agent declines carry a higher Phi-2 error rate than the ones it answers (risk ratio interval above 1), and the agent's abstention flags Phi-2 errors better than the strongest signal Phi-2's pipeline already has (ColBERT retrieval score) at the same number of flagged questions. Also useful: a judge-corrected recall estimate for all 366 questions with an interval.
- Tie: the risk ratio interval sits inside 0.67 to 1.5, or the agent's flag is no better than the ColBERT score; then abstention does not track what makes Phi-2 fail, and the per-type table is the result.
- Failure: the agent abstains on fewer than 15 held-out questions, or fails to parse on more than 5%, so the endpoint cannot be resolved; reported as inconclusive with the counts.
