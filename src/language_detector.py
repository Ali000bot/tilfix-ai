"""Conservative language tags based on script and source vocabulary."""
from collections import Counter
import re

KAZAKH = str.maketrans("әғқңөұүһі", "агкноуухи")
KAZAKH_LETTERS = set("әғқңөұүһі")
LATIN = re.compile(r"[a-z]")
CYRILLIC = re.compile(r"[а-яёәғқңөұүһі]")


def fold(word):
    return word.translate(KAZAKH)


def detect(word, language_counts):
    if LATIN.search(word):
        return "mixed" if CYRILLIC.search(word) else "en/Latin"
    if KAZAKH_LETTERS.intersection(word):
        return "kk"
    kk = language_counts["kk"].get(word, 0)
    ru = language_counts["ru"].get(word, 0)
    if kk and ru:
        return "kk/ru"
    if kk or ru:
        return "kk" if kk else "ru"
    return "und"


def neighboring_language(words, index, language_counts):
    votes = Counter(detect(words[k], language_counts) for k in range(max(0, index-2), min(len(words), index+3)) if k != index)
    if votes["kk"] != votes["ru"]:
        return "kk" if votes["kk"] > votes["ru"] else "ru"
    return "und"
