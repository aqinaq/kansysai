"""Member-only name matching (FR-12 AC4)."""

import pytest

from never_invent.names import match_member, members_from, word_matches_name
from never_invent.text import key

MEMBERS = members_from([
    {"id": "u1", "name": "Айдар Касымов", "aliases": ["Aidar Kassymov"]},
    {"id": "u2", "name": "Дана Ахметова", "aliases": ["Dana Akhmetova"]},
    {"id": "u3", "name": "Данияр Омаров", "aliases": ["Daniyar Omarov"]},
    {"id": "u4", "name": "Али Сейтов", "aliases": ["Ali Seitov"]},
    {"id": "u5", "name": "Аружан Бекова", "aliases": ["Aruzhan Bekova"]},
])
TWO_DANAS = MEMBERS + members_from([{"id": "u6", "name": "Дана Серікқызы"}])


@pytest.mark.parametrize("spoken,expected", [
    ("Данияр", "u3"), ("Данияра", "u3"), ("Даниярға", "u3"), ("Daniyar", "u3"), ("Данеяр", "u3"),
    ("Айдар", "u1"), ("Aidar", "u1"), ("Айдару", "u1"),
    ("Дана", "u2"), ("Дане", "u2"), ("Дану", "u2"), ("Dana", "u2"),
    ("Аружан", "u5"), ("Аружанға", "u5"), ("Aruzhan", "u5"),
    ("Али", "u4"), ("Омаров", "u3"),
])
def test_unique(spoken, expected):
    m = match_member(spoken, MEMBERS)
    assert m.status == "unique" and m.member_ids == (expected,)


@pytest.mark.parametrize("spoken", ["Марат", "Марату", "Bob", "Ерлан", "задачу"])
def test_non_member_is_never_assigned(spoken):
    assert match_member(spoken, MEMBERS).status == "none"


def test_two_members_with_the_same_first_name_is_ambiguous():
    m = match_member("Дана", TWO_DANAS)
    assert m.status == "ambiguous" and set(m.member_ids) == {"u2", "u6"}


def test_surname_resolves_the_ambiguity():
    assert match_member("Дана Серікқызы", TWO_DANAS).member_ids == ("u6",)


def test_short_names_need_an_exact_form():
    assert not word_matches_name(key("Алик"), key("Али"))
    assert not word_matches_name(key("данные"), key("Дана"))
