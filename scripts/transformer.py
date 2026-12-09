"""Optional XLM-R candidate reranking experiment. Run with a CUDA GPU if available.

The held-out files and base weights are fixed. Tune the neural weight on validation
and score the same test rows as the n-gram experiment. Output only oracle metrics.
"""
import argparse
import csv
import json
from math import sqrt
from pathlib import Path
from statistics import mean

from src.corrector import Corrector
from src.evaluation import ranked_target
from src.tokenizer import normalize, tokenize

CHECKPOINT = "FacebookAI/xlm-roberta-base"
WEIGHTS = (0, 0.2, 0.5, 1.0, 2.0)


class Reranker:
    def __init__(self, device=None):
        import torch
        from transformers import AutoModelForMaskedLM, AutoTokenizer

        self.torch = torch
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        self.tokens = AutoTokenizer.from_pretrained(CHECKPOINT, use_fast=True)
        self.model = AutoModelForMaskedLM.from_pretrained(CHECKPOINT).eval().to(self.device)

    def scores(self, row, candidates):
        neighbors = tokenize(row["text"])
        index = next(i for i, token in enumerate(neighbors) if token.start == row["start"])
        start = neighbors[max(0,index-9)].start
        end = neighbors[min(len(neighbors)-1,index+9)].end
        left = row["text"][start:row["start"]]
        right = row["text"][row["end"]:end]
        inputs, mask_positions, answer_ids, owners = [], [], [], []
        for owner, candidate in enumerate(candidates):
            encoded = self.tokens(left + candidate + right, return_offsets_mapping=True, truncation=True, max_length=224)
            subwords = [i for i,(a,b) in enumerate(encoded["offset_mapping"])
                        if b > a and a < len(left)+len(candidate) and len(left) < b]
            ids = encoded["input_ids"]
            for step, position in enumerate(subwords):
                masked = ids.copy()
                for unseen in subwords[step:]:
                    masked[unseen] = self.tokens.mask_token_id
                inputs.append({"input_ids": masked})
                mask_positions.append(position)
                answer_ids.append(ids[position])
                owners.append(owner)
        values = [[] for _ in candidates]
        for first in range(0, len(inputs), 8):
            last = first+8
            batch = self.tokens.pad(inputs[first:last], return_tensors="pt").to(self.device)
            torch = self.torch
            with torch.inference_mode():
                full_logits = self.model(**batch).logits
                logits = full_logits[range(len(batch["input_ids"])), mask_positions[first:last]]
                log_probs = logits.log_softmax(-1)[range(len(logits)), answer_ids[first:last]]
            for owner, log_prob in zip(owners[first:last], log_probs.tolist()):
                values[owner].append(log_prob)
        return [mean(parts) if parts else -30.0 for parts in values]


def data(path):
    with Path(path).open(encoding="utf-8") as file:
        return [{**row, "start": int(row["start"]), "end": int(row["end"])} for row in csv.DictReader(file)]


def run(shortlist, device):
    corrector = Corrector.load("models/tilfix.json.gz", loan_morphology=False)
    reranker = Reranker(device)

    def score_rows(rows):
        for row in rows:
            ranked = ranked_target(corrector, row, "context")
            first = ranked[:shortlist]
            ending = ranked[shortlist:]
            raw = reranker.scores(row, [word for word,_ in first])
            center = mean(raw) if raw else 0
            scale = max(0.25, sqrt(mean([(value-center)**2 for value in raw]))) if raw else 1
            yield normalize(row["gold"]), [(word, base, (value-center)/scale)
                                            for (word, base), value in zip(first, raw)], ending

    def accuracy(records, weight):
        p1, p3 = [], []
        for gold, head, tail in records:
            top = sorted(head, key=lambda item: (-item[1]-weight*item[2], item[0]))
            words = [item[0] for item in top] + [item[0] for item in tail]
            p1.append(gold in words[:1])
            p3.append(gold in words[:3])
        return {"n": len(p1), "top1": mean(p1), "top3": mean(p3)}

    validation = list(score_rows(data("data/validation.csv")))
    weight = max(WEIGHTS, key=lambda w: accuracy(validation, w)["top1"])
    result = {"checkpoint": CHECKPOINT, "checkpoint_revision": reranker.model.config._commit_hash,
              "shortlist": shortlist, "selected_weight": weight, "validation": accuracy(validation, weight)}
    for name, path in (("synthetic", "data/test.csv"), ("natural_krcs", "data/test_natural.csv")):
        scores = list(score_rows(data(path)))
        result[name] = {"context": accuracy(scores, 0), "xlmr": accuracy(scores, weight)}
    Path("results/optional_xlmr.json").write_text(json.dumps(result, indent=2))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--shortlist", type=int, default=6, choices=range(3, 13))
    args.add_argument("--device", choices=("cpu", "cuda", "mps"))
    options = args.parse_args()
    run(options.shortlist, options.device)
