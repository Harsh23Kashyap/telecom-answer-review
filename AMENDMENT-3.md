# AMENDMENT-3: two parser details the PROTOCOL.md text leaves out

Written 2026-12-09 18:05 +0530, after the sealed runs and after the first validation record (`results/extension-validation.json`, which did not pass). No code, prompt, run output, threshold or analysis changes. The seals in `results/freeze.json`, `results/freeze-amendment-1.json` and `results/freeze-amendment-2.json` are unchanged.

## What happened

- The validator in `validate/validate_extension.py` was written from PROTOCOL.md and the raw outputs without importing the producer code. It re-derived every decision from the 978 gzip receipts under the Methods text as written (NFKC, lower case, quote marks removed, whitespace collapsed; one option number).
- 976 of 978 decisions matched `decisions.jsonl`. Two did not:
  - question 9457, cite arm: the quote ends "the UE's determined PLMN." and chunk 5 reads "the UE's determined PLMN with Disaster Condition". With the final period kept, the quote is not verbatim in any of the 13 chunks (unverified, so declined). `decisions.jsonl` has it answered with `chunk_mismatch` true.
  - question 8901, cite and forced arms: the model put a list in the answer field, `"answer": [1, 2, 3, 4, 5]`. Read as one option number this is unparsed. `decisions.jsonl` has option 1 (cite: unverified; forced: answered and correct, since the released answer is option 1).
- After the validator had run, the sealed parser (`src/study/agent.py`, `normalise` and `parse`, sealed at 02:05 before any evaluation output) was read to find the cause. It does two things the Methods text does not state: it trims the characters space, period, semicolon, colon and comma from both ends of the normalised quote and chunk, and it takes the first integer in the text of the answer field (and of the chunk field). Both cases follow from those two lines. The producer therefore applied its registered code; the protocol text is incomplete.

## Change

The citation rule in PROTOCOL.md Methods is read with these two sealed details written out:

1. After NFKC normalisation, lower-casing, quote-mark removal and whitespace collapsing, the characters " .;:," are trimmed from both ends of the quote and of each chunk.
2. The chosen option (and the cited chunk) is the first integer found in the text of the field, so a list answer counts as its first element.

The validator gains a `--rule amendment-3` switch that applies exactly these two details (written from this file, not imported). Its new record is `results/amendment-3-validation.json`; `results/validation-disposition.json` names the first record as superseded. The validator was also changed so that a wrong question set fails the named membership check instead of stopping with an error.

## Effect on the results, both readings reported

| Measure (n = 326) | Sealed parser (amendment-3 reading) | Methods text as written |
|---|---|---|
| Declined | 42 (11 abstained, 31 unverified, 0 unparsed) | 43 (11, 31, 1) |
| Phi-2 wrong among declined | 15 of 42 | 15 of 43 |
| Phi-2 wrong among answered | 53 of 284 | 53 of 283 |
| RR, 95% bootstrap interval | 1.91 (1.09 to 3.00) | 1.86 (1.07 to 2.93) |
| H1 verdict | supported | supported |
| Forced arm right | 258 of 326 | 257 of 326 |

The primary verdict is the same under both readings. The reported numbers stay the sealed-parser ones, and FINDINGS.md should state that the first validation failed on these two questions and give the second column beside the primary result. A list answer that names every option is not a real choice, so the forced-arm count of 258 includes one question that the text-as-written reading would not credit.
