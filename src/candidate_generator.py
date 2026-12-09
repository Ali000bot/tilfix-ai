from collections import defaultdict
from functools import lru_cache
from rapidfuzz import process
from rapidfuzz.distance import Levenshtein, OSA
from .language_detector import fold
from .morphology import loan_case


class CandidateGenerator:
    """Generate the same pool for each ranker, with OSA radius and fold matches."""

    def __init__(self, vocabulary, russian_forms=None):
        self.russian_forms = russian_forms or {}
        self.by_length = defaultdict(list)
        self.by_fold = defaultdict(list)
        for word in sorted(vocabulary):
            self.by_length[len(word)].append(word)
            self.by_fold[fold(word)].append(word)

    @lru_cache(maxsize=4096)
    def candidates(self, word):
        radius = 1 if len(word) <= 4 else 2
        matches = {candidate for length in range(len(word)-radius, len(word)+radius+1)
                   for candidate, _, _ in process.extract_iter(
                       word, self.by_length.get(length, ()), scorer=OSA.distance, score_cutoff=radius)}
        matches.update(self.by_fold.get(fold(word), ()))
        matches.discard(word)
        return tuple(sorted(matches))

    def loan_case(self, word):
        return loan_case(word, self.russian_forms)


def distances(word, candidate):
    return Levenshtein.distance(word, candidate), OSA.distance(word, candidate)
