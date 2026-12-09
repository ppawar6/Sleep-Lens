# Sleep-Lens final report draft

## Abstract

Sleep-Lens studies consequential omissions in structured summaries of public exercise-and-sleep research. The final design adds source-first information-unit selection, independent annotation, source/summary graph construction, and paper-grouped evaluation. At this checkpoint, all 15 requested papers have source-verified abstracts or publisher Summary text; new generated summaries remain unavailable.

## Methods

Eligibility and reuse are tracked separately in `data/corpus_manifest.csv`; the protocol is in `data/selection_protocol.md`. Units are selected from source text before summary review and cover population, design, intervention/comparator, sleep outcome/time point, effect/uncertainty, and qualifications. Two blank worksheets are generated for Pratiksha and Natalie. Labels are Preserved, Consequential omission, and Reasonable compression, with a separate issue field for partial, contradictory, unsupported, or overweighted coverage.

The final graph path independently extracts the source and summary text, preserves evidence spans, aligns concepts by a documented lexical-evidence rule, and exports typed nodes, edges, degree and density. The summary graph is not a projection of pilot labels.

## Evaluation plan and gate

After both worksheets are completed, `agreement` reports raw agreement, unweighted Cohen's kappa, a cross-tabulation, and disagreements. Adjudication preserves both originals. The model comparison is paper-grouped and leakage-controlled: logistic regression and a simple two-layer GCN use the same text/type features, with graph propagation added only for the GCN. Preprocessing is fit on training papers only; labels and summary membership are excluded from features. Results must report consequential-omission precision, recall, F1, macro-F1, confusion matrix, and mean ± SD across fixed seeds, plus per-category results and false-positive/false-negative inspection.

No agreement or final model result is reported in this draft because the independent files are blank. Fixture checks, if used, must stay out of report and slides.

## Threats to validity and contributions

The corpus is small, purposive, and currently incomplete; source access and licensing vary. Abstract-only evidence limits extraction. Lexical alignment is not semantic validation. Summary wording, reviewer judgment, and paper-level grouping may limit generalization. Update the appendix with each member's actual contribution; do not infer contributions from commit history.

## Appendices

Appendix A: exact prompts (`prompts/FINAL_PROMPTS.md`). Appendix B: pipeline diagram (`docs/PIPELINE.md`). Appendix C: completed annotation files and agreement output. Appendix D: traceable omission/compression examples after adjudication.
