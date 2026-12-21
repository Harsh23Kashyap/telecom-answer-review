# Substance

## What an expert learns

Half of Phi-2's released errors (37 of 74) have a retrieval miss, but 13 of 88 correct sample questions do too, so misses account for 0.36 of the errors (95% interval 0.22 to 0.50, below one half in 98% of bootstrap draws), and over 8 sealed seeds a quote-or-abstain agent's declines could not be told apart from the free ColBERT top-1 score as a flag for those errors (mean log risk-ratio difference 0.024, 95% interval -0.556 to 0.637, inconclusive).

## Strongest objection

The attributable fraction rests on human labels that disagree with each other: on the 34 errors inside the 122-question sample, the sample and the error file differ on 8 labels, and with the sample's own labels the fraction drops to 0.17 (0.01 to 0.35). So the exact share is uncertain, and the reading that it sits below one half depends on the error-file labels. The causal reading also assumes a question whose miss were fixed would err at the hit rate, which the released files cannot test. The sample-label estimate is also below one half, so the direction holds under both label sets, but the size is not settled; settling it would need one consistent relabelling of the 74 errors and the 122 sample, which only the authors' annotators can do. On the agent side, the decline rule is a string match and the outcome is another model's error, so the decline may track question difficulty rather than missing evidence.

## Auditor verdict

Accept. The lead number is computed twice from released files and agrees (0.36, 0.22 to 0.50), its dependence on the label set (0.17 with the sample's own labels) is stated beside it, and the AMENDMENT-4 control result was sealed before decoding, validated over 3,260 decisions (seeds 1 to 10 at temperature 0.7) and rerun clean for one seed. Not thin: the study adds a result the paper does not have, with its denominator and interval.
