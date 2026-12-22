"""Never-invent rules of the validation layer, one error type per test."""

from datetime import datetime
from zoneinfo import ZoneInfo

from never_invent.names import members_from
from never_invent.validator import validate

NOW = datetime(2026, 12, 22, 10, 0, tzinfo=ZoneInfo("Asia/Almaty"))
MEMBERS = members_from([
    {"id": "u1", "name": "Айдар Касымов", "aliases": ["Aidar Kassymov"]},
    {"id": "u2", "name": "Дана Ахметова", "aliases": ["Dana Akhmetova"]},
    {"id": "u3", "name": "Данияр Омаров"},
])


def one(transcript, task, scope=True, members=MEMBERS):
    return validate(transcript, members, {"tasks": [task]}, NOW, scope_check=scope)["drafts"][0]


def test_correct_values_are_kept():
    d = one("Данияр, подготовь презентацию до пятницы, высокий приоритет",
            {"title": "подготовь презентацию", "assignee_name": "Данияр", "due_text": "до пятницы",
             "priority": "high"})
    assert (d.assignee_id, d.due, d.priority, d.unsupported) == ("u3", "2026-12-25", "high", False)
    assert d.questions == []


def test_e1_name_not_said_is_removed_and_asked():
    d = one("Подготовь презентацию до пятницы", {"title": "подготовь презентацию", "assignee_name": "Айдар"})
    assert d.assignee_id is None
    assert d.questions[0]["field"] == "assignee"


def test_e2_non_member_is_removed_and_asked():
    d = one("Поручи Марату обновить README", {"title": "обновить README", "assignee_name": "Марат"})
    assert d.assignee_id is None
    assert d.questions == [{"field": "assignee", "reason": "not_a_member", "choices": []}]


def test_e3_deadline_not_said_is_removed():
    d = one("Айдар, обнови README", {"title": "обнови README", "assignee_name": "Айдар", "due_text": "до пятницы"})
    assert d.due is None


def test_e4_date_computed_by_the_parser_is_ignored():
    d = one("Айдар, обнови README до пятницы",
            {"title": "обнови README", "assignee_name": "Айдар", "due_text": "до пятницы", "due_date": "2026-12-26"})
    assert d.due == "2026-12-25"


def test_e5_task_not_asked_for_is_not_preselected():
    d = one("Айдар, обнови README", {"title": "Deploy the payment service", "assignee_name": "Айдар"})
    assert d.unsupported


def test_e7_priority_without_a_word_falls_back_to_medium():
    d = one("Айдар, обнови README", {"title": "обнови README", "assignee_name": "Айдар", "priority": "urgent"})
    assert d.priority == "medium"


def test_vague_deadline_becomes_a_question():
    d = one("На следующей неделе нужно провести тестирование",
            {"title": "провести тестирование", "due_text": "на следующей неделе"})
    assert d.due is None and {"field": "due", "reason": "ambiguous", "choices": []} in d.questions


def test_e8_deadline_from_another_task_needs_the_scope_rule():
    text = "Aidar, fix the login by Friday, and Dana, prepare the slides"
    task = {"title": "prepare the slides", "assignee_name": "Dana", "due_text": "by Friday"}
    assert one(text, task, scope=False).due == "2026-12-25"  # v1 lets it through (known gap)
    assert one(text, task, scope=True).due is None  # v2 removes it


def test_e9_assignee_from_another_task_needs_the_scope_rule():
    text = "Айдар закончит frontend, а Данияр проверит API"
    task = {"title": "проверит API", "assignee_name": "Айдар"}
    assert one(text, task, scope=False).assignee_id == "u1"
    assert one(text, task, scope=True).assignee_id is None


def test_known_limitation_a_non_task_with_matching_words_passes():
    # The layer checks evidence, not intent: "check the weather" is built from the user's words.
    # Intent ("not a task") stays with the parser and the confirmation step (FR-14 AC2).
    d = one("What's the weather tomorrow?", {"title": "the weather", "due_text": "tomorrow"})
    assert not d.unsupported


def test_nothing_selected_means_no_tasks():
    r = validate("What's the weather tomorrow?", MEMBERS,
                 {"tasks": [{"title": "Check the weather forecast", "due_text": "tomorrow"}]}, NOW)
    assert r["no_tasks"]
