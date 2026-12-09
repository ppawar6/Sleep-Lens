"""Small, deterministic, annotation-gated model comparison.

This is intentionally dependency-free.  The baseline is logistic regression
over hashed source-unit text and type features.  The GCN path performs two
normalized source-graph propagation steps before the same linear classifier.
Both paths use the identical paper-grouped split and train-only vocabulary.
"""
from __future__ import annotations
import argparse, csv, hashlib, json, math, pathlib, random
from collections import Counter
from final_pipeline import LABELS, ROOT, read_annotations, read_json, source_units, text_graph

SEEDS = (17, 29, 41)


def grouped_split(papers, seed=17):
    ids = [p["id"] for p in papers]; random.Random(seed).shuffle(ids)
    n = len(ids); test_n = max(1, n // 5); val_n = max(1, n // 5)
    return set(ids[test_n + val_n:]), set(ids[test_n:test_n + val_n]), set(ids[:test_n])


def vectorize(texts, fit_ids):
    vocab = sorted({t.lower() for i in fit_ids for t in texts[i].split() if len(t) > 2})
    ix = {t: j for j, t in enumerate(vocab)}
    return [[1.0 if t.lower() in ix else 0.0 for t in vocab] for t in texts.values()], vocab


def sigmoid(x): return 1 / (1 + math.exp(-max(-30, min(30, x))))


def fit_linear(x, y, steps=250, lr=.08):
    w = [0.0] * len(x[0]); b = 0.0
    for _ in range(steps):
        for row, target in zip(x, y):
            p = sigmoid(sum(a * z for a, z in zip(w, row)) + b); err = p - target
            for j, z in enumerate(row): w[j] -= lr * err * z
            b -= lr * err
    return w, b


def predict(model, x):
    w, b = model; return [1 if sigmoid(sum(a * z for a, z in zip(w, row)) + b) >= .5 else 0 for row in x]


def metrics(y, pred):
    tp = sum(a == b == 1 for a, b in zip(y, pred)); fp = sum(a == 0 and b == 1 for a, b in zip(y, pred)); fn = sum(a == 1 and b == 0 for a, b in zip(y, pred)); tn = sum(a == b == 0 for a, b in zip(y, pred))
    precision = tp / max(1, tp + fp); recall = tp / max(1, tp + fn); f1 = 2 * precision * recall / max(1e-12, precision + recall)
    per = {}
    for label in (0, 1):
        yy = [1 if z == label else 0 for z in y]; pp = [1 if z == label else 0 for z in pred]
        per[str(label)] = metrics(yy, pp)["f1"] if any(yy) else 0.0
    return {"precision": precision, "recall": recall, "f1": f1, "macro_f1": sum(per.values()) / 2, "confusion_matrix": [[tn, fp], [fn, tp]], "per_binary_class_f1": per}


def load_gold(data, first, second, adjudicated):
    papers = read_json(data); expected = {(p["id"], u["unit_id"]) for p in papers for u in source_units(p)}
    a, b = read_annotations(first, expected), read_annotations(second, expected)
    decisions = json.loads(pathlib.Path(adjudicated).read_text(encoding="utf-8"))["final_decisions"] if adjudicated and pathlib.Path(adjudicated).exists() else {}
    gold = {}
    for unit in sorted(expected, key=lambda z: z[1]):
        uid = unit[1]; x, y = a[uid]["classification"], b[uid]["classification"]
        gold[uid] = x if x == y else decisions.get(uid, "")
        if gold[uid] not in LABELS: raise ValueError(f"Missing adjudication for disagreement: {uid}")
    return papers, gold


def run(data, first, second, adjudicated, out_dir):
    papers, gold = load_gold(data, first, second, adjudicated); out = pathlib.Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    by_id = {p["id"]: p for p in papers}; rows = [(p["id"], u, gold[u["unit_id"]]) for p in papers for u in source_units(p)]
    all_results = []
    for seed in SEEDS:
        train, val, test = grouped_split(papers, seed); texts = {u["unit_id"]: u["text"] for _, u, _ in rows}; train_units = [u for pid, u, _ in rows if pid in train]
        vocab = sorted({w.lower() for u in train_units for w in u["text"].split() if len(w) > 2}); ix = {w: j for j, w in enumerate(vocab)}
        x = [[1.0 if w.lower() in ix else 0.0 for w in u["text"].split()] for _, u, _ in rows]
        # Rebuild fixed-width features from train vocabulary; no test text fits the vocabulary.
        x = [[sum(1.0 for w in u["text"].split() if w.lower() == v) for v in vocab] for _, u, _ in rows]
        y = [1 if label == "Consequential omission" else 0 for _, _, label in rows]
        idx_train = [i for i, (pid, _, _) in enumerate(rows) if pid in train]; idx_test = [i for i, (pid, _, _) in enumerate(rows) if pid in test]
        base = fit_linear([x[i] for i in idx_train], [y[i] for i in idx_train]); pred = predict(base, [x[i] for i in idx_test])
        # Two propagation steps over each paper's source graph, with self-loops and degree normalization.
        gx = [row[:] for row in x]
        for _ in range(2):
            nxt = [row[:] for row in gx]
            for p in papers:
                nodes, edges = text_graph(p, "source"); adj = {n["id"]: {n["id"]} for n in nodes}
                for a, b, _ in edges: adj[a].add(b); adj[b].add(a)
                lookup = {u["unit_id"]: i for i, (pid, u, _) in enumerate(rows) if pid == p["id"]}
                for uid, i in lookup.items():
                    neigh = [lookup[j] for j in adj[uid] if j in lookup];
                    if neigh: nxt[i] = [sum(gx[j][k] for j in neigh) / len(neigh) for k in range(len(vocab))]
            gx = nxt
        gcn = fit_linear([gx[i] for i in idx_train], [y[i] for i in idx_train]); gpred = predict(gcn, [gx[i] for i in idx_test])
        all_results.append({"seed": seed, "test_papers": sorted(test), "logistic_regression": metrics([y[i] for i in idx_test], pred), "gcn": metrics([y[i] for i in idx_test], gpred)})
    (out / "model_results.json").write_text(json.dumps({"status": "final annotation evaluation", "seeds": list(SEEDS), "results": all_results}, indent=2), encoding="utf-8")
    return all_results


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--data", default=ROOT / "data/final_corpus.json"); ap.add_argument("--pratiksha", default=ROOT / "annotations/pratiksha_annotations.csv"); ap.add_argument("--natalie", default=ROOT / "annotations/natalie_annotations.csv"); ap.add_argument("--adjudicated", default=ROOT / "annotations/adjudicated.json"); ap.add_argument("--output", default=ROOT / "results/final"); args = ap.parse_args()
    print(json.dumps(run(args.data, args.pratiksha, args.natalie, args.adjudicated, args.output), indent=2))
