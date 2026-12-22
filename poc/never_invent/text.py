"""Text helpers shared by the date normaliser, the name matcher and the validator.

Matching is done on a *key* form of each word: lower case, Latin names written in Cyrillic,
and Kazakh-specific letters folded to their nearest Russian letter (ә→а, қ→к, ...).
This lets "Aruzhan", "Аружан" and "Аружанға" be compared with each other.
"""

from __future__ import annotations

import re
import unicodedata

_WORD = re.compile(r"[0-9a-zа-яёәөүұіңғқһ]+")

_FOLD = str.maketrans(
    {
        "ә": "а", "ө": "о", "ү": "у", "ұ": "у", "і": "и", "ң": "н", "ғ": "г",
        "қ": "к", "һ": "х", "ё": "е", "й": "и", "ъ": "", "ь": "",
    }
)

# Greedy Latin -> Cyrillic for names; digraphs first.
_LATIN = [
    ("shch", "щ"), ("sh", "ш"), ("ch", "ч"), ("zh", "ж"), ("kh", "х"), ("ts", "ц"),
    ("ya", "я"), ("yu", "ю"), ("yo", "е"),
    ("a", "а"), ("b", "б"), ("c", "к"), ("d", "д"), ("e", "е"), ("f", "ф"), ("g", "г"),
    ("h", "х"), ("i", "и"), ("j", "ж"), ("k", "к"), ("l", "л"), ("m", "м"), ("n", "н"),
    ("o", "о"), ("p", "п"), ("q", "к"), ("r", "р"), ("s", "с"), ("t", "т"), ("u", "у"),
    ("v", "в"), ("w", "у"), ("x", "кс"), ("y", "и"), ("z", "з"),
]

# Case and possessive endings that may follow a name or a date word (in key form).
# Kazakh: -ға/-ге/-қа/-ке, -ның/-нің, -ды/-ді, -мен, -дан, -да ...; Russian: -а/-у/-ом/-ой/-е ...
SUFFIXES = frozenset(
    """га ге ка ке на не нын нин дын дин тын тин ды ди ты ти ны ни мен бен пен
    дан ден тан тен нан нен да де та те а я у ю ом ем ои еи е ы и ым им ов ев
    ги гиге ге""".split()
)

STOPWORDS = frozenset(
    """the a an and to by for of on in at until before please
    и а в во на до к ко по для с со что это нужно надо должен должна
    мен және ал да де мен үшін дейін""".split()
)


def lower(text: str) -> str:
    return unicodedata.normalize("NFC", text).lower().replace("ё", "е")


def words(text: str) -> list[str]:
    """Lower-case words in their original spelling (hyphens and punctuation split words)."""
    return _WORD.findall(lower(text))


def _latin_to_cyrillic(word: str) -> str:
    out, i = [], 0
    while i < len(word):
        for lat, cyr in _LATIN:
            if word.startswith(lat, i):
                out.append(cyr)
                i += len(lat)
                break
        else:
            out.append(word[i])
            i += 1
    return "".join(out)


def key(word: str) -> str:
    """Comparison key of one word."""
    w = lower(word)
    if re.fullmatch(r"[a-z]+", w):
        w = _latin_to_cyrillic(w)
    return w.translate(_FOLD)


def keys(text: str) -> list[str]:
    return [key(w) for w in words(text)]


def word_spans(text: str) -> list[tuple[str, int, int]]:
    """(key, start, end) for every word, with character offsets into the original text."""
    low = lower(text)
    return [(key(m.group()), m.start(), m.end()) for m in _WORD.finditer(low)]


def with_suffix(token: str, base: str) -> bool:
    """True if token is base, or base followed by a known case ending."""
    if token == base:
        return True
    return token.startswith(base) and token[len(base):] in SUFFIXES


def content_stems(text: str) -> list[str]:
    """4-letter stems of content words (length >= 3, not a stopword); used for title evidence."""
    out = []
    for w in words(text):
        if len(w) < 3 or w in STOPWORDS:
            continue
        out.append(key(w)[:4])
    return out
