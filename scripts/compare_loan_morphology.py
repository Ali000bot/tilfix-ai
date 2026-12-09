"""Evaluate the same contextual checkpoint with and without case generation."""
import csv
import json
from pathlib import Path

from scripts.prepare import write_csv
from src.corrector import Corrector
from src.evaluation import evaluate
from src.tokenizer import normalize

RESULTS = Path("results")
MODEL = Path("models/tilfix.json.gz")
METRICS = ("has_gold", "top1", "top3", "live_top1", "applied_correct")
NATURAL_SUFFIX_TARGETS = frozenset(("барабаннын", "подарокка", "группага", "просрочкага"))


def read_rows(path):
    with path.open(encoding="utf-8", newline="") as file:
        return [{**row, "start": int(row["start"]), "end": int(row["end"])} for row in csv.DictReader(file)]


def authored_rows():
    with Path("data/loan_morphology_cases.tsv").open(encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file, delimiter="\t"):
            prefix, tail = row["text"].split("[", 1)
            observed, suffix = tail.split("]", 1)
            assert (row["case"] == "keep") == (observed == row["gold"])
            yield {
                "id": row["id"], "text": prefix + observed + suffix,
                "observed": observed, "start": len(prefix), "end": len(prefix) + len(observed),
                "gold": row["gold"], "category": row["case"], "domain": "author_written",
            }


def check_clean(engine, rows):
    records = []
    for row in rows:
        suggestion = next((item for item in engine.correct(row["text"])["suggestions"]
                           if item["start"] == row["start"]), None)
        applied = bool(suggestion and suggestion["auto"])
        records.append({**row, "flagged": bool(suggestion), "changed": applied,
                        "automatic_output": suggestion["alternatives"][0]["text"] if applied else row["observed"]})
    return {
        "n": len(records), "flagged": sum(row["flagged"] for row in records),
        "changed": sum(row["changed"] for row in records),
    }, records


def main():
    authored = list(authored_rows())
    natural = read_rows(Path("data/test_natural.csv"))
    synthetic = read_rows(Path("data/test.csv"))
    original = [row for row in read_predictions() if row["model"] == "context"]
    original_by_id = {(row["set"], row["id"], int(row["start"])): row for row in original}
    results = {}
    all_records = []
    clean_records = []
    for version, enabled in (("before", False), ("after", True)):
        engine = Corrector.load(MODEL, loan_morphology=enabled)
        stats = {}
        for dataset, rows in (
            ("natural_krcs", natural), ("synthetic", synthetic),
            ("natural_suffix", [row for row in natural if normalize(row["observed"]) in NATURAL_SUFFIX_TARGETS]),
            ("authored", [row for row in authored if row["category"] != "keep"]),
            ("authored_genitive", [row for row in authored if row["category"] == "genitive"]),
            ("authored_dative", [row for row in authored if row["category"] == "dative"]),
        ):
            if dataset.startswith("authored") and dataset != "authored":
                records = [row for row in authored_predictions if row["category"] == dataset.removeprefix("authored_")]
                scores = {name: sum(row[name] for row in records) / len(records) for name in METRICS}
                scores["n"] = len(records)
            else:
                scores, records = evaluate(engine, rows, "context", dataset)
            if dataset == "authored":
                authored_predictions = records
            stats[dataset] = {**{key: scores[key] for key in ("n", *METRICS)}, **{
                key: scores[key] for key in ("overcorrection_rate", "sentence_exact", "mean_ms") if key in scores
            }}
            if not enabled and dataset in ("natural_krcs", "synthetic"):
                for row in records:
                    archived = original_by_id[dataset, row["id"], row["start"]]
                    for field in ("oracle_candidates", "applied"):
                        assert archived[field] == row[field], (dataset, row["id"], field)
            if dataset not in ("authored_genitive", "authored_dative"):
                all_records.extend({"version": version, **row} for row in records)
        scores, records = check_clean(engine, [row for row in authored if row["category"] == "keep"])
        stats["authored_clean"] = scores
        clean_records.extend({"version": version, **row} for row in records)
        results[version] = stats
        del engine
    (RESULTS / "loan_morphology_comparison.json").write_text(
        json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    write_csv(RESULTS / "loan_morphology_predictions.csv", all_records)
    write_csv(RESULTS / "loan_morphology_clean.csv", clean_records)
    for key, before in results["before"].items():
        after = results["after"][key]
        fields = ("flagged", "changed") if key == "authored_clean" else METRICS
        print(key, "n =", before["n"], ", ".join(f"{field}: {before[field]:.3f} -> {after[field]:.3f}" for field in fields))


def read_predictions():
    with (RESULTS / "predictions.csv").open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


if __name__ == "__main__":
    main()
