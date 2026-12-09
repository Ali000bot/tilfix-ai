import gzip
import json
from collections import Counter
from dataclasses import asdict
from pathlib import Path
from .candidate_generator import CandidateGenerator, distances
from .error_detector import eligible
from .language_detector import detect, fold
from .language_model import CharacterLM, WordLM
from .morphology import SEED
from .ranker import MODELS, rank
from .tokenizer import BOUNDARY, LETTERS, chunks, restore_case, tokenize

DEFAULT = {"freq": 0.55, "char": 0.6, "ctx": 0.45, "margin": 0.4}


class Corrector:
    def __init__(self, rows, names=(), config=None, frequency=None, languages=None, char_state=None, word_state=None,
                 loan_morphology=True):
        if frequency is None:
            languages = {lang: Counter(words.split()) for lang, words in SEED.items()}
            frequency = languages["kk"] + languages["ru"]
            for row in rows:
                for word in (t.key for t in tokenize(row["text"]) if not t.protected and LETTERS.fullmatch(t.key)):
                    if 2 <= len(word) <= 36:
                        frequency[word] += 1
                        if row["lang"] in languages:
                            languages[row["lang"]][word] += 1
        self.languages = languages
        self.frequency = frequency
        self.names = frozenset(names)
        self.config = config or {model: dict(DEFAULT) for model in MODELS}
        self.generator = CandidateGenerator(frequency, languages["ru"] if loan_morphology else None)
        self.character = CharacterLM(frequency, char_state)
        self.word = WordLM((words for row in rows for words in chunks(row["text"])), frequency, word_state)

    @classmethod
    def load(cls, path, *, loan_morphology=True):
        with gzip.open(Path(path), "rt", encoding="utf-8") as file:
            return cls(**json.load(file), loan_morphology=loan_morphology)

    def save(self, path):
        state = {"rows": [], "names": sorted(self.names), "config": self.config,
                 "frequency": self.frequency, "languages": self.languages,
                 "char_state": self.character.state(), "word_state": self.word.state()}
        payload = json.dumps(state, ensure_ascii=False, separators=(",", ":")).encode()
        Path(path).write_bytes(gzip.compress(payload, mtime=0))

    def inspect(self, text):
        tokens = tokenize(text)
        groups = []
        current = []
        for token in tokens:
            if current and BOUNDARY.search(text[current[-1].end:token.start]):
                groups.append(current)
                current = []
            current.append(token)
        if current:
            groups.append(current)
        return tokens, groups

    def correct(self, text, model="context"):
        if model not in MODELS:
            raise ValueError(f"Unknown model {model}")
        params = self.config[model]
        tokens, groups = self.inspect(text)
        suggestions = []
        for group in groups:
            words = [t.key if not t.protected else "<unk>" for t in group]
            for index, token in enumerate(group):
                case = self.generator.loan_case(token.key) if model != "no_language_morphology" else None
                if not eligible(token, self.frequency, self.names, index == 0, self.languages["ru"],
                                case_form=case.form if case else None):
                    continue
                ranked = rank(self, words, index, model, params)
                if not ranked:
                    continue
                best = ranked[0][0]
                case_match = case is not None and best == case.form
                alternatives = []
                for candidate, score in ranked[:3]:
                    alternatives.append({"text": restore_case(token.text, candidate),
                                         "language": "mixed" if case and candidate == case.form
                                         else detect(candidate, self.languages),
                                         "edit_distance": distances(token.key, candidate)[1],
                                         "rank_score": round(score, 3)})
                spacing = ranked[0][1] - ranked[1][1] if len(ranked) > 1 else None
                folded_matches = [candidate for candidate, _ in ranked if fold(candidate) == fold(token.key)]
                safe_restore = model != "baseline" and len(folded_matches) == 1 and folded_matches[0] == best
                suggestions.append({
                    "start": token.start, "end": token.end, "original": token.text,
                    "alternatives": alternatives,
                    "score_gap": spacing, "safe_restore": safe_restore,
                    "auto": safe_restore or spacing is None or spacing > params["margin"],
                    "reason": f"Kazakh {case.case} ending on a Russian stem" if case_match else
                    "Kazakh letter restoration" if fold(best) == fold(token.key) else "Possible spelling error",
                })
        corrected = text
        for item in reversed(suggestions):
            if item["auto"]:
                corrected = corrected[:item["start"]] + item["alternatives"][0]["text"] + corrected[item["end"]:]
        return {"text": corrected, "suggestions": suggestions,
                "tokens": [{**asdict(t), "language": "protected" if t.protected else detect(t.key, self.languages)} for t in tokens]}
