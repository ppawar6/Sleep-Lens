import csv, importlib.util, json, pathlib, sys, tempfile, unittest

P = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(P / "src"))
spec = importlib.util.spec_from_file_location("final_pipeline", P / "src" / "final_pipeline.py")
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)


class FinalPipelineTests(unittest.TestCase):
    def setUp(self): self.data = P / "data" / "pilot.json"

    def test_graphs_are_independent_and_have_stats(self):
        for paper in m.read_json(self.data):
            source, _ = m.text_graph(paper, "source"); summary, _ = m.text_graph(paper, "summary")
            self.assertTrue(source and summary)
            self.assertNotEqual({n["id"] for n in source}, {n["id"] for n in summary})
            self.assertIn("density", m.graph_stats(summary, []))
            self.assertTrue(m.align_graphs(paper))

    def test_prepare_worksheets_are_blank_and_matching(self):
        with tempfile.TemporaryDirectory() as d:
            m.prepare_annotations(self.data, d)
            for name in ("pratiksha", "natalie"):
                with (pathlib.Path(d) / f"{name}_annotations.csv").open(encoding="utf-8-sig") as f:
                    rows = list(csv.DictReader(f))
                self.assertEqual(len(rows), 30)
                self.assertTrue(all(not r["classification"] and not r["rationale"] for r in rows))

    def test_agreement_kappa_known_values(self):
        self.assertAlmostEqual(m.kappa(["Preserved", "Preserved"], ["Preserved", "Preserved"]), 0.0)  # undefined case is explicit
        self.assertAlmostEqual(m.kappa(["Preserved", "Consequential omission"], ["Preserved", "Reasonable compression"]), 1 / 3)

    def test_agreement_rejects_blank_files(self):
        with tempfile.TemporaryDirectory() as d:
            m.prepare_annotations(self.data, d)
            with self.assertRaises(ValueError): m.agreement(self.data, pathlib.Path(d) / "pratiksha_annotations.csv", pathlib.Path(d) / "natalie_annotations.csv", d)

    def test_graph_exports_include_evidence(self):
        with tempfile.TemporaryDirectory() as d:
            rows = m.run_graphs(self.data, d)
            self.assertEqual(len(rows), 6)
            self.assertTrue((pathlib.Path(d) / "P01_source_final.graphml").is_file())
            self.assertTrue((pathlib.Path(d) / "P01_alignments.json").is_file())

    def test_grouped_split_has_no_paper_overlap(self):
        spec2 = importlib.util.spec_from_file_location("train_models", P / "src" / "train_models.py")
        tm = importlib.util.module_from_spec(spec2); spec2.loader.exec_module(tm)
        papers = m.read_json(self.data)
        gold = {c["id"]: ("Consequential omission" if c["status"] == "omitted" else "Preserved") for p in papers for c in p["claims"]}
        train, val, test = tm.grouped_split(papers, gold, 17)
        self.assertEqual(set().union(train, val, test), {"P01", "P02", "P03"})
        self.assertFalse(train & val or train & test or val & test)

    def test_feature_fit_uses_training_vocabulary_only(self):
        texts = {"train": "sleep exercise", "test": "sleep unseenword"}
        spec2 = importlib.util.spec_from_file_location("train_models", P / "src" / "train_models.py")
        tm = importlib.util.module_from_spec(spec2); spec2.loader.exec_module(tm)
        x, vocab = tm.vectorize(texts, {"train"})
        self.assertIn("sleep", vocab); self.assertNotIn("unseenword", vocab); self.assertEqual(len(x[0]), len(x[1]))

    def test_metrics_regression_is_non_recursive(self):
        spec2 = importlib.util.spec_from_file_location("train_models", P / "src" / "train_models.py")
        tm = importlib.util.module_from_spec(spec2); spec2.loader.exec_module(tm)
        result = tm.metrics([0, 1], [0, 0])
        self.assertEqual(result["positive_f1"], 0.0)
        self.assertEqual(result["confusion_matrix"], [[1, 0], [1, 0]])

    def test_trainable_gcn_updates_weights(self):
        spec2 = importlib.util.spec_from_file_location("train_models", P / "src" / "train_models.py")
        tm = importlib.util.module_from_spec(spec2); spec2.loader.exec_module(tm)
        graph = {"node_ids": ["u1", "u2"], "adj": [[1.0, .5], [.5, 1.0]], "features": [[1.0, 0.0], [0.0, 1.0]]}
        _, updated = tm.train_gcn([graph], {"u1": 1, "u2": 0}, ["u1", "u2"], 2, 17, hidden_dim=4, epochs=4)
        self.assertTrue(updated)

    def test_prepare_preserves_existing_rating_on_rerun(self):
        with tempfile.TemporaryDirectory() as d:
            m.prepare_annotations(self.data, d)
            target = pathlib.Path(d) / "pratiksha_annotations.csv"
            with target.open(encoding="utf-8-sig") as f:
                rows = list(csv.DictReader(f))
            rows[0]["classification"] = "Preserved"; rows[0]["evidence"] = "Twenty-four women"; rows[0]["rationale"] = "Existing reviewer entry"; rows[0]["issue"] = ""
            with target.open("w", newline="", encoding="utf-8-sig") as f:
                w = csv.DictWriter(f, fieldnames=rows[0].keys()); w.writeheader(); w.writerows(rows)
            m.prepare_annotations(self.data, d)
            with target.open(encoding="utf-8-sig") as f:
                kept = list(csv.DictReader(f))[0]
            self.assertEqual(kept["classification"], "Preserved"); self.assertEqual(kept["rationale"], "Existing reviewer entry")

    def test_draft_contains_only_rows_with_saved_summary(self):
        with tempfile.TemporaryDirectory() as d:
            count = m.prepare_draft(self.data, pathlib.Path(d) / "draft.csv")
            self.assertEqual(count, 30)

    def test_keyed_summary_merge_updates_only_additional_records(self):
        with tempfile.TemporaryDirectory() as d:
            corpus = pathlib.Path(d) / "final_corpus.json"
            corpus.write_text((P / "data" / "final_corpus.json").read_text(encoding="utf-8"), encoding="utf-8")
            merged = m.merge_summaries(corpus, P / "data" / "sleep_lens_summaries.json")
            self.assertEqual(len(merged), 12)
            data = json.loads(corpus.read_text(encoding="utf-8"))
            p08 = next(p for p in data["additional"] if p["id"] == "P08")
            self.assertEqual(p08["summary_status"], "available")
            self.assertTrue(p08["summary"])


if __name__ == "__main__": unittest.main()
