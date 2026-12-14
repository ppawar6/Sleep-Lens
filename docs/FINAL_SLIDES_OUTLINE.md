# Sleep-Lens final presentation

## Slide 1 — Question
Can a structured summary omit a detail that changes how a reader interprets an exercise-and-sleep finding?

## Slide 2 — Corpus
15 eligible adult studies and 114 source-first units. PubMed or publisher verification is recorded in the manifest. Eligibility and reuse are separate; restricted text stays in `data/local_inputs/`.

## Slide 3 — Selection rules
Units cover population, design, exercise/comparator, sleep outcome/time point, effect/uncertainty, and interpretation-changing qualifications. Consequential omission changes interpretation; reasonable compression shortens wording without changing meaning.

## Slide 4 — Independent annotation
Pratiksha and Natalie labeled separate matching worksheets. Agreement before adjudication: 89/114 (78.1%), kappa 0.572, 25 disagreements. Labels: Preserved, Consequential omission, Reasonable compression.

## Slide 5 — Examples
P02_C09 omits a null wake-after-sleep-onset estimate and confidence interval: consequential. P07_C05 shortens an acute dose description while retaining the main study meaning: reasonable compression.

## Slide 6 — Independent graphs
Source and summary graphs are extracted separately from their own texts. Typed entities, units, relations, evidence spans, alignments, degree, and density are saved. Labels do not build the summary graph.

## Slide 7 — Model setup
Positive class: Consequential omission. Same source-unit features for both models; train-only vocabulary; paper-grouped splits; validation threshold; held-out test papers; seeds 17, 29, 41.

## Slide 8 — Preliminary result
The preserved fixed graph-averaging run had mean macro-F1 about 0.486 for both models and zero predicted consequential omissions. It is separate from the final trainable GCN.

## Slide 9 — Final result
Logistic regression: macro-F1 0.676 ± 0.177; positive F1 0.389 ± 0.347. Trainable GCN: macro-F1 0.166 ± 0.128; positive F1 0.165 ± 0.051. GCN recall was 1.000 and precision 0.091; all GCN seeds updated weights.

## Slide 10 — Reader-facing output
Feedback points to source passages. Summary-fidelity indicator: (Preserved + Reasonable compression) / 114 = 104/114 = 0.9123. It is not clinical trust or model accuracy.

## Slide 11 — Limitations
Small purposive corpus, abstract-level evidence, reviewer subjectivity, lexical graph alignment, and a lightweight educational GCN limit generalization.

## Slide 12 — Contributions and disclosure
The repository records the two independent reviewer files and saved disagreement decisions. Coding and summary preparation used ChatGPT assistance; model version/settings are unavailable where not exposed. Results come from saved output files.
