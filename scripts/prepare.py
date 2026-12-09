"""Build stable clean partitions before injecting noise. Run from the project root."""
import csv
import gzip
import hashlib
import json
import random
import re
import tarfile
from collections import Counter
from pathlib import Path

from src.language_detector import fold
from src.morphology import INFORMAL
from src.tokenizer import LETTERS, normalize, restore_case, tokenize

RAW = Path("data/raw")
SEED = 376
CATEGORIES = ("missing_kazakh", "substitution", "deletion", "insertion",
              "transposition", "morphology", "contextual_ambiguity")
HARMONY = dict(zip("аәоөұүыі", "әаөоүұіы"))


def krcs():
    with (RAW / "KRCS.csv").open(encoding="utf-8-sig", newline="") as file:
        return {row[0]: row[1:4] for row in list(csv.reader(file, delimiter=";"))[1:] if len(row) >= 4}


def read_ud(path):
    doc = None
    item = None
    names = set()
    with gzip.open(path, "rt", encoding="utf-8") as file:
        for line in file:
            line = line.rstrip("\n")
            if line.startswith("# newdoc id = "):
                doc = line.split(" = ", 1)[1]
            if line.startswith("# sent_id = "):
                item = line.split(" = ", 1)[1]
            if line.startswith("# text = "):
                text = line.split(" = ", 1)[1]
            if line and line[0].isdigit():
                fields = line.split("\t")
                if len(fields) > 3 and fields[3] == "PROPN":
                    names.add(normalize(fields[1]))
            if not line and item:
                yield doc or re.split(r"\.xml_|\.txt:", item, maxsplit=1)[0], item, text, names
                item, text, names = None, "", set()


def partition(group):
    value = int(hashlib.sha256(f"{SEED}/{group}".encode()).hexdigest()[:8], 16) % 100
    return "test" if value < 12 else "validation" if value < 24 else "train"


def fingerprint(text):
    return " ".join(fold(token.key).replace("ё", "е") for token in tokenize(text))


def wiki_rows(path):
    with tarfile.open(path, "r:gz") as archive:
        def lines(suffix):
            member, = (item for item in archive.getmembers() if item.name.endswith(suffix))
            return archive.extractfile(member).read().decode("utf-8").splitlines()
        urls = {cols[0]: cols[1] for line in lines("-sources.txt") if len(cols := line.split("\t")) >= 2}
        source = {}
        for line in lines("-inv_so.txt"):
            sentence, document, *_ = line.split("\t")
            source.setdefault(sentence, document)
        for line in lines("-sentences.txt"):
            if "\t" not in line:
                continue
            item, text = line.split("\t", 1)
            url = urls.get(source.get(item))
            if url and 4 <= len(tokenize(text)) <= 45:
                yield {"group": url, "id": "leipzig/" + item, "text": text,
                       "lang": "kk", "names": [], "source": "leipzig_kk"}


def make_corpus(held_out):
    rows = list(wiki_rows(RAW / "kaz_wikipedia_2021_30K.tar.gz"))
    for lang in ("kk", "ru"):
        for file in sorted(RAW.glob(f"{lang}*.conllu.gz")):
            for doc, item, text, names in read_ud(file):
                if len(tokenize(text)) >= 3:
                    rows.append({"group": "http://kk.wikipedia.org/wiki/" + doc.removesuffix(".tagged.txt") if lang == "kk" and doc.endswith(".tagged.txt") else f"ud_{lang}/{doc}", "id": f"{file.name}/{item}", "text": text,
                                 "lang": lang, "names": sorted(names), "source": f"ud_{lang}"})
    for item, texts in krcs().items():
        if item in held_out:
            continue
        group = f"krcs/{item}"
        for lang, text in zip(("mixed", "kk", "ru"), texts):
            if len(tokenize(text)) >= 3:
                rows.append({"group": group, "id": f"{group}/{lang}", "text": text.strip(),
                             "lang": lang, "names": [], "source": "krcs"})
    for row in rows:
        row["split"] = partition(row["group"])
    # Give the natural holdout and its paired translations priority, then other held-out rows.
    seen = {fingerprint(text) for item, texts in krcs().items() if item in held_out for text in texts}
    splits = {}
    for split in ("test", "validation", "train"):
        kept = []
        for row in rows:
            if row["split"] != split:
                continue
            key = fingerprint(row["text"])
            if key and key not in seen:
                seen.add(key)
                kept.append(row)
        splits[split] = kept
    return splits


def make_natural():
    source = krcs()
    targets = []
    with Path("data/natural_annotations.tsv").open(encoding="utf-8") as file:
        for item in csv.DictReader(file, delimiter="\t"):
            text = source[item["id"]][0]
            matching = [token for token in tokenize(text) if token.text == item["observed"]]
            if not matching or normalize(item["observed"]) == normalize(item["gold"]):
                raise ValueError(f"Bad annotation {item}")
            for token in matching:
                targets.append({"id": "krcs/" + item["id"], "text": text, "observed": token.text,
                                "gold": item["gold"], "start": token.start, "end": token.end,
                                "category": item["category"], "domain": "mixed_source"})
    assert len({(row["id"], row["start"]) for row in targets}) == len(targets)
    return targets


def corrupt(word, kind, rng, vocabulary):
    low = normalize(word)
    i = rng.randrange(1, len(low)-1)
    if kind == "missing_kazakh":
        value = fold(low)
    elif kind == "substitution":
        value = low[:i] + rng.choice("абвгдежзиклмнопрстухцчшэя") + low[i+1:]
    elif kind == "contextual_ambiguity":
        neighbors = [low[:i] + letter + low[i+1:] for i in range(len(low))
                     for letter in "абвгдежзиклмнопрстухцчшыэюяәғқңөұүі" if letter != low[i]]
        options = [item for item in neighbors if item in vocabulary and vocabulary[item] >= 4]
        value = rng.choice(options) if options else low
    elif kind == "deletion":
        value = low[:i] + low[i+1:]
    elif kind == "insertion":
        value = low[:i] + low[i] + low[i:]
    elif kind == "transposition":
        value = low[:i-1] + low[i] + low[i-1] + low[i+1:]
    else:
        indices = [p for p in range(len(low)//2, len(low)) if low[p] in HARMONY]
        if not indices:
            return word
        i = rng.choice(indices)
        value = low[:i] + HARMONY[low[i]] + low[i+1:]
    return restore_case(word, value)


def synthetic(rows, count, vocabulary, seed, banned=()):
    rng = random.Random(seed)
    streams = {lang: [row for row in rows if row["lang"] == lang] for lang in ("kk", "ru")}
    for stream in streams.values():
        rng.shuffle(stream)
    kazakh, russian = streams.values()
    # Each mixed sentence uses two donor clauses from the same held-out split.
    # Gold text is controlled concatenation, not a human-produced switch.
    candidates = [(a["id"] + "+" + b["id"], a["text"].rstrip(".!? ") + " — " + b["text"],
                   "mixed_constructed") for a,b in zip(kazakh[::2], russian[::2])]
    candidates.extend((row["id"], row["text"], row["lang"]) for row in kazakh[1::2]+russian[1::2])
    rng.shuffle(candidates)
    targets = []
    seen = set(banned)
    kinds = Counter()
    domains = Counter()
    domain_quota = {lang: count // 3 + (i < count % 3)
                    for i, lang in enumerate(("kk", "ru", "mixed_constructed"))}
    clean = set()
    for item, text, domain in candidates:
        if len(targets) == count:
            break
        if domains[domain] >= domain_quota[domain]:
            continue
        mark = fingerprint(text)
        if mark in clean:
            continue
        tokens = [tok for tok in tokenize(text) if not tok.protected and tok.text.islower()
                  and LETTERS.fullmatch(tok.key) and 4 <= len(tok.key) <= 18 and tok.key not in INFORMAL
                  and not any(ch in tok.key for ch in "-’'abcdefghijklmnopqrstuvwxyz")]
        rng.shuffle(tokens)
        order = sorted(CATEGORIES, key=lambda kind: kinds[kind] / (0.35 if kind == "contextual_ambiguity" else 1))
        for kind in order:
            for token in tokens:
                if kind == "morphology" and (domain == "ru" or fold(token.key) == token.key):
                    continue
                noisy = corrupt(token.text, kind, rng, vocabulary)
                key = (normalize(noisy), token.key)
                if noisy == token.text or key in seen or len(noisy) < 3:
                    continue
                if kind != "contextual_ambiguity" and normalize(noisy) in vocabulary:
                    continue
                targets.append({"id": item, "text": text[:token.start] + noisy + text[token.end:],
                                "clean": text, "observed": noisy, "gold": token.text,
                                "start": token.start, "end": token.start+len(noisy),
                                "category": kind, "domain": domain})
                kinds[kind] += 1
                domains[domain] += 1
                seen.add(key)
                clean.add(mark)
                break
            else:
                continue
            break
    return targets


def write_csv(path, rows):
    with Path(path).open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

