# Sleep-Lens: exercise and sleep summary omission pilot + final mode

Midterm first evidence for EM 626, AI/ML for Systems, Professor Carlo Lipizzi.

**Status:** the midterm pilot remains reproducible as a separate mode. Final-mode preparation now contains **15 source-verified PMID records**, including P08's publisher Summary. New summaries are not fabricated; they remain flagged as unavailable until generated from the saved prompt. No human agreement or final model result is claimed until both worksheets are completed.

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

Open `results/interactive_graphs.html` in a browser. Inspect `results/results.json`, `graph_statistics.csv`, `annotation_review.csv`, PNG/SVG plots and GraphML files. All output is regenerated from `data/pilot.json`.

## Final workflow (offline)

1. Review `data/selection_protocol.md` and import additional source records into `data/corpus_manifest.csv`; only records with `eligibility=eligible` and `reuse_verified=verified` are counted as verified.
2. Prepare two blank, independent worksheets (never place completed files under `results/`):

   `python src/final_pipeline.py prepare-annotations`

   Fill [annotations/pratiksha_annotations.csv](annotations/pratiksha_annotations.csv) and [annotations/natalie_annotations.csv](annotations/natalie_annotations.csv) independently. Use the exact labels and complete evidence/rationale fields.
3. After both are complete, compute agreement and disagreements:

   `python src/final_pipeline.py agreement`

   This writes `results/final/agreement.json` and `results/final/disagreements.csv`. It refuses blank or mismatched worksheets and never invents judgments.
4. After adjudicating only the disagreements in a separate CSV with columns `unit_id,final_label`, import them without overwriting the originals:

   `python src/final_pipeline.py import-adjudication --decisions annotations/adjudicated_decisions.csv`

5. Reproduce independently extracted graphs:

   `python src/final_pipeline.py graphs`

6. After adjudication, run the paper-grouped model comparison:

   `python src/train_models.py`

   Or use the single resumable command `python src/final_pipeline.py finalize`: it always recomputes agreement, then runs final models once `annotations/adjudicated.json` exists.

   This writes `results/final/model_results.json` only when both worksheets and all disagreements are resolved. It uses fixed seeds 17, 29, and 41, the same train-only source-unit text features for logistic regression and a two-step normalized source-graph propagation head for the GCN.

To merge saved summaries supplied in the keyed summary file and regenerate worksheets:

```powershell
& '.venv\Scripts\python.exe' src\final_pipeline.py merge-summaries
& '.venv\Scripts\python.exe' src\final_pipeline.py prepare-annotations
```

The final model path is intentionally annotation-gated. No credentials or live model calls are required for the preparation, graph, and agreement steps. Exact prompt text and provenance disclosures are in `prompts/FINAL_PROMPTS.md` and `data/provenance.json`.

## What the first evidence actually shows

The saved summaries retain 20 of 30 selected information units and omit 10 under the provisional annotation scheme. These descriptive counts are conditional on our chosen units and summaries. They do not estimate general LLM performance. Source graphs cover the ten selected units per paper, not every fact in the abstract. Summary graphs project retained units into the same schema. Smaller summary graphs are expected by construction.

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

The final comparison remains gated on completed independent annotations. Its planned primary target is consequential omission; Preserved and Reasonable compression remain visible as separate categories. Labels, summary node membership, graph differences and exact matching outputs must never enter model inputs. Paper-grouped splits and train-only preprocessing are required. Fixture metrics, if used to verify code, are excluded from report, slides, and final results.

## Source rights and citations

Baron et al. (2023), doi:10.3390/ijerph20085452, CC BY 4.0.
Gale et al. (2024), doi:10.1136/bmjsem-2023-001774, CC BY-NC 4.0.
Siu et al. (2021), doi:10.1001/jamanetworkopen.2020.37199, CC BY 4.0.

Original author rights apply to source abstracts. Text typography is normalized and AI summaries are adaptations. Keep attribution and the noncommercial restriction for Gale et al. No patient data. This academic prototype does not provide medical advice.

Code and annotations were drafted with the ChatGPT coding assistant in this session. Review `docs/AI_DISCLOSURE.md` and retain this conversation as part of the prompt record.
