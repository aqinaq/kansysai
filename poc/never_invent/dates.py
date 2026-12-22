"""Deadline normaliser for kk / ru / en phrases (FR-12 AC3).

parse_due("до пятницы", now) -> DueResult("ok", date(2026, 12, 25), "пятницы")

Rules (documented so the UI and tests agree):
* A weekday means its next occurrence after today; the same weekday as today means one week later.
* "next <weekday>" / "следующий ..." / "келесі ..." means that weekday in the next calendar week.
* A day and month without a year means the next such date (this year, or next year if it has passed).
* A day without a month means this month, or next month if the day has passed.
* Vague phrases (next week, soon, end of month) -> "ambiguous": the UI asks instead of guessing.
* Past phrases (yesterday) -> "past": the UI asks.
* Nothing recognised -> "none".
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, datetime, timedelta

from .text import key, words, with_suffix

# Keys are in text.key() form (folded letters, й->и, ь removed).
_WEEKDAYS: dict[int, set[str]] = {
    0: {"мондаи", "понеделник", "понеделника", "понеделнику", "дуисенби"},
    1: {"туесдаи", "вторник", "вторника", "вторнику", "сеисенби"},
    2: {"уеднесдаи", "среда", "среду", "среды", "среде", "сарсенби"},
    3: {"тхурсдаи", "четверг", "четверга", "четвергу", "беисенби"},
    4: {"фридаи", "пятница", "пятницу", "пятницы", "пятнице", "жума"},
    5: {"сатурдаи", "суббота", "субботу", "субботы", "субботе", "сенби"},
    6: {"сундаи", "воскресене", "воскресеня", "воскресеню", "жексенби"},
}
_KK_WEEKDAY_BASES = {"дуисенби", "сеисенби", "сарсенби", "беисенби", "жума", "сенби", "жексенби"}

_MONTHS: dict[str, int] = {}
for _n, _forms in enumerate(
    [
        "january jan января январь кантар",
        "february feb февраля февраль акпан",
        "march mar марта март наурыз",
        "april apr апреля апрель сауир",
        "may мая маи мамыр",
        "june jun июня июнь маусым",
        "july jul июля июль шилде",
        "august aug августа август тамыз",
        "september sep sept сентября сентябрь кыркуиек",
        "october oct октября октябрь казан",
        "november nov ноября ноябрь караша",
        "december dec декабря декабрь желтоксан",
    ],
    start=1,
):
    for _f in _forms.split():
        _MONTHS[key(_f)] = _n
_KK_MONTH_BASES = {"кантар", "акпан", "наурыз", "сауир", "мамыр", "маусым", "шилде", "тамыз",
                   "кыркуиек", "казан", "караша", "желтоксан"}

_TODAY = {"тодаи", "сегодня", "бугин"}
_TOMORROW = {"томорроу", "завтра", "ертен"}
_DAY_AFTER = {"послезавтра", "бурсигуни", "бурсугуни"}
_PAST = {"иестердаи", "вчера", "кеше"}
_NEXT = {"некст", "следующии", "следующую", "следующего", "следующеи", "следующему", "келеси"}
_VAGUE = {"уеек", "неделе", "неделю", "недели", "апта", "аптада", "аптага", "аптанын",
          "монтх", "месяца", "месяц", "конце", "соон", "скоро", "жакында", "позже", "латер",
          "кеиин", "асап"}

# Russian ordinal stems (key form), longest first so "пятнадцат" wins over "пят".
_RU_ORDINALS = sorted(
    {
        "перв": 1, "втор": 2, "трет": 3, "четверт": 4, "пят": 5, "шест": 6, "седм": 7,
        "восм": 8, "девят": 9, "десят": 10, "одиннадцат": 11, "двенадцат": 12,
        "тринадцат": 13, "четырнадцат": 14, "пятнадцат": 15, "шестнадцат": 16,
        "семнадцат": 17, "восемнадцат": 18, "девятнадцат": 19, "двадцат": 20, "тридцат": 30,
    }.items(),
    key=lambda kv: -len(kv[0]),
)
_RU_ORD_ENDINGS = {"ого", "ому", "ое", "его", "ему", "ыи", "ии", "ои"}
_DAY_ONLY_ENDINGS = ("ого", "ому", "его", "ему")  # genitive/dative: "до пятого", "к пятому"
_SHORT_MONTH_WORDS = {"маи", "жан", "мар"}
_EN_ORDINAL = re.compile(r"^(\d{1,2})(st|nd|rd|th)?$")


@dataclass(frozen=True)
class DueResult:
    status: str  # ok | ambiguous | past | none
    due: date | None = None
    phrase: str = ""


def _weekday_of(k: str) -> int | None:
    for wd, forms in _WEEKDAYS.items():
        if k in forms:
            return wd
    for base in _KK_WEEKDAY_BASES:
        if with_suffix(k, base):
            return next(wd for wd, f in _WEEKDAYS.items() if base in f)
    return None


def _month_of(k: str) -> int | None:
    if k in _MONTHS:
        return _MONTHS[k]
    for base in _KK_MONTH_BASES:
        if with_suffix(k, base):
            return _MONTHS[base]
    return None


def _ru_ordinal(k: str) -> int | None:
    for stem, value in _RU_ORDINALS:
        if k.startswith(stem) and k[len(stem):] in _RU_ORD_ENDINGS:
            return value
    return None


def _day_number(tokens: list[str], i: int) -> int | None:
    """Day of month at position i: '15', '15th', 'пятнадцатого', 'двадцать пятого'."""
    if i < 0 or i >= len(tokens):
        return None
    t = tokens[i]
    m = _EN_ORDINAL.match(t)
    if m:
        return int(m.group(1))
    value = _ru_ordinal(t)
    if value is not None:
        if i > 0 and tokens[i - 1] in {"двадцат", "тридцат"} and value < 10:
            return (20 if tokens[i - 1] == "двадцат" else 30) + value
        return value
    return None


def _safe_date(y: int, m: int, d: int) -> date | None:
    try:
        return date(y, m, d)
    except ValueError:
        return None


def parse_due(text: str | None, now: datetime) -> DueResult:
    if not text:
        return DueResult("none")
    today = now.date()
    raw = words(text)
    tokens = [key(w) for w in raw]

    for i, t in enumerate(tokens):
        if t in _PAST:
            return DueResult("past", None, raw[i])
        if t in _DAY_AFTER or (t == "афтер" and i + 1 < len(tokens) and tokens[i + 1] in _TOMORROW):
            return DueResult("ok", today + timedelta(days=2), raw[i])
        if t in _TODAY or with_suffix(t, "бугин"):
            return DueResult("ok", today, raw[i])
        if t in _TOMORROW or with_suffix(t, "ертен"):
            return DueResult("ok", today + timedelta(days=1), raw[i])

        wd = _weekday_of(t)
        if wd is not None:
            is_next = i > 0 and tokens[i - 1] in _NEXT
            if is_next:
                monday_next = today - timedelta(days=today.weekday()) + timedelta(days=7)
                return DueResult("ok", monday_next + timedelta(days=wd), raw[i])
            delta = (wd - today.weekday()) % 7 or 7
            return DueResult("ok", today + timedelta(days=delta), raw[i])

        month = _month_of(t)
        if month is not None:
            day = None
            for j in (i - 1, i - 2, i + 1):  # "15 января", "15 го января", "January 15"
                day = _day_number(tokens, j)
                if day is not None:
                    break
            if day is None:
                if t in _SHORT_MONTH_WORDS:  # "may", "jan", "mar" are also ordinary words
                    continue
                return DueResult("ambiguous", None, raw[i])
            d = _safe_date(today.year, month, day)
            if d is None:
                return DueResult("ambiguous", None, raw[i])
            if d < today:
                d = _safe_date(today.year + 1, month, day)
            return DueResult("ok", d, raw[i])

    # Day without a month: "к пятнадцатому", "до 15-го", "by the 15th". A bare number is not a date.
    for i, t in enumerate(tokens):
        day = None
        m = _EN_ORDINAL.match(t)
        if m and m.group(2):
            day = int(m.group(1))
        elif t.isdigit() and len(t) <= 2 and i + 1 < len(tokens) and tokens[i + 1] in {"го", "ое", "ши", "шы"}:
            day = int(t)
        elif any(t.endswith(e) for e in _DAY_ONLY_ENDINGS):
            day = _day_number(tokens, i)
        if day is not None:
            y, m_ = today.year, today.month
            if day < today.day:
                y, m_ = (y + 1, 1) if m_ == 12 else (y, m_ + 1)
            d = _safe_date(y, m_, day)
            return DueResult("ok", d, raw[i]) if d else DueResult("ambiguous", None, raw[i])

    for i, t in enumerate(tokens):
        if t in _VAGUE or t in _NEXT:
            return DueResult("ambiguous", None, raw[i])
    return DueResult("none")
