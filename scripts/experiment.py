from collections import Counter
import gzip
import hashlib
from itertools import product
import json
from pathlib import Path

import numpy as np

from scripts.prepare import make_corpus, make_natural, synthetic, write_csv
from src.corrector import Corrector, DEFAULT
from src.evaluation import evaluate, failure_reason, grouping, ranked_target
from src.ranker import MODELS
from src.tokenizer import normalize

RESULTS = Path("results")


def tune(engine, validation):
    """Tune ranking on oracle validation labels, margin on full pipeline outputs."""
    for model in MODELS[:4]:
        combinations = {
            "baseline": [(0.55, 0, 0)],
            "frequency": list(product((0.35, 0.55, 0.8), (0,), (0,))),
            "character": list(product((0.35, 0.55), (0.25, 0.6, 1.0), (0,))),
            "context": list(product((0.35, 0.55), (0.25, 0.6), (0.2, 0.45, 0.8))),
        }[model]

        def performance(params):
            hits = 0
            for row in validation:
                ranked = ranked_target(engine, row, model, params)
                hits += bool(ranked and ranked[0][0] == normalize(row["gold"]))
            return hits

        settings = [dict(zip(("freq", "char", "ctx"), combo)) | {"margin": 0} for combo in combinations]
        engine.config[model] = max(settings, key=performance)

    for model in MODELS[4:]:
        engine.config[model] = dict(engine.config["context"])

    for model in MODELS:
        noisy = [engine.correct(row["text"], model)["suggestions"] for row in validation]
        clean = [engine.correct(row["clean"], model)["suggestions"] for row in validation]

        def utility(margin):
            correct = harmful = 0
            # Store raw score gaps so exactly the same comparison applies at inference time.
            for row, suggestions in zip(validation, noisy):
                for item in suggestions:
                    gap = item["score_gap"]
                    if item["safe_restore"] or gap is None or gap > margin:
                        if item["start"] == row["start"] and normalize(item["alternatives"][0]["text"]) == normalize(row["gold"]):
                            correct += 1
                        else:
                            harmful += 1
            harmful += sum(item["safe_restore"] or item["score_gap"] is None or item["score_gap"] > margin for seq in clean for item in seq)
            return correct - 0.5 * harmful

        engine.config[model]["margin"] = max((0, 0.15, 0.35, 0.65, 1.0, 1.4), key=lambda margin: (utility(margin), margin))


def paired_bootstrap(records, set_name, full="context", base="baseline"):
    rng = np.random.default_rng(376)
    by_model = {m: [row for row in records if row["set"] == set_name and row["model"] == m]
                for m in (base, full)}
    other = {(r["id"], r["start"]): r["top1"] for r in by_model[base]}
    by_sentence = {}
    for row in by_model[full]:
        by_sentence.setdefault(row["id"], []).append(int(row["top1"]) - int(other[row["id"], row["start"]]))
    grouped = list(by_sentence.values())
    sums = np.array([sum(group) for group in grouped])
    sizes = np.array([len(group) for group in grouped])
    indices = rng.integers(0, len(grouped), size=(2000, len(grouped)))
    low, high = np.quantile(sums[indices].sum(axis=1) / sizes[indices].sum(axis=1), (0.025, .975))
    return {"set": set_name, "contrast": f"{full} minus {base}", "delta_top1": float(sums.sum()/sizes.sum()),
            "cluster_ci_low": float(low), "cluster_ci_high": float(high)}


def run():
    natural = make_natural()
    splits = make_corpus({row["id"].split("/")[1] for row in natural})
    training = splits["train"]
    names = {name for row in training for name in row["names"]}
    # Use noisy mixed originals for context transitions through known forms only.
    clean_training = [row for row in training if row["lang"] != "mixed"]
    clean_engine = Corrector(clean_training, names)
    frequency, languages = clean_engine.frequency, clean_engine.languages
    del clean_engine
    # Reproduce the original benchmark. Evaluate productive case generation
    # separately on the same saved model, without tuning on the test sets.
    engine = Corrector(training, names, frequency=frequency, languages=languages, loan_morphology=False)
    natural_pairs = [(normalize(r["observed"]), normalize(r["gold"])) for r in natural]
    validation = synthetic(splits["validation"], 230, frequency, 377, natural_pairs)
    seen = [(normalize(r["observed"]), normalize(r["gold"])) for r in validation + natural]
    test = synthetic(splits["test"], 650, frequency, 378, seen)
    if len(validation) < 120 or len(test) < 500:
        raise ValueError(f"Insufficient evaluation data: {len(validation)} validation and {len(test)} test")
    print("Prepared", len(training), len(validation), len(test), len(natural), "vocabulary", len(frequency), flush=True)
    tune(engine, validation)
    # Select a primary system using validation, before looking at test scores.
    valid_metrics = [evaluate(engine, validation, model, "validation")[0] for model in MODELS[:4]]
    best = max(valid_metrics, key=lambda r: (r["top1"], r["top3"]))["model"]
    print("Validation model", best, engine.config, flush=True)
    engine.save("models/tilfix.json.gz")
    for split, rows in splits.items():
        with gzip.open(f"data/{split}_clean.jsonl.gz", "wt", encoding="utf-8") as file:
            for row in rows:
                file.write(json.dumps(row, ensure_ascii=False) + "\n")
    write_csv(Path("data/train.csv"), [{key: row[key] for key in ("id", "group", "lang", "source", "text")} for row in training])
    write_csv(Path("data/validation.csv"), validation)
    write_csv(Path("data/test.csv"), test)
    write_csv(Path("data/test_natural.csv"), natural)
    write_csv(Path("data/dictionaries/wordforms.csv"),
              [{"word": word, "count": frequency[word], "kk": languages["kk"].get(word, 0),
                "ru": languages["ru"].get(word, 0)} for word in sorted(frequency)])

    metrics, predictions = [], []
    for name, dataset in (("synthetic", test), ("natural_krcs", natural)):
        for model in MODELS:
            score, records = evaluate(engine, dataset, model, name)
            metrics.append(score)
            predictions.extend(records)
            print(name, model, round(score["top1"], 4), round(score["top3"], 4), flush=True)
    write_csv(RESULTS/"metrics.csv", metrics)
    write_csv(RESULTS/"validation.csv", valid_metrics)
    write_csv(RESULTS/"predictions.csv", predictions)
    write_csv(RESULTS/"by_category.csv", grouping(predictions, "category"))
    write_csv(RESULTS/"by_domain.csv", grouping(predictions, "domain"))
    failures = [row for row in predictions if row["set"] == "natural_krcs" and row["model"] == best
                and not row["applied_correct"]]
    for row in failures:
        row["diagnosis"], row["analysis"] = failure_reason(row, frequency)
    write_csv(RESULTS/"natural_failures.csv", failures)
    write_csv(RESULTS/"bootstrap.csv",
              [paired_bootstrap(predictions, name, full=full) for name in ("synthetic", "natural_krcs")
               for full in ("context", "frequency")] +
              [paired_bootstrap(predictions, name, base="frequency") for name in ("synthetic", "natural_krcs")])
    inventories = {split: dict(Counter(f'{row["source"]}/{row["lang"]}' for row in rows))
                   for split, rows in splits.items()}
    summary = {
        "selected_by_validation": best,
        "vocabulary": len(frequency), "split_counts": {key: len(value) for key,value in splits.items()},
        "inventory": inventories, "natural_examples": len(natural), "natural_sentences": len({r["id"] for r in natural}),
        "synthetic_examples": len(test), "synthetic_domains": dict(Counter(r["domain"] for r in test)),
        "natural_failures": len(failures), "failure_modes": dict(Counter(r["diagnosis"] for r in failures)),
        "artifacts": {str(path): hashlib.sha256(path.read_bytes()).hexdigest()
                      for path in sorted(Path("data/raw").iterdir()) if path.is_file()},
        "models": metrics,
    }
    (RESULTS/"summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


if __name__ == "__main__":
    run()
