"""Attested forms plus a small guard for borrowings with Kazakh suffixes."""
import re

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
