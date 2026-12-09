from .morphology import INFORMAL, is_cyrillic_loan, is_latin_loan
from .tokenizer import LETTERS
from .language_detector import LATIN


def eligible(token, vocabulary, names, sentence_initial, russian=None, case_form=None):
    word = token.key
    if token.protected or not LETTERS.fullmatch(word) or not 3 <= len(word) <= 34:
        return False
    if word in INFORMAL or is_latin_loan(word) or LATIN.search(word):
        return False
    if case_form == word or (case_form is None and russian and is_cyrillic_loan(word, russian)):
        return False
    if word in vocabulary or (token.text[:1].isupper() and word in names):
        return False
    if token.text.isupper() or (token.text.istitle() and not sentence_initial):
        return False
    return token.text.islower() or token.text.istitle()
