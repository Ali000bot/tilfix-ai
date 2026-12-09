import csv
import gzip
import json
from pathlib import Path

from scripts.prepare import fingerprint, krcs, make_natural
from src.tokenizer import normalize


def test_partition_and_natural_holdout():
    seen_text, seen_groups = set(), set()
    gold = make_natural()
    examples = krcs()
    reserved = {row["id"] for row in gold}
    reserved_text = {fingerprint(text) for group in reserved for text in examples[group.split("/")[1]]}
    assert len(gold) >= 100
    for split in ("train", "validation", "test"):
        with gzip.open(f"data/{split}_clean.jsonl.gz", "rt", encoding="utf-8") as file:
            rows = list(map(json.loads, file))
        forms = {fingerprint(r["text"]) for r in rows}
        ids = {r["group"] for r in rows}
        assert len(forms) == len(rows)
        assert not seen_groups & ids
        assert not seen_text & forms
        assert not reserved & ids
        assert not reserved_text & forms
        seen_groups.update(ids)
        seen_text.update(forms)


def test_synthetic_pairs_are_independent_and_offsets_are_valid():
    pairs = set()
    for filename in ("test_natural", "validation", "test"):
        with Path(f"data/{filename}.csv").open(encoding="utf-8") as file:
            rows = list(csv.DictReader(file))
        local = set()
        if filename == "test":
            assert len(rows) >= 500
            assert sum(row["domain"] == "mixed_constructed" for row in rows) >= 200
        for row in rows:
            start, end = int(row["start"]), int(row["end"])
            assert row["text"][start:end] == row["observed"]
            if "clean" in row:
                assert row["text"][:start] + row["gold"] + row["text"][end:] == row["clean"]
            local.add((normalize(row["observed"]), normalize(row["gold"])))
        assert not (pairs & local)
        pairs.update(local)
