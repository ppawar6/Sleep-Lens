# Validation log

| Input/command | Expected outcome | Actual outcome | Fix or note |
|---|---|---|---|
| `python src/run_pilot.py --no-plots` | Replay 3-paper pilot and write standard outputs | PASS: 3 papers, 30 selected units, 20 provisional preserved, 10 provisional omitted | Pilot remains unchanged and separate |
| `python src/final_pipeline.py prepare-annotations` | Two matching worksheets for the final corpus | PASS: generated matching worksheets for 114 selected units; existing reviewer fields are merged by paper/unit ID | Reviewer-owned files are outside `results/`; all 15 papers now have source and summary text |
| `python src/final_pipeline.py merge-summaries` | Merge keyed P04–P15 summaries and provenance | PASS: 12 summary records merged by paper ID | The 30-row draft is not read or modified |
| `python src/final_pipeline.py prepare-annotations` after summary merge | Preserve reviewer fields and remove blank summaries | PASS: 114 rows in each worksheet, identical identity fields, 0 blank summaries | Existing reviewer fields remain protected |
| `python src/final_pipeline.py graphs` | Independent source/summary graphs and statistics | PASS: 30 GraphML files, 15 alignment files, final statistics JSON | Summary graphs for unavailable new summaries contain only study nodes and are flagged in corpus metadata |
| `python src/final_pipeline.py agreement` with blank worksheets | Refuse to calculate agreement | PASS: validation rejects unlabeled rows | No agreement is invented |
| `python -m unittest discover -s tests -v` | Existing and focused tests pass | PASS: 16 tests | Added graph independence, grouped split, train-vocabulary, draft, and rerun-preservation checks |
| `python src/train_models.py` before annotation completion | Refuse final evaluation | PENDING by design: requires two completed files and adjudication | Fixture metrics are not generated or reported |

## Remaining validation inputs

The only required human inputs are the completed worksheet files and, for disagreements, `annotations/adjudicated_decisions.csv` with `unit_id,final_label`. Once available, run `python src/final_pipeline.py agreement`, import adjudication, and then `python src/train_models.py`.

The resumable one-command entry point is `python src/final_pipeline.py finalize`; it computes agreement first and runs the final models after `annotations/adjudicated.json` is present.
