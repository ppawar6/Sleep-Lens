# Sleep-Lens: exercise and sleep summary omission pilot + final mode

Midterm first evidence for EM 626, AI/ML for Systems, Professor Carlo Lipizzi.

**Status:** the midterm pilot remains reproducible as a separate mode. Final mode contains **15 eligible papers, saved summaries, and 114 source-first information units**. Two completed independent worksheets produce 89/114 agreement (78.1%), unweighted Cohen's kappa 0.572, and 25 disagreements before adjudication. The saved adjudication is used only for final model evaluation.

## Run on Windows PowerShell, macOS or Linux

Python 3.10+ recommended. No API key, GPU or network access is needed to replay the pilot.

```sh
python -m venv .venv
```

Activate on Windows PowerShell: `.\.venv\Scripts\Activate.ps1`.
Activate on macOS/Linux: `source .venv/bin/activate`.

```sh
python -m pip install -r requirements.txt
python src/run_pilot.py
python src/final_pipeline.py prepare-annotations
python src/final_pipeline.py graphs
python -m unittest discover -s tests -v
```

If activation is restricted on Windows, use `.\.venv\Scripts\python.exe` in place of `python`.
A dependency-free validation/export run is available with `python src/run_pilot.py --no-plots`.

Exact Windows PowerShell replay commands (from the repository root):

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe src\run_pilot.py --no-plots
.\.venv\Scripts\python.exe src\final_pipeline.py prepare-annotations
.\.venv\Scripts\python.exe src\final_pipeline.py graphs
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Open `results/interactive_graphs.html` in a browser. Inspect `results/results.json`, `graph_statistics.csv`, `annotation_review.csv`, PNG/SVG plots and GraphML files. All pilot output is regenerated from `data/pilot.json`.

## Final workflow (offline)

1. A fresh checkout rebuilds the local final corpus by keeping the restricted source records in `data/local_inputs/`, then running `merge-summaries` against the keyed `data/sleep_lens_summaries.json`. `data/final_corpus.json` is a generated local file and is intentionally not required to contain redistributable full text.
2. Prepare or refresh two matching worksheets (never place completed files under `results/`):

   `python src/final_pipeline.py prepare-annotations`

   Fill [annotations/pratiksha_annotations.csv](annotations/pratiksha_annotations.csv) and [annotations/natalie_annotations.csv](annotations/natalie_annotations.csv) independently. The command merges existing reviewer fields by paper/unit ID, so reruns preserve ratings, evidence, and rationales.
3. After both are complete, compute agreement and disagreements:

   `python src/final_pipeline.py agreement`

   This writes `results/final/agreement.json` and `results/final/disagreements.csv`. It refuses blank or mismatched worksheets and never invents judgments.
4. After adjudicating only the disagreements in a separate CSV with columns `unit_id,final_label`, import them without overwriting the originals:

   `python src/final_pipeline.py import-adjudication --decisions annotations/adjudication_decisions.csv`

5. Reproduce independently extracted graphs:

   `python src/final_pipeline.py graphs`

6. After adjudication, run the paper-grouped model comparison:

   `python src/train_models.py`

   Or use the single resumable command `python src/final_pipeline.py finalize`: it always recomputes agreement, then runs final models once `annotations/adjudicated.json` exists.

   This writes `results/final/model_results.json`. It uses fixed seeds 17, 29, and 41, the same train-only source-unit text/type features for logistic regression and a trainable two-layer GCN with learned weights on the independently extracted source graph. Validation selects the threshold; test papers remain held out.

7. Generate reader feedback from the saved adjudication:

   `python src/final_pipeline.py reader-feedback`

To merge saved summaries supplied in the keyed summary file and regenerate worksheets:

```powershell
& '.venv\Scripts\python.exe' src\final_pipeline.py merge-summaries
& '.venv\Scripts\python.exe' src\final_pipeline.py prepare-annotations
```

No credentials or live model calls are required to replay the saved corpus, graphs, agreement, feedback, or models. Exact prompt text and provenance disclosures are in `prompts/FINAL_PROMPTS.md` and `data/provenance.json`. Restricted source text belongs in `data/local_inputs/` and is not redistributed when permission is unclear.

## What the first evidence actually shows

The final adjudication labels 74 units Preserved, 30 Reasonable compression, and 10 Consequential omission. The descriptive summary-fidelity indicator is `(Preserved + Reasonable compression) / 114 = 0.9123`; it measures coverage judged non-consequential, not clinical trust or model accuracy. Source graphs and summary graphs are extracted independently from their own texts; the summary graph is not built from labels.

## Pilot graphs

![Gale source and summary graph](results/P02_graph_comparison.png)

![Coverage of selected information units](results/coverage_by_type.png)

![Degree distributions](results/degree_distribution.png)

## Repository map

- `data/pilot.json`: normalized source abstracts, citations, saved summaries and provisional aligned concepts.
- `data/provenance.json`: generation and annotation disclosures.
- `prompts/`: actual user-request record and reusable prompt templates.
- `src/run_pilot.py`: validation, graph construction, descriptive statistics, export and figures.
- `src/final_pipeline.py`: final-mode worksheets, agreement, adjudication import, and text-derived source/summary graphs.
- `data/corpus_manifest.csv`: 15-slot manifest; verified and reusable records are tracked separately.
- `data/selection_protocol.md`: inclusion/exclusion and source-first unit-selection rules.
- `annotations/`: reviewer-owned files, outside generated `results/` outputs.
- `tests/test_pilot.py`: semantic integrity and output checks.
- `results/`: reproducible first evidence and review worksheet.
- `docs/`: midterm scope, pipeline, GCN plan, presentation notes, disclosure and GitHub instructions.

## Review before submission

Read each source abstract and summary. Complete reviewer columns in a COPY of `results/annotation_review.csv` outside `results/` because rerunning overwrites generated files. Resolve disagreements and edit the canonical records in `data/pilot.json` if needed. Rerun the script after edits and update presentation numbers. Evidence anchors validate occurrence, not medical meaning. Add the partner's name to the presentation and document. Rehearse the 10-minute talk and submit slides/document to Canvas in advance using the actual Canvas deadline.

## Final evaluation boundary

The primary target is consequential omission; Preserved and Reasonable compression remain visible in annotation and per-category counts. The preliminary fixed-graph run is preserved at `results/final/preliminary_model_results.json`: both models had mean macro-F1 about 0.486 and detected zero consequential omissions. The final trainable comparison is in `results/final/model_results.json` and `model_metric_summary.json`. Labels, summary node membership, graph differences and exact matching outputs never enter model inputs. Paper-grouped splits and train-only preprocessing are required.

## Source rights and citations

Baron et al. (2023), doi:10.3390/ijerph20085452, CC BY 4.0.
Gale et al. (2024), doi:10.1136/bmjsem-2023-001774, CC BY-NC 4.0.
Siu et al. (2021), doi:10.1001/jamanetworkopen.2020.37199, CC BY 4.0.

Original author rights apply to source abstracts. Text typography is normalized and AI summaries are adaptations. Keep attribution and the noncommercial restriction for Gale et al. No patient data. This academic prototype does not provide medical advice.

Code and annotations were drafted with the ChatGPT coding assistant in this session. Review `docs/AI_DISCLOSURE.md` and retain this conversation as part of the prompt record.
