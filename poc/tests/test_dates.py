"""P3: date normaliser cases. Reference time Tue 22 Dec 2026 10:00 Asia/Almaty."""

from datetime import date, datetime
from zoneinfo import ZoneInfo

import pytest

from never_invent.dates import parse_due

NOW = datetime(2026, 12, 22, 10, 0, tzinfo=ZoneInfo("Asia/Almaty"))

OK_CASES = [
    # relative days
    ("ru", "сегодня", date(2026, 12, 22)),
    ("ru", "до завтра", date(2026, 12, 23)),
    ("ru", "послезавтра", date(2026, 12, 24)),
    ("en", "today", date(2026, 12, 22)),
    ("en", "by tomorrow", date(2026, 12, 23)),
    ("en", "the day after tomorrow", date(2026, 12, 24)),
    ("kk", "бүгін", date(2026, 12, 22)),
    ("kk", "ертеңге дейін", date(2026, 12, 23)),
    ("kk", "ертең", date(2026, 12, 23)),
    ("kk", "бүрсігүні", date(2026, 12, 24)),
    # weekdays: next occurrence; the same weekday as today means next week
    ("ru", "до среды", date(2026, 12, 23)),
    ("ru", "до четверга", date(2026, 12, 24)),
    ("ru", "до пятницы", date(2026, 12, 25)),
    ("ru", "в пятницу", date(2026, 12, 25)),
    ("ru", "до понедельника", date(2026, 12, 28)),
    ("ru", "до вторника", date(2026, 12, 29)),
    ("ru", "на следующий понедельник", date(2026, 12, 28)),
    ("ru", "в следующую пятницу", date(2027, 1, 1)),
    ("en", "by Friday", date(2026, 12, 25)),
    ("en", "next Monday", date(2026, 12, 28)),
    ("en", "on Sunday", date(2026, 12, 27)),
    ("kk", "жұмаға дейін", date(2026, 12, 25)),
    ("kk", "сәрсенбіге дейін", date(2026, 12, 23)),
    ("kk", "келесі дүйсенбіге дейін", date(2026, 12, 28)),
    ("kk", "сенбіге", date(2026, 12, 26)),
    # absolute dates; a passed date moves to next year
    ("ru", "до 15 января", date(2027, 1, 15)),
    ("ru", "к пятнадцатому января", date(2027, 1, 15)),
    ("ru", "до 30 декабря", date(2026, 12, 30)),
    ("ru", "двадцать пятого декабря", date(2026, 12, 25)),
    ("en", "January 15", date(2027, 1, 15)),
    ("en", "by 31 December", date(2026, 12, 31)),
    ("kk", "15 қаңтарға дейін", date(2027, 1, 15)),
    ("kk", "28 желтоқсанға дейін", date(2026, 12, 28)),
    # day without a month: this month, or next month if it has passed
    ("ru", "к пятнадцатому", date(2027, 1, 15)),
    ("ru", "до 28-го", date(2026, 12, 28)),
    ("en", "by the 30th", date(2026, 12, 30)),
    # mixed speech
    ("mixed", "deadline жұмаға дейін", date(2026, 12, 25)),
    ("mixed", "сдать до пятницы, please", date(2026, 12, 25)),
]


@pytest.mark.parametrize("lang,text,expected", OK_CASES, ids=[c[1] for c in OK_CASES])
def test_ok(lang, text, expected):
    r = parse_due(text, NOW)
    assert r.status == "ok", (lang, text, r)
    assert r.due == expected


VAGUE_CASES = [
    ("ru", "на следующей неделе", "ambiguous"),
    ("ru", "в конце месяца", "ambiguous"),
    ("ru", "скоро", "ambiguous"),
    ("en", "next week", "ambiguous"),
    ("en", "soon", "ambiguous"),
    ("kk", "келесі аптада", "ambiguous"),
    ("kk", "жақында", "ambiguous"),
    ("ru", "до января", "ambiguous"),
    ("ru", "до 31 февраля", "ambiguous"),
    ("ru", "вчера", "past"),
    ("en", "yesterday", "past"),
    ("kk", "кеше", "past"),
]


@pytest.mark.parametrize("lang,text,status", VAGUE_CASES, ids=[c[1] for c in VAGUE_CASES])
def test_vague_or_past_asks_instead_of_guessing(lang, text, status):
    r = parse_due(text, NOW)
    assert r.status == status
    assert r.due is None


NOT_A_DATE = ["подготовить презентацию", "fix the login", "API тексеру", "первый приоритет", "you may start",
              "", None, "версия 2"]


@pytest.mark.parametrize("text", NOT_A_DATE)
def test_no_date_is_invented(text):
    r = parse_due(text, NOW)
    assert r.status == "none" and r.due is None


def test_same_weekday_means_next_week():
    assert parse_due("до вторника", NOW).due == date(2026, 12, 29)


def test_case_count_meets_p3():
    assert len(OK_CASES) + len(VAGUE_CASES) + len(NOT_A_DATE) >= 30
