# Validation log

| Input/command | Expected outcome | Actual outcome | Fix or note |
|---|---|---|---|
| `python src/run_pilot.py --no-plots` | Replay 3-paper pilot and write standard outputs | PASS: 3 papers, 30 selected units, 20 provisional preserved, 10 provisional omitted | Pilot remains unchanged and separate |
| `python src/final_pipeline.py prepare-annotations` | Two blank 30-row worksheets | PASS: generated `annotations/pratiksha_annotations.csv` and `annotations/natalie_annotations.csv` | Reviewer-owned files are outside `results/` |
| `python src/final_pipeline.py graphs` | Independent source/summary graphs and statistics | PASS: 6 GraphML files, 3 alignment files, final statistics JSON | Summary graph reads summary text, not pilot status |
| `python src/final_pipeline.py agreement` with blank worksheets | Refuse to calculate agreement | PASS: validation rejects unlabeled rows | No agreement is invented |
| `python -m unittest discover -s tests -v` | Existing and focused tests pass | PASS: 14 tests | Added graph independence, grouped split, and train-vocabulary checks |
| `python src/train_models.py` before annotation completion | Refuse final evaluation | PENDING by design: requires two completed files and adjudication | Fixture metrics are not generated or reported |

## Remaining validation inputs

The only required human inputs are the completed worksheet files and, for disagreements, `annotations/adjudicated_decisions.csv` with `unit_id,final_label`. Once available, run `python src/final_pipeline.py agreement`, import adjudication, and then `python src/train_models.py`.

The resumable one-command entry point is `python src/final_pipeline.py finalize`; it computes agreement first and runs the final models after `annotations/adjudicated.json` is present.
