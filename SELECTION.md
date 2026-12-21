# Paper selection

Checked 2026-12-09. Candidates are 2023 or later papers with Teruko Mitamura or Eric Nyberg as a co-author. Authorship was read from each paper's first page and cross-checked against OpenAlex author records A5052956256 (Mitamura) and A5063241234 (Nyberg). Licenses were read from the repository LICENSE file through raw.githubusercontent.com on the `main` and `master` branches; "no LICENSE found" means neither branch had LICENSE, LICENSE.md or LICENSE.txt at the root.

Feasibility gate: CPU-only Apple laptop (M4 Pro, 48 GB, local open-weight models through Ollama), free tools, public data with no account, and a scale at which the reported effect still shows. A paper the study was set up around is considered first.

Substance scores: scientific value /30, centrality to the professors' work /25, headroom for one new result /20, scale invariance /15, application and fit /10.

## 1. ColBERT Retrieval and Ensemble Response Scoring for Language Model Question Answering (chosen)

- Venue and year: IEEE Globecom Workshops 2024, DOI 10.1109/GCWkshp64532.2024.11100297; arXiv:2408.10808 v2 (13 Oct 2024).
- Authors: Alex Gichamba, Tewodros Kederalah Idris, Brian Ebiyau (Carnegie Mellon University Africa, Kigali), Eric Nyberg, Teruko Mitamura (Carnegie Mellon University, Pittsburgh). Nyberg is 4th of 5, Mitamura is last.
- Open access: https://arxiv.org/abs/2408.10808
- Code: https://github.com/Alexgichamba/itu_qna_challenge, commit 8d45393c0f7de103cdb6c21d55a4dc74dc8ec458. No LICENSE file in the repository (checked in a shallow clone). The code is read and run only in `private/`; nothing from it is copied into public files.
- Data: the 366 public evaluation questions (`data/366qs.txt`) come from TeleQnA, MIT License (https://github.com/netop-team/TeleQnA, LICENSE read). The repository also releases the retrieved top 20 chunks per question, a GPT-4o-mini relevance label for each of the 366 x 20 chunks, human binary-recall labels for a 122-question sample (ColBERT and BM25), the 74 Phi-2 errors with human annotations, and all 366 Falcon-7B responses. These outputs carry no license. The 554-document 3GPP Release 18 corpus is distributed only through the Zindi competition page and needs an account, so it is not fetched.
- Gate: authorship PASS; access PASS; artifact PASS (released outputs present, code unlicensed so private only); data PASS for the released outputs, FAIL for the raw corpus (the released chunks substitute for it); compute PASS (re-scoring released files takes seconds; a 7B model through Ollama over 366 questions with 13 released chunks each is estimated at under an hour per run); scale PASS (the paper's own 366 and 122-question sets are used at full size).
- Scores: value 22, centrality 22, headroom 18, scale invariance 15, fit 10. Total 87.

## 2. Language-Agnostic Transformers and Assessing ChatGPT-Based Query Rewriting for Multilingual Document-Grounded QA

- Venue and year: DialDoc Workshop at ACL 2023, DOI 10.18653/v1/2023.dialdoc-1.11.
- Authors: Srinivas Gowriraj, Soham Dinesh Tiwari, Mitali Potnis, Srijan Bansal, Teruko Mitamura, Eric Nyberg (all LTI, CMU). Mitamura 5th, Nyberg last.
- Open access: https://aclanthology.org/2023.dialdoc-1.11.pdf
- Code: https://github.com/srinivas-gowriraj/Multilingual_QA, no LICENSE found.
- Data: DialDoc 2023 shared-task data; license not checked in this stage.
- Gate: authorship PASS; access PASS; artifact PARTIAL (unlicensed); compute FAIL at paper scale (fine-tuning multilingual transformers on GPU); query rewriting relied on ChatGPT, a paid API.
- Scores: value 17, centrality 20, headroom 12, scale invariance 7, fit 6. Total 62.

## 3. Biomedical Question Answering with Transformer Ensembles

- Venue and year: CLEF 2023 working notes, CEUR Workshop Proceedings Vol-3497, paper 14.
- Authors: Raghav R, Jason Rauchwerk, Parth Rajwade, Tanay Gummadi, Eric Nyberg, Teruko Mitamura (all LTI, CMU). Nyberg 5th, Mitamura last.
- Open access: https://ceur-ws.org/Vol-3497/paper-014.pdf
- Code: https://github.com/parthsr5/asqaway, no LICENSE found.
- Data: BioASQ, which requires registration.
- Gate: authorship PASS; access PASS; artifact PARTIAL; data FAIL (account needed); compute PARTIAL.
- Scores: value 15, centrality 20, headroom 12, scale invariance 8, fit 6. Total 61.

## 4. Estimating Optimal Context Length for Hybrid Retrieval-augmented Multi-document Summarization

- Venue and year: arXiv:2504.12972 v1 (17 Apr 2025), marked "Preprint. Under review."
- Authors: Adithya Pratapa, Teruko Mitamura (LTI, CMU). Mitamura last.
- Open access: https://arxiv.org/abs/2504.12972
- Code: https://github.com/adithya7/hybrid-rag, MIT License (LICENSE read).
- Data: multi-document summarization benchmarks; licenses not checked in this stage.
- Gate: authorship PASS; access PASS; artifact PASS; compute PARTIAL (long-context generation with 1.5B to 7B and larger models; small models fit on this laptop, the paper's largest do not); scale PARTIAL.
- Scores: value 20, centrality 18, headroom 14, scale invariance 8, fit 6. Total 66.

## 5. Oolong: Evaluating Long Context Reasoning and Aggregation Capabilities

- Venue and year: COLM 2026 (per arXiv:2511.02817 v2, 5 Oct 2026).
- Authors: Amanda Bertsch, Adithya Pratapa, Teruko Mitamura, Graham Neubig, Matthew R. Gormley (CMU). Mitamura 3rd of 5.
- Open access: https://arxiv.org/abs/2511.02817
- Code: https://github.com/abertsch72/oolong, MIT License (LICENSE read). Data on Hugging Face (oolongbench); license not checked in this stage.
- Gate: authorship PASS; access PASS; artifact PASS; compute PARTIAL (inputs up to long context windows; a 7B local model can run only the short end); scale PARTIAL.
- Scores: value 22, centrality 15, headroom 12, scale invariance 7, fit 5. Total 61.

## 6. Positional Bias in Long-Document Ranking: Impact, Assessment, and Mitigation

- Venue and year: IJCNLP-AACL 2025, DOI 10.18653/v1/2025.ijcnlp-long.46.
- Authors: Leonid Boytsov, David Akinpelu, Nipun Katyal, Tianyi Lin, Fangwei Gao, Yutian Zhao, Jeffrey Huang, Eric Nyberg (CMU). Nyberg last.
- Open access: https://aclanthology.org/2025.ijcnlp-long.46.pdf
- Code: https://github.com/searchivarius/long_doc_rank_model_analysis_v2, no LICENSE found.
- Data: MS MARCO and other ranking collections; licenses not checked in this stage.
- Gate: authorship PASS; access PASS; artifact PARTIAL; compute FAIL at paper scale (over 20 Transformer rankers, some through paid cloud APIs).
- Scores: value 20, centrality 12, headroom 12, scale invariance 6, fit 4. Total 54.

## 7. InPars-Light: Cost-Effective Unsupervised Training of Efficient Rankers

- Venue and year: TMLR 2024; arXiv:2301.02998 v2.
- Authors: Leonid Boytsov (then Amazon AWS AI Labs), Preksha Patel, Vivek Sourabh, Riddhi Nisar, Sayani Kundu, Ramya Ramanathan, Eric Nyberg (CMU). Nyberg last.
- Open access: https://openreview.net/forum?id=sHSKFYyINO
- Code: https://github.com/searchivarius/inpars_light, Apache License 2.0 (LICENSE read).
- Data: MS MARCO and BEIR collections; licenses not checked in this stage.
- Gate: authorship PASS; access PASS; artifact PASS; compute FAIL at paper scale (training rerankers on generated queries needs GPU hours).
- Scores: value 20, centrality 10, headroom 10, scale invariance 5, fit 4. Total 49.

## 8. VISREAS: Complex Visual Reasoning with Unanswerable Questions

- Venue and year: Findings of ACL 2024, DOI 10.18653/v1/2024.findings-acl.402.
- Authors: Syeda Nahida Akter, Sangwu Lee (Rochester), Yingshan Chang, Yonatan Bisk, Eric Nyberg (CMU). Nyberg last.
- Open access: https://aclanthology.org/2024.findings-acl.402.pdf
- Code: https://github.com/RE-N-Y/visreas, no LICENSE found.
- Data: built from GQA scene graphs; license not checked in this stage.
- Gate: authorship PASS; access PASS; artifact PARTIAL; compute PARTIAL (vision-language model inference on CPU is slow).
- Scores: value 18, centrality 10, headroom 12, scale invariance 7, fit 6. Total 53.

## 9. Chain-of-Skills: A Configurable Model for Open-Domain Question Answering

- Venue and year: ACL 2023, DOI 10.18653/v1/2023.acl-long.89.
- Authors: Kaixin Ma (CMU), Hao Cheng, Yu Zhang, Xiaodong Liu, Eric Nyberg (CMU), Jianfeng Gao. Nyberg 5th of 6.
- Open access: https://aclanthology.org/2023.acl-long.89.pdf
- Code: https://github.com/Mayer123/UDT-QA, GNU GPL v3 (LICENSE read).
- Data: Wikipedia-scale retrieval indexes and open-domain QA sets.
- Gate: authorship PASS; access PASS; artifact PASS; compute FAIL (Wikipedia dense index does not fit the disk budget).
- Scores: value 22, centrality 12, headroom 10, scale invariance 4, fit 6. Total 54.

## Chosen paper and why

Chosen: candidate 1, "ColBERT Retrieval and Ensemble Response Scoring for Language Model Question Answering" (Gichamba, Idris, Ebiyau, Nyberg, Mitamura, IEEE Globecom Workshops 2024).

- This study was set up to examine this specific system, and it passes the feasibility gate, so it is chosen without needing the backup.
- It is the only candidate whose headline numbers can be re-scored exactly from released outputs on a CPU: Table I (ColBERT 98 of 122, BM25 94 of 122 questions with an answer-bearing chunk in the top 13) and the 355 of 366 questions the GPT-4o-mini judge marked as found.
- The released per-chunk judge labels and the human labels on the same 122 questions allow a measured result the paper does not report: how often the automatic judge says "found" when a human said the answer was not retrieved.
- The released top-13 chunks per question let a second, locally run answerer be compared question by question with the paper's Phi-2 system without the unreleased corpus.
- Both professors are co-authors, so one study serves both.
- Limit: the code has no license, so it stays private and any public code is a fresh reimplementation of the scoring.
