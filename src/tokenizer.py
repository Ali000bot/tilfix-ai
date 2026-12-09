"""Keep original spans while normalizing vocabulary lookups."""
from dataclasses import dataclass
import re
import unicodedata

# Protected forms are emitted as one token, including common Markdown/code spans.
TOKEN = re.compile(
    r'(?P<protected>`[^`\n]+`|(?:https?://|www\.)[^\s<>]+|'
    r'[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}|[@#][\w]+|'
    r'\w+(?:[_/][\w.-]+)+|\w*\d[\w.-]*)|'
    r"(?P<word>[^\W\d_]+(?:[-’'][^\W\d_]+)*)",
    re.UNICODE,
)
LETTERS = re.compile(r"[a-zа-яёәғқңөұүһі]+(?:[-’'][a-zа-яёәғқңөұүһі]+)*\Z")
BOUNDARY = re.compile(r"[.!?…\n;]")


@dataclass(frozen=True)
class Token:
    text: str
    start: int
    end: int
    protected: bool = False

    @property
    def key(self):
        return normalize(self.text)


def normalize(word):
    return unicodedata.normalize("NFC", word).casefold()


def tokenize(text):
    return [Token(m[0], m.start(), m.end(), m.lastgroup == "protected") for m in TOKEN.finditer(text)]


def restore_case(source, word):
    if source.isupper():
        return word.upper()
    if source.istitle():
        return word[:1].upper() + word[1:]
    return word


def chunks(text):
    """Training sequences use the same boundaries as inference."""
    for part in BOUNDARY.split(text):
        words = [t.key if not t.protected and LETTERS.fullmatch(t.key) else "<unk>" for t in tokenize(part)]
        if words:
            yield words
