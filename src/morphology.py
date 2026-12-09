"""Kazakh case agreement for borrowed stems attested in the Russian corpus."""
from dataclasses import dataclass
import re

from .language_detector import fold

LATIN_LOAN = re.compile(r"[a-z]+-?(?:ға|ге|қа|ке|да|де|та|те|дан|ден|тан|тен|ды|ді|ты|ті|мен|пен|бен|ның|нің|дың|дің|тың|тің)")
INFORMAL = frozenset("барам барамға болад кирем кірем ғо боп кеп қап тг инста универ универге домашка домашканы щас ваще потом".split())
# Frequent unrelated words are left alone. Evaluate this conservative choice
# explicitly on natural typos that happen to coincide with dictionary entries.
SEED = {
    "kk": "ертең қазақша қазақ қазақстан бүгін кешігіп қалдым сәлем жасап болдың сені күтем проектті жіберші барам болады сабаққа универге домашканы жібере жіберемін тыңдайсың түсінемін папкаға файлды митингке кіресің",
    "ru": "потом митинг проект домашка отлично встреча дедлайн презентация созвон доклад файлы",
}


def is_latin_loan(word):
    return bool(LATIN_LOAN.fullmatch(word))


RUSSIAN_STEM = re.compile(r"[а-яё]+")
VOWELS = "аоуыэяёюеи"
FRONT_VOWELS = "эёеию"
HARD_FINALS = "бвгдкпстфхцчшщ"
FRONT_CLUSTERS = ("рк", "рг", "нк", "кс", "кт", "лк", "кль", "брь", "бль")
# Some clusters require a linking vowel or deletion instead of simple joining.
COMPLEX_FINALS = ("нд", "мп", "нг", "мб", "ск", "фт", "ст", "сть", "зд", "нкт")
COMPLEX_STEMS = frozenset(("акт", "факт", "артефакт", "объект", "субъект", "суперобъект"))
GENITIVE = ("ның", "нің", "дың", "дің", "тың", "тің")
DATIVE = ("ға", "ге", "қа", "ке")
CASE_ENDINGS = {form: case for case, endings in (("genitive", GENITIVE), ("dative", DATIVE))
                for ending in endings for form in (ending, fold(ending))}


@dataclass(frozen=True)
class LoanCase:
    form: str
    case: str


def loan_case(word, russian_forms):
    """Analyze an explicit genitive/dative ending without editing the stem."""
    case = CASE_ENDINGS.get(word[-3:]) or CASE_ENDINGS.get(word[-2:])
    if case is None:
        return None
    stem = word[:-3] if case == "genitive" else word[:-2]
    if len(stem) < 3 or stem not in russian_forms or not RUSSIAN_STEM.fullmatch(stem):
        return None
    if stem in COMPLEX_STEMS or stem.endswith(COMPLEX_FINALS + ("ъ", "и", "у", "ю", "я", "ов", "ев")):
        return None
    vowels = [letter for letter in stem if letter in VOWELS]
    if not vowels:
        return None
    final = stem.rstrip("ь")[-1]
    front = vowels[-1] in FRONT_VOWELS or stem.endswith(FRONT_CLUSTERS) or (len(vowels) == 1 and stem.endswith("ь"))
    if case == "dative":
        ending = ("қа", "ке") if final in HARD_FINALS else ("ға", "ге")
    elif final in HARD_FINALS:
        ending = ("тың", "тің")
    elif final in VOWELS + "мн":
        ending = ("ның", "нің")
    else:
        ending = ("дың", "дің")
    return LoanCase(stem + ending[front], case)


def is_cyrillic_loan(word, russian_forms):
    """Preserve an attested Russian stem followed by a plausible case suffix."""
    cases = (("ға", "ге"), ("қа", "ке"), ("да", "де"), ("та", "те"),
             ("дан", "ден"), ("тан", "тен"), ("ды", "ді"), ("ты", "ті"))
    for back, front in cases:
        for suffix in (back, front):
            if word.endswith(suffix):
                stem = word[:-len(suffix)]
                vowels = [letter for letter in stem if letter in "аоуыэяёюеи"]
                if len(stem) >= 4 and stem in russian_forms and vowels:
                    return (suffix == back) == (vowels[-1] in "аоуыя")
    return False


def suffix_bonus(observed, candidate, vocab):
    # An observed Russian base with an attested Kazakh accusative/dative
    # ending is evidence for keeping the loan stem. This is a ranking feature.
    for suffix in ("ті", "ді", "ты", "ды", "қа", "ке", "ға", "ге"):
        if candidate.endswith(suffix) and len(candidate) > len(suffix) + 2:
            stem = candidate[:-len(suffix)]
            if observed.startswith(stem) and stem in vocab["ru"]:
                return 0.45
    return 0.0
