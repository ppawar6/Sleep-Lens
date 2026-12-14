# Validation log

| Input/command | Expected outcome | Actual outcome | Fix or note |
|---|---|---|---|
| `python src/run_pilot.py --no-plots` | Replay 3-paper pilot and write standard outputs | PASS: 3 papers, 30 selected units, 20 provisional preserved, 10 provisional omitted | Pilot remains unchanged and separate |
| `python src/final_pipeline.py prepare-annotations` | Two matching worksheets for the final corpus | PASS: 114 rows per worksheet, identical IDs, zero blank summaries; existing fields are merged by paper/unit ID | Reviewer-owned files are outside `results/` |
| `python src/final_pipeline.py merge-summaries` | Merge keyed P04–P15 summaries and provenance | PASS: 12 summary records merged by paper ID | The 30-row draft is not read or modified |
| `python src/final_pipeline.py prepare-annotations` after summary merge | Preserve reviewer fields and remove blank summaries | PASS: 114 rows in each worksheet, identical identity fields, 0 blank summaries | Existing reviewer fields remain protected |
| `python src/final_pipeline.py graphs` | Independent source/summary graphs and statistics | PASS: final GraphML, 15 alignment files, and statistics JSON | Summary graphs are extracted from summary text |
| `python src/final_pipeline.py agreement` | Compute original pre-adjudication agreement | PASS: 89/114 (78.1%), kappa 0.571944, 25 disagreements | Original worksheets preserved |
| `python src/train_models.py` | Run preliminary record and final comparison | PASS: preliminary fixed graph result preserved; final logistic and trainable GCN outputs saved for seeds 17, 29, 41 | GCN weights updated for every seed; positive support reported in each split |
| `python src/final_pipeline.py reader-feedback` | Export passage-tied feedback | PASS: 104/114 non-consequential units; indicator 0.9123 | Descriptive indicator, not clinical trust |
| `python -m py_compile src/final_pipeline.py src/train_models.py` | No syntax errors | PASS | — |
| `python -m unittest discover -s tests -v` | Full suite and focused regressions pass | PASS: 19 tests | Includes metrics recursion, GCN weight update, grouped split, graph independence, and train-only vocabulary |

## Remaining validation inputs

The saved inputs are complete for this run. Restricted source text remains local under `data/local_inputs/`; a fresh checkout must restore those inputs and the keyed saved summaries before running `merge-summaries`.

The resumable one-command entry point is `python src/final_pipeline.py finalize`; it computes agreement first and runs the final models after `annotations/adjudicated.json` is present.
