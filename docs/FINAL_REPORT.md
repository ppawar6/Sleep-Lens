# Sleep-Lens final report

## Abstract

Sleep-Lens studies consequential omissions in structured summaries of public exercise-and-sleep research. The final corpus contains 15 eligible adult studies, saved summaries, and 114 source-first units. Two independent worksheets agree on 89/114 units (78.1%), with unweighted Cohen's kappa 0.572 and 25 disagreements before adjudication. The final binary task detects Consequential omission; logistic regression is compared with a trainable two-layer GCN using paper-grouped splits.

## Methods

The manifest contains 15 eligible original adult studies with exercise or physical activity and measured sleep outcomes. Pediatric, animal, review/editorial, protocol-without-results, and unstable-source records were excluded. Eligibility and reuse are separate; unclear redistribution rights keep source text in `data/local_inputs/`. Units were selected from source text before reading summaries, with stable IDs, evidence spans, semantic types, and rationales. The frame covers population, design, intervention/comparator, sleep outcome/time point, effect/uncertainty, and interpretation-changing qualifications. Labels are Preserved, Consequential omission, and Reasonable compression, with a separate issue field.

The final graph path independently extracts the source and summary text, preserves evidence spans, aligns concepts by a documented lexical-evidence rule, and exports typed nodes, edges, degree and density. The summary graph is not a projection of pilot labels.

## Evaluation design

After both worksheets are completed, `agreement` reports raw agreement, unweighted Cohen's kappa, a cross-tabulation, and disagreements. Adjudication preserves both originals. The model comparison is paper-grouped and leakage-controlled: logistic regression and a simple two-layer GCN use the same text/type features, with graph propagation added only for the GCN. Preprocessing is fit on training papers only; labels and summary membership are excluded from features. Results must report consequential-omission precision, recall, F1, macro-F1, confusion matrix, and mean ± SD across fixed seeds, plus per-category results and false-positive/false-negative inspection.

The saved agreement is 89/114 (78.1%), kappa 0.571944, and 25 disagreements before adjudication. Final counts are 74 Preserved, 30 Reasonable compression, and 10 Consequential omission. P02_C09 is consequential: the source reports wake after sleep onset of 1.0 minutes (95% CI -9.6 to 11.7, p=0.849), while the summary omits that qualifying null result. P07_C05 is reasonable compression: the summary shortens the acute exercise dose description while retaining the population, comparator, acute design, and principal sleep effects.

## Model results

The preliminary fixed two-step graph-averaging run is preserved in `results/final/preliminary_model_results.json`: both models had mean macro-F1 approximately 0.486 and detected zero consequential omissions. The final trainable comparison uses seeds 17, 29, and 41, paper-grouped splits, and validation threshold selection. Logistic regression achieved precision 0.500 ± 0.500, recall 0.444 ± 0.509, positive F1 0.389 ± 0.347, and macro-F1 0.676 ± 0.177. The trainable GCN achieved precision 0.091 ± 0.031, recall 1.000 ± 0.000, positive F1 0.165 ± 0.051, and macro-F1 0.166 ± 0.128. All GCN seeds changed their weights. Per-unit predictions are in `results/final/per_unit_predictions.csv`.

### Split record and training details

The split policy makes the unit of generalization a paper. Seed 17 trains on P01, P03, P05, P07, P09, P10, P12, P13, P14; validates on P02, P06, P15; and tests on P04, P08, P11. Seed 29 trains on P04, P05, P06, P07, P09, P10, P12, P13, P14; validates on P01, P03, P11; and tests on P02, P08, P15. Seed 41 trains on P03, P04, P05, P06, P07, P09, P10, P14, P15; validates on P01, P08, P11; and tests on P02, P12, P13. The JSON records unit, positive, negative, and positive-paper counts for every partition; no paper is shared within a seed and every partition has positive support.

The baseline uses source-unit token counts and fixed semantic-type indicators. The GCN uses the same inputs and normalized source-graph adjacency with self-loops, followed by a learned hidden layer with ReLU and a learned sigmoid output layer. Gradient descent is deterministic under each seed. The positive-class weight is calculated from training labels only. Thresholds are chosen from validation probabilities using validation positive F1, then macro-F1 and closeness to 0.5 as tie-breakers. Test papers are evaluated only after those choices.

The GCN's recall-first behavior produced many false positives, while logistic regression made fewer errors. This matters for the reader-facing task: flagging every possible omission can overwhelm users with ordinary compression. The saved CSV keeps per-unit false positives, false negatives, true positives, and true negatives visible alongside aggregate metrics.

## Graphs, feedback, and limitations

Source and summary graphs are extracted independently from their own text with typed entities, units, relations, evidence spans, degree, and density. The summary graph is not built from labels. `results/final/reader_feedback.json` ties feedback to source passages. Its descriptive summary-fidelity indicator is `(Preserved + Reasonable compression) / 114 = 104/114 = 0.9123`; it is not clinical trust or model accuracy. The corpus is small and purposive, mostly abstract-level, and subject to reuse restrictions and reviewer judgment. Lexical alignment is not expert entailment, and the lightweight GCN result may reflect sparse features and split variability.

## Reproducibility and audit trail

`merge-summaries` rebuilds the local final corpus from keyed saved summaries and updates summary provenance. `prepare-annotations` writes matching reviewer files by stable paper/unit key and preserves existing nonblank fields. `graphs` constructs source and summary graphs independently. `agreement` validates the original files and exports the cross-tabulation and disagreements. `import-adjudication` creates the separate final-decision record without replacing either reviewer file. `train_models.py` runs the saved adjudicated experiment, and `reader-feedback` creates passage-tied feedback. All steps replay offline after restricted source inputs are restored under `data/local_inputs/`.

## Contributions and disclosure

The repository confirms Pratiksha and Natalie as the two independent reviewers through their named worksheet files. The saved team artifacts include the disagreement decisions. Coding and saved-summary preparation used ChatGPT assistance; model version and settings are unavailable where not exposed. No other contribution is inferred from commit history.

## Threats to validity and contributions

The corpus is small and purposive; abstract-only evidence limits extraction and generalization. The experiment does not estimate production LLM performance on unseen literature.

## Appendices

Appendix A: exact prompts (`prompts/FINAL_PROMPTS.md`). Appendix B: pipeline diagram: manifest and local inputs -> source-first units and summaries -> independent graphs -> independent worksheets -> agreement -> adjudication -> train-only features -> models -> metrics and feedback. Appendix C: completed annotation files and agreement output. Appendix D: exact PowerShell commands are in the README and validation log.
