"""Final annotation-gated logistic regression and trainable two-layer GCN.

The prior fixed graph-averaging run is preserved as a preliminary record.
Final features are fitted on training papers only and exclude labels, summary
membership, and label-derived alignments.
"""
from __future__ import annotations
import argparse, csv, json, math, pathlib, random
from final_pipeline import LABELS, ROOT, read_annotations, read_json, source_units, text_graph

SEEDS = (17, 29, 41)
SEMANTIC_TYPES = ("population", "design", "intervention", "duration", "measurement", "outcome", "qualifier", "comparator", "time_point", "effect_uncertainty", "qualification")


def grouped_split(papers, gold, seed=17, split_sizes=(3, 3)):
    """Deterministic paper split: reserve positive-support papers for val/test when feasible."""
    ids = sorted(p["id"] for p in papers); positives = sorted(p["id"] for p in papers if any(gold[u["unit_id"]] == "Consequential omission" for u in source_units(p)))
    rng = random.Random(seed); shuffled = ids[:]; rng.shuffle(shuffled); test_n, val_n = split_sizes
    test_pos = positives[seed % len(positives)] if positives else None; val_pos = positives[(seed + 1) % len(positives)] if len(positives) > 1 else None
    test = [test_pos] if test_pos else []; val = [val_pos] if val_pos and val_pos not in test else []
    for pid in shuffled:
        if pid in test or pid in val: continue
        if len(test) < test_n: test.append(pid)
        elif len(val) < val_n: val.append(pid)
    return {pid for pid in ids if pid not in test and pid not in val}, set(val), set(test)


def class_counts(rows, paper_ids):
    labels = [label for pid, _, label in rows if pid in paper_ids]
    return {"units": len(labels), "positive": sum(labels), "negative": sum(1 - x for x in labels), "positive_papers": sorted({pid for pid, _, label in rows if pid in paper_ids and label})}


def tokens(text): return [w.lower() for w in text.replace("/", " ").replace("-", " ").split() if len(w) > 2]


def make_features(rows, train_papers):
    vocab = sorted({w for pid, unit, _ in rows if pid in train_papers for w in tokens(unit["text"])})
    type_index = {t: i for i, t in enumerate(SEMANTIC_TYPES)}; x = {}
    for _, unit, _ in rows:
        vec = [float(tokens(unit["text"]).count(w)) for w in vocab] + [0.0] * len(SEMANTIC_TYPES)
        if unit["type"] in type_index: vec[len(vocab) + type_index[unit["type"]]] = 1.0
        x[unit["unit_id"]] = vec
    return x, vocab, len(vocab) + len(SEMANTIC_TYPES)


def vectorize(texts, fit_ids):
    """Compatibility helper used by leakage tests: vocabulary comes from fit_ids only."""
    vocab = sorted({w for i in fit_ids for w in tokens(texts[i])})
    return [[float(tokens(text).count(w)) for w in vocab] for text in texts.values()], vocab


def sigmoid(x): return 1.0 / (1.0 + math.exp(-max(-30.0, min(30.0, x))))


def fit_linear(x, y, positive_weight=1.0, steps=350, lr=.04):
    w = [0.0] * len(x[0]); b = 0.0
    for _ in range(steps):
        for row, target in zip(x, y):
            err = (sigmoid(sum(a * z for a, z in zip(w, row)) + b) - target) * (positive_weight if target else 1.0)
            for j, z in enumerate(row): w[j] -= lr * err * z
            b -= lr * err
    return w, b


def linear_prob(model, x):
    w, b = model; return [sigmoid(sum(a * z for a, z in zip(w, row)) + b) for row in x]


def metrics(y, pred):
    """Non-recursive binary metrics regression target."""
    tp = sum(a == b == 1 for a, b in zip(y, pred)); fp = sum(a == 0 and b == 1 for a, b in zip(y, pred)); fn = sum(a == 1 and b == 0 for a, b in zip(y, pred)); tn = sum(a == b == 0 for a, b in zip(y, pred))
    precision = tp / max(1, tp + fp); recall = tp / max(1, tp + fn); pos = 2 * tp / max(1, 2 * tp + fp + fn); neg = 2 * tn / max(1, 2 * tn + fp + fn)
    return {"precision": precision, "recall": recall, "positive_f1": pos, "f1": pos, "macro_f1": (pos + neg) / 2, "confusion_matrix": [[tn, fp], [fn, tp]], "per_binary_class_f1": {"0": neg, "1": pos}}


def choose_threshold(y, probabilities):
    scores = []
    for threshold in [i / 20 for i in range(1, 20)]:
        m = metrics(y, [int(p >= threshold) for p in probabilities]); scores.append((m["positive_f1"], m["macro_f1"], -abs(threshold - .5), threshold))
    return max(scores)[3] if scores else .5


def source_adjacency(paper):
    nodes, edges = text_graph(paper, "source"); ids = [n["id"] for n in nodes]; ix = {node_id: i for i, node_id in enumerate(ids)}; n = len(ids); adj = [[float(i == j) for j in range(n)] for i in range(n)]
    for a, b, _ in edges:
        if a in ix and b in ix: adj[ix[a]][ix[b]] = 1.0; adj[ix[b]][ix[a]] = 1.0
    degrees = [sum(row) for row in adj]
    return ids, ix, [[adj[i][j] / math.sqrt(max(1.0, degrees[i]) * max(1.0, degrees[j])) for j in range(n)] for i in range(n)]


def adj_mul(adj, values): return [[sum(adj[i][j] * values[j][k] for j in range(len(values))) for k in range(len(values[0]))] for i in range(len(adj))]


def gcn_forward(graph, weights):
    w0, b0, w1, b1 = weights; ax = adj_mul(graph["adj"], graph["features"]); pre = [[sum(ax[i][k] * w0[k][h] for k in range(len(w0))) + b0[h] for h in range(len(b0))] for i in range(len(ax))]; hidden = [[max(0.0, z) for z in row] for row in pre]; ah = adj_mul(graph["adj"], hidden); logits = [sum(ah[i][h] * w1[h][0] for h in range(len(w1))) + b1[0] for i in range(len(ah))]
    return ax, pre, hidden, ah, [sigmoid(z) for z in logits]


def train_gcn(graphs, labels, train_units, dim, seed, hidden_dim=12, epochs=220, lr=.03, positive_weight=1.0):
    rng = random.Random(seed); w0 = [[rng.uniform(-.05, .05) for _ in range(hidden_dim)] for _ in range(dim)]; b0 = [0.0] * hidden_dim; w1 = [[rng.uniform(-.05, .05)] for _ in range(hidden_dim)]; b1 = [0.0]; initial = json.dumps([w0, b0, w1, b1], sort_keys=True); train_set = set(train_units); n_train = max(1, len(train_set))
    for _ in range(epochs):
        gw0 = [[0.0] * hidden_dim for _ in range(dim)]; gb0 = [0.0] * hidden_dim; gw1 = [[0.0] for _ in range(hidden_dim)]; gb1 = [0.0]
        for graph in graphs:
            ax, pre, hidden, ah, probs = gcn_forward(graph, (w0, b0, w1, b1)); dlogit = [0.0] * len(probs)
            for i, uid in enumerate(graph["node_ids"]):
                if uid not in train_set: continue
                dlogit[i] = (probs[i] - labels[uid]) * (positive_weight if labels[uid] else 1.0) / n_train; gb1[0] += dlogit[i]
                for h in range(hidden_dim): gw1[h][0] += ah[i][h] * dlogit[i]
            dh = [[0.0] * hidden_dim for _ in probs]
            for i in range(len(probs)):
                for j in range(len(probs)):
                    for h in range(hidden_dim): dh[j][h] += graph["adj"][i][j] * dlogit[i] * w1[h][0]
            dpre = [[dh[i][h] if pre[i][h] > 0 else 0.0 for h in range(hidden_dim)] for i in range(len(probs))]
            for i in range(len(probs)):
                for h in range(hidden_dim):
                    gb0[h] += dpre[i][h]
                    for k in range(dim): gw0[k][h] += ax[i][k] * dpre[i][h]
        for k in range(dim):
            for h in range(hidden_dim): w0[k][h] -= lr * gw0[k][h]
        for h in range(hidden_dim): b0[h] -= lr * gb0[h]; w1[h][0] -= lr * gw1[h][0]
        b1[0] -= lr * gb1[0]
    return (w0, b0, w1, b1), initial != json.dumps([w0, b0, w1, b1], sort_keys=True)


def load_gold(data, first, second, adjudicated):
    papers = read_json(data); expected = {(p["id"], u["unit_id"]) for p in papers for u in source_units(p)}; a, b = read_annotations(first, expected), read_annotations(second, expected); decisions = json.loads(pathlib.Path(adjudicated).read_text(encoding="utf-8"))["final_decisions"]; gold = {}
    disagreement_ids = {uid for uid in a if a[uid]["classification"] != b[uid]["classification"]}
    if set(decisions) != disagreement_ids: raise ValueError("Adjudication IDs must exactly match independent disagreements")
    for _, uid in sorted(expected, key=lambda z: z[1]):
        gold[uid] = a[uid]["classification"] if a[uid]["classification"] == b[uid]["classification"] else decisions.get(uid, "")
        if gold[uid] not in LABELS: raise ValueError(f"Missing adjudication for disagreement: {uid}")
    return papers, gold


def run(data, first, second, adjudicated, out_dir):
    papers, gold_labels = load_gold(data, first, second, adjudicated); out = pathlib.Path(out_dir); out.mkdir(parents=True, exist_ok=True); previous = out / "model_results.json"; preliminary = out / "preliminary_model_results.json"
    if previous.exists() and not preliminary.exists():
        old = json.loads(previous.read_text(encoding="utf-8")); old["comparison_type"] = "fixed_graph_averaging_preliminary"; preliminary.write_text(json.dumps(old, indent=2), encoding="utf-8")
    rows = [(p["id"], u, int(gold_labels[u["unit_id"]] == "Consequential omission")) for p in papers for u in source_units(p)]; all_results = []; predictions = []
    for seed in SEEDS:
        train, val, test = grouped_split(papers, gold_labels, seed); x, vocab, dim = make_features(rows, train); labels = {u["unit_id"]: label for _, u, label in rows}; train_labels = [labels[u["unit_id"]] for pid, u, _ in rows if pid in train]; pos_weight = max(1.0, sum(1 - y for y in train_labels) / max(1, sum(train_labels)))
        tr = [u["unit_id"] for pid, u, _ in rows if pid in train]; va = [u["unit_id"] for pid, u, _ in rows if pid in val]; te = [u["unit_id"] for pid, u, _ in rows if pid in test]
        lr_model = fit_linear([x[u] for u in tr], [labels[u] for u in tr], pos_weight); lr_val = dict(zip(va, linear_prob(lr_model, [x[u] for u in va]))); lr_test = dict(zip(te, linear_prob(lr_model, [x[u] for u in te]))); lr_threshold = choose_threshold([labels[u] for u in va], list(lr_val.values()))
        graphs = []
        for paper in papers:
            ids, ix, adj = source_adjacency(paper); features = [[0.0] * dim for _ in ids]
            for uid, i in ix.items():
                if uid in x: features[i] = x[uid]
            graphs.append({"paper_id": paper["id"], "node_ids": ids, "adj": adj, "features": features})
        gcn_model, updated = train_gcn(graphs, labels, tr, dim, seed, positive_weight=pos_weight); gcn_probs = {}
        for graph in graphs: gcn_probs.update({uid: prob for uid, prob in zip(graph["node_ids"], gcn_forward(graph, gcn_model)[-1])})
        gcn_val = {u: gcn_probs[u] for u in va}; gcn_test = {u: gcn_probs[u] for u in te}; gcn_threshold = choose_threshold([labels[u] for u in va], [gcn_val[u] for u in va])
        split = {"train": sorted(train), "validation": sorted(val), "test": sorted(test), "class_counts": {"train": class_counts(rows, train), "validation": class_counts(rows, val), "test": class_counts(rows, test)}, "positive_support_policy": "one positive paper reserved for validation and one for test when feasible; remaining papers fill target sizes"}
        result = {"seed": seed, "split": split, "vocabulary_size": len(vocab), "positive_weight": pos_weight, "weights_updated": updated, "models": {}}
        for model_name, probs, threshold in (("logistic_regression", lr_test, lr_threshold), ("trainable_two_layer_gcn", gcn_test, gcn_threshold)):
            truth = [labels[u] for u in te]; pred = [int(probs[u] >= threshold) for u in te]; result["models"][model_name] = {"threshold_from_validation": threshold, "validation_positive_support": sum(labels[u] for u in va), "test_positive_support": sum(truth), "metrics": metrics(truth, pred)}
            for uid in te:
                actual, prediction = labels[uid], int(probs[uid] >= threshold); predictions.append({"seed": seed, "model": model_name, "paper_id": next(pid for pid, u, _ in rows if u["unit_id"] == uid), "unit_id": uid, "gold": actual, "probability": round(probs[uid], 8), "prediction": prediction, "error_type": "false_positive" if prediction and not actual else "false_negative" if actual and not prediction else "true_positive" if prediction else "true_negative"})
        all_results.append(result)
    summary = {"comparison_type": "trainable_two_layer_gcn_vs_logistic_regression", "positive_label": "Consequential omission", "seeds": list(SEEDS), "results": all_results, "notes": "Validation selects thresholds; test papers are held out. Test positive support is reported per seed."}; (out / "model_results.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    with (out / "per_unit_predictions.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["seed", "model", "paper_id", "unit_id", "gold", "probability", "prediction", "error_type"]); w.writeheader(); w.writerows(predictions)
    metric_summary = {}
    for model in ("logistic_regression", "trainable_two_layer_gcn"):
        metric_summary[model] = {}
        for metric in ("precision", "recall", "positive_f1", "macro_f1"):
            values = [r["models"][model]["metrics"][metric] for r in all_results]; mean = sum(values) / len(values); sd = math.sqrt(sum((v - mean) ** 2 for v in values) / max(1, len(values) - 1)); metric_summary[model][metric] = {"mean": mean, "sample_sd": sd, "values": values}
    (out / "model_metric_summary.json").write_text(json.dumps(metric_summary, indent=2), encoding="utf-8")
    return summary


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--data", default=ROOT / "data/final_corpus.json"); ap.add_argument("--pratiksha", default=ROOT / "annotations/pratiksha_annotations.csv"); ap.add_argument("--natalie", default=ROOT / "annotations/natalie_annotations.csv"); ap.add_argument("--adjudicated", default=ROOT / "annotations/adjudicated.json"); ap.add_argument("--output", default=ROOT / "results/final"); args = ap.parse_args(); print(json.dumps(run(args.data, args.pratiksha, args.natalie, args.adjudicated, args.output), indent=2))
