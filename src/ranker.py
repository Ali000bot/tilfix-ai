from math import log1p
from .candidate_generator import distances
from .language_detector import detect, fold, neighboring_language
from .morphology import suffix_bonus

MODELS = ("baseline", "frequency", "character", "context", "no_trigram", "no_character", "no_language_morphology")
LABELS = dict(zip(MODELS, ("Levenshtein", "Damerau + frequency", "Character n-gram",
    "Context n-gram", "Context without trigrams", "Context without character LM", "Context without language or morphology")))


def weights(model, params):
    context = model in MODELS[3:]
    return (
        params["char"] if model in ("character", "context", "no_trigram", "no_language_morphology") else 0,
        params["ctx"] if context else 0,
        context and model != "no_language_morphology",
    )


def rank(engine, words, index, model, params):
    observed = words[index]
    candidates = set(engine.generator.candidates(observed))
    case = engine.generator.loan_case(observed) if model != "no_language_morphology" else None
    case_candidate = case.form if case and case.form != observed else None
    if case_candidate:
        candidates.add(case_candidate)
    language = neighboring_language(words, index, engine.languages)
    char_weight, context_weight, language_features = weights(model, params)
    left = words[max(0, index-2):index]
    right = words[index+1:index+3]
    order = 2 if model == "no_trigram" else 3

    def score(candidate):
        edit, osa = distances(observed, candidate)
        if model == "baseline":
            return -edit
        # Restore characteristic letters as one likely keyboard event.
        distance = 0.35 if fold(observed) == fold(candidate) else osa
        value = -2.4 * distance + params["freq"] * log1p(engine.frequency.get(candidate, 0))
        if char_weight:
            value += char_weight * engine.character.score(candidate)
        if context_weight:
            gain = engine.word.local_gain(candidate, left, right, order)
            value += context_weight * min(4.0, max(-4.0, gain))
        if language_features:
            candidate_language = detect(candidate, engine.languages)
            value += 0.42 * (language != "und" and language == candidate_language)
            value += suffix_bonus(observed, candidate, engine.languages)
        return value

    scores = {candidate: score(candidate) for candidate in candidates}
    if case_candidate and model != "baseline":
        # The supplied ending identifies the case. At this point the rule
        # has an attested, unchanged stem and a single compatible allomorph.
        scores[case_candidate] = max(scores.values()) + params["margin"] + 1
    return sorted(scores.items(), key=lambda item: (-item[1], item[0]))
