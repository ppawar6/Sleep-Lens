"""Reproducible final-mode pipeline for Sleep-Lens.

The pilot remains in :mod:`run_pilot`.  This module adds the final workflow:
source-first unit sheets, independent annotation agreement, text-derived
source/summary graphs, and an annotation-gated evaluation path.  It uses only
the Python standard library so the preparation and agreement steps run offline.
"""
from __future__ import annotations

import argparse, csv, hashlib, json, math, pathlib, re, statistics, xml.etree.ElementTree as ET
from collections import Counter, defaultdict

ROOT = pathlib.Path(__file__).resolve().parents[1]
LABELS = ("Preserved", "Consequential omission", "Reasonable compression")
ISSUES = ("", "Partial coverage", "Contradictory coverage", "Unsupported summary claim", "Overweighted claim")
TYPES = ("population", "design", "intervention", "comparator", "outcome", "time_point", "effect_uncertainty", "qualification")
WORD_RE = re.compile(r"[A-Za-z0-9%]+")


def read_json(path):
    path = pathlib.Path(path)
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, dict) and "base" in data and "additional" in data:
        base_path = path.parent / data["base"]
        base = read_json(base_path)
        return base + data["additional"]
    return data


def source_units(paper):
    """Return source-first units; status/reviewer fields are deliberately ignored."""
    return [{"unit_id": c["id"], "type": c["type"], "text": c["text"],
             "source_passage": c["source_anchor"]} for c in paper["claims"]]


def sentences(text):
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s.strip()]


def semantic_type(text):
    t = text.lower()
    if any(x in t for x in ("exercise", "tai chi", "activity break", "sitting")): return "intervention"
    if any(x in t for x in ("control", "comparator", "versus", "compared")): return "comparator"
    if any(x in t for x in ("ci", "p =", "p<", "significant", "mean", "%")): return "effect_uncertainty"
    if any(x in t for x in ("week", "month", "night", "24-hour", "follow-up")): return "time_point"
    if any(x in t for x in ("random", "trial", "crossover", "parallel")): return "design"
    if any(x in t for x in ("participant", "women", "adults", "aged")): return "population"
    if any(x in t for x in ("sleep", "insomnia", "wake", "awakening", "efficiency")): return "outcome"
    return "qualification"


def tokens(text):
    return set(x.lower() for x in WORD_RE.findall(text))


def text_graph(paper, version):
    """Build each graph from its own text.  No saved status or model output is read."""
    if version == "source":
        units = source_units(paper)
        nodes = [{"id": paper["id"], "text": paper["short"], "type": "study", "evidence": ""}]
        nodes += [{"id": u["unit_id"], "text": u["text"], "type": u["type"], "evidence": u["source_passage"]} for u in units]
        edges = [(paper["id"], u["unit_id"], "has_" + u["type"]) for u in units]
    elif version == "summary":
        nodes = [{"id": paper["id"], "text": paper["short"], "type": "study", "evidence": ""}]
        units = []
        for i, sentence in enumerate(sentences(paper["summary"]), 1):
            u = {"unit_id": f"{paper['id']}_S{i:02d}", "text": sentence, "type": semantic_type(sentence), "source_passage": sentence}
            units.append(u)
            nodes.append({"id": u["unit_id"], "text": sentence, "type": u["type"], "evidence": sentence})
        edges = [(paper["id"], u["unit_id"], "states_" + u["type"]) for u in units]
    else:
        raise ValueError("version must be source or summary")
    # Structural relations are text-derived and intentionally conservative.
    interventions = [n for n in nodes if n["type"] == "intervention"]
    outcomes = [n for n in nodes if n["type"] in ("outcome", "effect_uncertainty")]
    if interventions:
        edges += [(interventions[0]["id"], n["id"], "relates_to") for n in outcomes]
    return nodes, edges


def align_graphs(paper):
    source, _ = text_graph(paper, "source")
    summary, _ = text_graph(paper, "summary")
    aligned = []
    for s in source:
        if s["type"] == "study": continue
        best = None
        for t in summary:
            if t["type"] == "study": continue
            overlap = len(tokens(s["text"]) & tokens(t["text"]))
            score = overlap / max(1, len(tokens(s["text"])))
            if best is None or score > best["score"]: best = {"source_id": s["id"], "summary_id": t["id"], "score": round(score, 4), "source_evidence": s["evidence"], "summary_evidence": t["evidence"]}
        if best and best["score"] > 0: aligned.append(best)
    return aligned


def graph_stats(nodes, edges):
    degree = Counter(n["id"] for n in nodes)
    for a, b, _ in edges: degree[a] += 1; degree[b] += 1
    n = len(nodes)
    return {"nodes": n, "edges": len(edges), "density": round(len(edges) / max(1, n * (n - 1)), 6),
            "semantic_types": dict(Counter(n["type"] for n in nodes)),
            "degree": dict(sorted(degree.items()))}


def write_graphml(nodes, edges, path):
    ns = "http://graphml.graphdrawing.org/xmlns"; ET.register_namespace("", ns)
    root = ET.Element("{" + ns + "}graphml")
    for key, attr in (("text", "text"), ("type", "type"), ("evidence", "evidence"), ("relation", "relation")):
        ET.SubElement(root, "{" + ns + "}key", id=key, **{"for": "edge" if key == "relation" else "node", "attr.name": attr, "attr.type": "string"})
    g = ET.SubElement(root, "{" + ns + "}graph", edgedefault="directed")
    for n in nodes:
        e = ET.SubElement(g, "{" + ns + "}node", id=n["id"])
        for k in ("text", "type", "evidence"): ET.SubElement(e, "{" + ns + "}data", key=k).text = n.get(k, "")
    for i, (a, b, r) in enumerate(edges):
        e = ET.SubElement(g, "{" + ns + "}edge", id=f"e{i}", source=a, target=b)
        ET.SubElement(e, "{" + ns + "}data", key="relation").text = r
    ET.ElementTree(root).write(path, encoding="utf-8", xml_declaration=True)


def prepare_annotations(data_path, out_dir):
    papers = read_json(data_path); out = pathlib.Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    fields = ["paper_id", "unit_id", "source_passage", "summary", "classification", "evidence", "rationale", "issue"]
    base_rows = [{"paper_id": p["id"], "unit_id": u["unit_id"], "source_passage": u["source_passage"], "summary": p["summary"], "classification": "", "evidence": "", "rationale": "", "issue": ""} for p in papers for u in source_units(p)]
    for name in ("pratiksha", "natalie"):
        rows = [dict(row) for row in base_rows]
        existing = {}
        target = out / f"{name}_annotations.csv"
        if target.exists():
            with target.open(newline="", encoding="utf-8-sig") as f:
                existing = {(r.get("paper_id", ""), r.get("unit_id", "")): r for r in csv.DictReader(f)}
        for row in rows:
            prior = existing.get((row["paper_id"], row["unit_id"]), {})
            for key in ("classification", "evidence", "rationale", "issue"):
                if prior.get(key, "").strip(): row[key] = prior[key]
        with target.open("w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=fields); w.writeheader(); w.writerows(rows)
    (out / "README.md").write_text("# Independent annotation worksheets\n\nFill only one reviewer file. Use exactly the three labels and record a passage and rationale. These files are outside `results/` so generated outputs cannot overwrite them.\n\nLabels: **Preserved** = the summary conveys the unit accurately; **Consequential omission** = the summary omits or materially loses a detail needed to interpret the finding; **Reasonable compression** = shorter wording preserves the unit's meaning and decision-relevant qualification. Use `issue` for partial, contradictory, unsupported, or overweighted coverage.\n", encoding="utf-8")


def prepare_draft(data_path, out_path):
    papers = read_json(data_path)
    special = {
        "P01_C07": ("Reasonable compression", "monitored core temperature", "The summary retains core-temperature monitoring; the minimum 24-hour duration is a measurement detail that can be shortened without changing the main comparison.", ""),
        "P01_C09": ("Consequential omission", "changes in objective sleep measures and temperature rhythms", "The summary mentions temperature-rhythm changes but drops the reported lower batyphase value and larger amplitude, losing direction-specific findings.", "Partial coverage"),
        "P01_C10": ("Consequential omission", "temperature changes potentially contributing to the sleep response", "The summary mentions a possible temperature contribution but omits the reported correlation between insomnia evolution and night-time temperature measures.", "Partial coverage"),
        "P02_C02": ("Reasonable compression", "Twenty-eight adults", "The summary retains the total adult sample and trial context; the subgroup count of 20 women can be shortened without changing the main comparison.", ""),
        "P02_C03": ("Reasonable compression", "Twenty-eight adults", "The summary retains the adult population and sample size; the mean age is useful context but its omission does not change the reported intervention comparison.", ""),
        "P02_C07": ("Consequential omission", "No supporting summary passage; unit absent.", "The summary says sleep duration increased but drops the reported 27.7-minute estimate and 95% confidence interval, so magnitude and uncertainty are unavailable.", ""),
        "P02_C09": ("Consequential omission", "did not significantly change sleep efficiency or awakenings", "The summary reports null effects for efficiency and awakenings but omits the null wake-after-sleep-onset result and its estimate, leaving the sleep-quality interpretation incomplete.", "Partial coverage"),
        "P03_C03": ("Reasonable compression", "320 adults aged 60 or older with chronic insomnia", "The summary preserves the total sample, age and insomnia population; the 80% women composition can be shortened without changing the trial's main comparison.", ""),
        "P03_C08": ("Consequential omission", "better sleep efficiency", "The summary conveys improved sleep efficiency but drops the exercise-versus-control effect size and 95% confidence interval, which affects how large and certain the benefit appears.", "Partial coverage"),
        "P03_C10": ("Consequential omission", "No supporting summary passage; unit absent.", "The summary reports sustained benefits but omits the authors' qualification that absolute improvements in sleep parameters were modest.", "")
    }
    fields = ["paper_id", "unit_id", "source_passage", "summary", "classification", "evidence", "rationale", "issue"]
    rows = []
    for p in papers:
        for c in p.get("claims", []):
            if not p.get("summary"):
                continue
            if c["id"] in special:
                label, evidence, rationale, issue = special[c["id"]]
            elif c.get("status") == "preserved":
                label, evidence, rationale, issue = "Preserved", c.get("summary_evidence", ""), "The summary passage conveys the same unit meaning by direct wording or paraphrase.", ""
            else:
                label, evidence, rationale, issue = "Consequential omission", "No supporting summary passage; unit absent.", "The source unit is not stated in the summary and is needed to preserve an interpretation-relevant detail.", ""
            rows.append({"paper_id": p["id"], "unit_id": c["id"], "source_passage": c["source_anchor"], "summary": p["summary"], "classification": label, "evidence": evidence, "rationale": rationale, "issue": issue})
    out = pathlib.Path(out_path); out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=fields); w.writeheader(); w.writerows(rows)
    return len(rows)


def merge_summaries(corpus_path, summaries_path, provenance_path=None):
    """Merge keyed saved summaries without changing source units or reviewer files."""
    corpus_file = pathlib.Path(corpus_path)
    raw = json.loads(corpus_file.read_text(encoding="utf-8"))
    if not isinstance(raw, dict) or "additional" not in raw:
        raise ValueError("Expected final_corpus.json wrapper with an additional list")
    incoming = json.loads(pathlib.Path(summaries_path).read_text(encoding="utf-8"))
    if isinstance(incoming, dict):
        records = incoming
    elif isinstance(incoming, list):
        records = {r["id"]: r for r in incoming}
    else:
        raise ValueError("Summary input must be a paper-ID object or list")
    expected = {f"P{i:02d}" for i in range(4, 16)}
    missing = sorted(expected - set(records))
    if missing: raise ValueError("Missing summary records: " + ", ".join(missing))
    for paper in raw["additional"]:
        pid = paper["id"]
        if pid not in expected: continue
        record = records[pid]
        summary = str(record.get("summary", "")).strip()
        status = str(record.get("summary_status", "")).strip()
        if not summary or status != "available": raise ValueError(f"Summary not ready for {pid}")
        paper["summary"] = summary
        paper["summary_status"] = status
        paper["summary_provenance"] = {k: record.get(k, "") for k in ("prompt_id", "generator", "model_version", "settings", "pmid", "source_url")}
    corpus_file.write_text(json.dumps(raw, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if provenance_path:
        pfile = pathlib.Path(provenance_path)
        provenance = json.loads(pfile.read_text(encoding="utf-8"))
        provenance.setdefault("final_mode", {})["summary_merge"] = {"source_file": str(pathlib.Path(summaries_path).as_posix()), "paper_ids": sorted(expected), "prompt_id": "SLEEP-LENS-S1 v2", "model_version": "unavailable", "settings": "unavailable"}
        pfile.write_text(json.dumps(provenance, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return sorted(expected)


def read_annotations(path, expected):
    with pathlib.Path(path).open(newline="", encoding="utf-8-sig") as f: rows = list(csv.DictReader(f))
    required = {"paper_id", "unit_id", "source_passage", "summary", "classification", "evidence", "rationale", "issue"}
    if not rows or not required.issubset(rows[0]): raise ValueError(f"Invalid worksheet columns: {path}")
    got = {(r["paper_id"], r["unit_id"]) for r in rows}
    if got != expected: raise ValueError(f"Worksheet IDs/coverage do not match corpus: {path}")
    for r in rows:
        if r["classification"] not in LABELS: raise ValueError(f"Unlabeled or invalid classification: {r['unit_id']}")
        if r["issue"] not in ISSUES: raise ValueError(f"Invalid issue: {r['unit_id']}")
        if not r["evidence"].strip() or not r["rationale"].strip(): raise ValueError(f"Evidence and rationale required: {r['unit_id']}")
    return {r["unit_id"]: r for r in rows}


def kappa(a, b):
    n = len(a); agree = sum(x == y for x, y in zip(a, b)); po = agree / n
    ca, cb = Counter(a), Counter(b); pe = sum(ca[k] * cb[k] for k in LABELS) / (n * n)
    return 0.0 if pe == 1 else (po - pe) / (1 - pe)


def agreement(data_path, first, second, out_dir):
    papers = read_json(data_path); expected = {(p["id"], u["unit_id"]) for p in papers for u in source_units(p)}
    a = read_annotations(first, expected); b = read_annotations(second, expected); ids = sorted(a)
    av, bv = [a[i]["classification"] for i in ids], [b[i]["classification"] for i in ids]
    table = {x: {y: 0 for y in LABELS} for x in LABELS}
    for x, y in zip(av, bv): table[x][y] += 1
    out = pathlib.Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    disagreements = [dict(paper_id=a[i]["paper_id"], unit_id=i, reviewer_1=a[i]["classification"], reviewer_2=b[i]["classification"]) for i in ids if a[i]["classification"] != b[i]["classification"]]
    with (out / "disagreements.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["paper_id", "unit_id", "reviewer_1", "reviewer_2"]); w.writeheader(); w.writerows(disagreements)
    result = {"jointly_labeled_units": len(ids), "raw_agreement": round(sum(x == y for x, y in zip(av, bv)) / len(ids), 6), "unweighted_cohen_kappa": round(kappa(av, bv), 6), "cross_tabulation": table, "disagreements": len(disagreements)}
    (out / "agreement.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


def final_labels(data_path, first, second, adjudicated_path):
    papers = read_json(data_path); expected = {(p["id"], u["unit_id"]) for p in papers for u in source_units(p)}
    a, b = read_annotations(first, expected), read_annotations(second, expected)
    adjudicated = json.loads(pathlib.Path(adjudicated_path).read_text(encoding="utf-8"))
    disagreements = {uid for uid in a if a[uid]["classification"] != b[uid]["classification"]}
    decisions = adjudicated.get("final_decisions", {})
    if set(decisions) != disagreements: raise ValueError("Adjudication IDs must exactly match the 25 original disagreements")
    labels = {uid: (a[uid]["classification"] if uid not in disagreements else decisions[uid]) for uid in a}
    return papers, labels


def reader_feedback(data_path, first, second, adjudicated_path, out_path):
    papers, labels = final_labels(data_path, first, second, adjudicated_path); rows = []
    for paper in papers:
        for unit in source_units(paper):
            label = labels[unit["unit_id"]]
            if label == "Consequential omission":
                rows.append({"paper_id": paper["id"], "unit_id": unit["unit_id"], "label": label, "source_passage": unit["source_passage"], "summary_passage": paper.get("summary", ""), "reader_feedback": "Add the source detail ‘" + unit["source_passage"] + "’ to the summary because it can change how a reader interprets the study or result."})
    counts = {label: sum(value == label for value in labels.values()) for label in LABELS}; total = len(labels); indicator = (counts["Preserved"] + counts["Reasonable compression"]) / max(1, total)
    result = {"summary_fidelity_indicator": {"value": indicator, "numerator": counts["Preserved"] + counts["Reasonable compression"], "denominator": total, "definition": "Share of adjudicated units not labeled Consequential omission; descriptive summary-fidelity indicator, not clinical trust or model accuracy."}, "label_counts": counts, "feedback": rows}
    pathlib.Path(out_path).write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    return result


def import_adjudication(disagreement_path, adjudicated_path, out_path):
    with pathlib.Path(disagreement_path).open(newline="", encoding="utf-8-sig") as f: source = list(csv.DictReader(f))
    with pathlib.Path(adjudicated_path).open(newline="", encoding="utf-8-sig") as f: decisions = list(csv.DictReader(f))
    d = {r["unit_id"]: r["final_label"] for r in decisions}
    if set(d) != {r["unit_id"] for r in source} or any(v not in LABELS for v in d.values()): raise ValueError("Adjudication must contain every disagreement and valid final_label values")
    pathlib.Path(out_path).write_text(json.dumps({"source_disagreements": source, "final_decisions": d}, indent=2), encoding="utf-8")


def run_graphs(data_path, out_dir):
    papers = read_json(data_path); out = pathlib.Path(out_dir); out.mkdir(parents=True, exist_ok=True); rows = []
    for p in papers:
        for version in ("source", "summary"):
            nodes, edges = text_graph(p, version); write_graphml(nodes, edges, out / f"{p['id']}_{version}_final.graphml")
            rows.append({"paper_id": p["id"], "version": version, "source_status": p.get("source_status", "available"), "summary_status": p.get("summary_status", "available"), "ready_for_alignment": bool(p.get("summary")) and bool(p.get("claims")), **graph_stats(nodes, edges)})
        (out / f"{p['id']}_alignments.json").write_text(json.dumps(align_graphs(p), indent=2), encoding="utf-8")
    (out / "final_graph_statistics.json").write_text(json.dumps(rows, indent=2), encoding="utf-8")
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser(description="Sleep-Lens final pipeline; all commands are offline.")
    sub = ap.add_subparsers(dest="command", required=True)
    p = sub.add_parser("prepare-annotations"); p.add_argument("--data", default=ROOT / "data/final_corpus.json"); p.add_argument("--output", default=ROOT / "annotations")
    p = sub.add_parser("prepare-draft"); p.add_argument("--data", default=ROOT / "data/final_corpus.json"); p.add_argument("--output", default=ROOT / "annotations/pratiksha_annotation_draft.csv")
    p = sub.add_parser("merge-summaries"); p.add_argument("--data", default=ROOT / "data/final_corpus.json"); p.add_argument("--summaries", default=ROOT / "data/sleep_lens_summaries.json"); p.add_argument("--provenance", default=ROOT / "data/provenance.json")
    p = sub.add_parser("reader-feedback"); p.add_argument("--data", default=ROOT / "data/final_corpus.json"); p.add_argument("--pratiksha", default=ROOT / "annotations/pratiksha_annotations.csv"); p.add_argument("--natalie", default=ROOT / "annotations/natalie_annotations.csv"); p.add_argument("--adjudicated", default=ROOT / "annotations/adjudicated.json"); p.add_argument("--output", default=ROOT / "results/final/reader_feedback.json")
    p = sub.add_parser("agreement"); p.add_argument("--data", default=ROOT / "data/final_corpus.json"); p.add_argument("--pratiksha", default=ROOT / "annotations/pratiksha_annotations.csv"); p.add_argument("--natalie", default=ROOT / "annotations/natalie_annotations.csv"); p.add_argument("--output", default=ROOT / "results/final")
    p = sub.add_parser("graphs"); p.add_argument("--data", default=ROOT / "data/final_corpus.json"); p.add_argument("--output", default=ROOT / "results/final")
    p = sub.add_parser("import-adjudication"); p.add_argument("--disagreements", default=ROOT / "results/final/disagreements.csv"); p.add_argument("--decisions", required=True); p.add_argument("--output", default=ROOT / "annotations/adjudicated.json")
    p = sub.add_parser("finalize"); p.add_argument("--data", default=ROOT / "data/final_corpus.json"); p.add_argument("--pratiksha", default=ROOT / "annotations/pratiksha_annotations.csv"); p.add_argument("--natalie", default=ROOT / "annotations/natalie_annotations.csv"); p.add_argument("--adjudicated", default=ROOT / "annotations/adjudicated.json"); p.add_argument("--output", default=ROOT / "results/final")
    args = ap.parse_args(argv)
    if args.command == "prepare-annotations": prepare_annotations(args.data, args.output)
    elif args.command == "prepare-draft": print(json.dumps({"draft_rows": prepare_draft(args.data, args.output)}))
    elif args.command == "merge-summaries": print(json.dumps({"merged": merge_summaries(args.data, args.summaries, args.provenance)}))
    elif args.command == "reader-feedback": print(json.dumps(reader_feedback(args.data, args.pratiksha, args.natalie, args.adjudicated, args.output), indent=2))
    elif args.command == "agreement": print(json.dumps(agreement(args.data, args.pratiksha, args.natalie, args.output), indent=2))
    elif args.command == "graphs": print(json.dumps(run_graphs(args.data, args.output), indent=2))
    elif args.command == "import-adjudication": import_adjudication(args.disagreements, args.decisions, args.output)
    else:
        result = agreement(args.data, args.pratiksha, args.natalie, args.output)
        print(json.dumps(result, indent=2))
        if pathlib.Path(args.adjudicated).exists():
            import sys
            sys.path.insert(0, str(ROOT / "src"))
            from train_models import run
            print(json.dumps(run(args.data, args.pratiksha, args.natalie, args.adjudicated, args.output), indent=2))
        else:
            print("Agreement saved. Final model results await annotations/adjudicated.json.")


if __name__ == "__main__": main()
