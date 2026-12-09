from collections import Counter
from statistics import mean
from time import perf_counter

from .ranker import rank
from .tokenizer import normalize


def div(a, b):
    return a / b if b else None


def ranked_target(engine, row, model, params=None):
    for group in engine.inspect(row["text"])[1]:
        for index, token in enumerate(group):
            if token.start == row["start"]:
                words = [t.key if not t.protected else "<unk>" for t in group]
                return rank(engine, words, index, model, params or engine.config[model])
    return []


def evaluate(engine, rows, model, set_name):
    records = []
    end_to_end = Counter()
    elapsed = []
    outputs = {}
    engine.generator.candidates.cache_clear()
    for text in dict.fromkeys(row["text"] for row in rows):
        start = perf_counter()
        outputs[text] = engine.correct(text, model)
        elapsed.append((perf_counter() - start) * 1000)
    for row in rows:
        text = row["text"]
        output = outputs[text]
        predictions = {p["start"]: p for p in output["suggestions"]}
        suggestion = predictions.get(row["start"])
        gold = normalize(row["gold"])
        ranked = [candidate for candidate, _ in ranked_target(engine, row, model)]
        top3 = ranked[:3]
        live_top3 = [normalize(entry["text"]) for entry in suggestion["alternatives"]] if suggestion else []
        committed = bool(suggestion and suggestion["auto"])
        records.append({
            "set": set_name, "model": model, "id": row["id"], "category": row["category"],
            "domain": row["domain"], "text": row["text"], "start": row["start"],
            "observed": row["observed"], "gold": row["gold"],
            "oracle_candidates": " | ".join(top3), "has_gold": gold in ranked,
            "top1": gold in top3[:1], "top3": gold in top3, "flagged": bool(suggestion),
            "live_top1": gold in live_top3[:1], "live_top3": gold in live_top3,
            "applied": live_top3[0] if committed else "",
            "applied_correct": committed and gold in live_top3[:1],
        })
        if "clean" in row:
            end_to_end["tp"] += len({row["start"]}.intersection(predictions))
            end_to_end["fp"] += len(set(predictions) - {row["start"]})
            end_to_end["fn"] += row["start"] not in predictions
            end_to_end["exact"] += output["text"] == row["clean"]
            end_to_end["clean_total"] += len(engine.inspect(row["clean"])[0])
            end_to_end["clean_changes"] += sum(p["auto"] for p in engine.correct(row["clean"], model)["suggestions"])
    n = len(rows)
    metrics = {"set": set_name, "model": model, "n": n}
    for feature in ("has_gold", "top1", "top3", "live_top1", "live_top3", "applied_correct", "flagged"):
        metrics[feature] = mean(row[feature] for row in records)
    is_dense = "clean" in rows[0]
    tp, fp, fn = (end_to_end[key] for key in ("tp", "fp", "fn"))
    metrics.update({
        "detection_precision": div(tp, tp+fp) if is_dense else None,
        "detection_recall": metrics["flagged"],
        "detection_f1": div(2*tp, 2*tp+fp+fn) if is_dense else None,
        "overcorrection_rate": div(end_to_end["clean_changes"], end_to_end["clean_total"]) if is_dense else None,
        "sentence_exact": div(end_to_end["exact"], n) if is_dense else None,
        "mean_ms": mean(elapsed),
    })
    return metrics, records


def grouping(records, key):
    groups = {}
    for item in records:
        groups.setdefault((item["set"], item["model"], item[key]), []).append(item)
    return [
        {"set": dataset, "model": model, key: name, "n": len(items),
         **{field: mean(row[field] for row in items) for field in ("has_gold", "top1", "top3", "applied_correct")}}
        for (dataset, model, name), items in sorted(groups.items())
    ]


def failure_reason(row, vocabulary):
    if not row["has_gold"]:
        return ("Vocabulary gap" if normalize(row["gold"]) not in vocabulary else "Outside retrieval radius",
                "Gold absent from the shared candidate pool.")
    if not row["flagged"]:
        return "Detection miss", "The detector preserved the input. Check vocabulary membership, length and casing."
    if not row["applied"]:
        return "Abstention", "A suggestion was shown, but the score margin did not support automatic replacement."
    return "Ranking error", "A competing candidate ranked above the annotated correction."
