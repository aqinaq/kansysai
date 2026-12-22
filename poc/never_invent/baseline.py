"""Rule-based baseline extractor (A1, Section 4.1), frozen before the parser is tuned.

* Splits the message at sentence ends and at a new member's name (same split as the validator).
* A part that ends with "?" is a question, not a task.
* Assignee: a word equal to a member's first name or alias (Latin/Cyrillic folded, no case endings).
* Deadline: a fixed list of phrases ("до пятницы", "завтра", "ертеңге дейін", "by Friday", ...);
  when several occur, the last one in the part is used. No absolute dates.
* Priority: the same keyword list as the validator. Title: the remaining words.
"""

from __future__ import annotations

import re
from datetime import datetime, timedelta

from .names import Member
from .text import key, lower, word_spans
from .validator import PRIORITY_WORDS, detect_priority, segment_ids

_WD_RU = ["понедельника", "вторника", "среды", "четверга", "пятницы", "субботы", "воскресенья"]
_WD_RU_ACC = ["понедельник", "вторник", "среду", "четверг", "пятницу", "субботу", "воскресенье"]
_WD_KK = ["дүйсенбіге", "сейсенбіге", "сәрсенбіге", "бейсенбіге", "жұмаға", "сенбіге", "жексенбіге"]
_WD_EN = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]

FIXED_PHRASES: dict[str, tuple[str, int]] = {}  # phrase -> ("rel", days) or ("wd", weekday)
for _p, _d in [("сегодня", 0), ("today", 0), ("бүгін", 0), ("завтра", 1), ("до завтра", 1),
               ("tomorrow", 1), ("ертең", 1), ("ертеңге дейін", 1), ("послезавтра", 2)]:
    FIXED_PHRASES[_p] = ("rel", _d)
for _i in range(7):
    FIXED_PHRASES["до " + _WD_RU[_i]] = ("wd", _i)
    FIXED_PHRASES["в " + _WD_RU_ACC[_i]] = ("wd", _i)
    FIXED_PHRASES[_WD_KK[_i] + " дейін"] = ("wd", _i)
    FIXED_PHRASES["by " + _WD_EN[_i]] = ("wd", _i)
    FIXED_PHRASES["on " + _WD_EN[_i]] = ("wd", _i)

_FILLER = set(
    """создай задачу для поручи нужно надо должен должна сегодня договорились что а и and
    please тапсырмасын бер тапсыр""".split()
)


def _resolve(kind: str, value: int, now: datetime) -> str:
    today = now.date()
    if kind == "rel":
        return (today + timedelta(days=value)).isoformat()
    delta = (value - today.weekday()) % 7 or 7
    return (today + timedelta(days=delta)).isoformat()


def extract(transcript: str, members: list[Member], now: datetime) -> list[dict]:
    spans = word_spans(transcript)
    seg = segment_ids(transcript, members)
    first_names = {}
    for m in members:
        for n in (m.name, *m.aliases):
            first_names[key(n.split()[0])] = m.id
    tasks = []
    for s in sorted(set(seg)):
        idx = [i for i, x in enumerate(seg) if x == s]
        start, end = spans[idx[0]][1], spans[idx[-1]][2]
        part = transcript[start:end]
        tail = transcript[end : end + 2]
        if "?" in tail:
            continue
        low = lower(part)
        assignee = next((first_names[spans[i][0]] for i in idx if spans[i][0] in first_names), None)

        due, due_pos, due_words = None, -1, set()
        for phrase, (kind, val) in FIXED_PHRASES.items():
            for m in re.finditer(r"(?<![\w])" + re.escape(phrase) + r"(?![\w])", low):
                if m.start() > due_pos or (m.start() == due_pos and len(phrase) > len(" ".join(due_words))):
                    due, due_pos, due_words = _resolve(kind, val, now), m.start(), set(phrase.split())

        prio_words = {w for _, ps in PRIORITY_WORDS for p in ps for w in p.split()}
        title_words = []
        for i in idx:
            raw = low[spans[i][1] - start : spans[i][2] - start]
            if spans[i][0] in first_names or raw in due_words or raw in prio_words or raw in _FILLER:
                continue
            title_words.append(raw)
        if len(title_words) < 2:
            continue
        tasks.append({
            "title": " ".join(title_words),
            "assignee_id": assignee,
            "due": due,
            "priority": detect_priority(part) or "medium",
        })
    return tasks
