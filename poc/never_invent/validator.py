"""Never-invent validation of command-parser output (FR-12 AC4, FR-14, SC2).

validate(transcript, members, candidate, now) takes the parser's JSON (schema of FR-12 AC1) and
returns drafts in which every assignee, deadline and task is backed by words in the transcript.
Anything without evidence is removed and, where the user must decide, turned into a question.
"""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime

from .dates import parse_due
from .names import Member, match_member, name_in_transcript
from .text import content_stems, key, keys, lower, word_spans, words

PRIORITY_WORDS = [  # checked in this order: "не срочно" must win over "срочно"
    ("low", ["низкий приоритет", "не срочно", "low priority", "төмен", "маңызды емес"]),
    ("urgent", ["срочно", "срочная", "срочный", "urgent", "asap", "шұғыл", "тез арада", "немедленно"]),
    ("high", ["высокий приоритет", "высокий", "важно", "важная", "high priority", "маңызды", "жоғары"]),
]
_DUE_FILLER = {"до", "к", "ко", "by", "until", "before", "деиин", "по", "на", "the", "в", "во"}
_SENTENCE_END = re.compile(r"[.!?;]")


def detect_priority(text: str) -> str | None:
    low = lower(text)
    for level, phrases in PRIORITY_WORDS:
        if any(re.search(r"(?<![\w])" + re.escape(p) + r"(?![\w])", low) for p in phrases):
            return level
    return None


@dataclass
class Draft:
    title: str
    assignee_id: str | None = None
    due: str | None = None  # ISO date in the project timezone
    priority: str = "medium"
    unsupported: bool = False  # task words not found in the transcript: not pre-selected
    questions: list[dict] = field(default_factory=list)
    dropped: list[dict] = field(default_factory=list)

    def ask(self, field_name: str, reason: str, choices: tuple[str, ...] = ()) -> None:
        self.questions.append({"field": field_name, "reason": reason, "choices": list(choices)})

    def drop(self, field_name: str, value, reason: str) -> None:
        self.dropped.append({"field": field_name, "value": value, "reason": reason})


def segment_ids(transcript: str, members: list[Member]) -> list[int]:
    """Part of the message each word belongs to: split at sentence ends and at a new member's name."""
    spans = word_spans(transcript)
    tk = [k for k, _, _ in spans]
    seg, current, seen = [], 0, set()
    prev_end = 0
    for i, (_, start, end) in enumerate(spans):
        if i and _SENTENCE_END.search(transcript[prev_end:start]):
            current, seen = current + 1, set()
        mentioned = {m.id for m in members if i in name_in_transcript(m.name.split()[0], tk)}
        mentioned |= {m.id for m in members for a in m.aliases if i in name_in_transcript(a.split()[0], tk)}
        if mentioned and seen and not (mentioned & seen):
            current, seen = current + 1, set()
        seen |= mentioned
        seg.append(current)
        prev_end = end
    return seg


def _phrase_positions(phrase: str, tk: list[str]) -> list[int]:
    """Word positions where the phrase occurs (filler words like 'до', 'by' are ignored)."""
    core = [k for k in keys(phrase) if k not in _DUE_FILLER]
    if not core:
        return []
    n = len(core)
    hits = []
    for i in range(len(tk) - n + 1):
        if tk[i : i + n] == core:
            hits.extend(range(i, i + n))
    return hits


def _title_positions(title: str, tk: list[str]) -> tuple[float, list[int]]:
    stems = content_stems(title)
    if not stems:
        return 0.0, []
    pos, found = [], 0
    for s in stems:
        p = [i for i, t in enumerate(tk) if t[:4] == s]
        if p:
            found += 1
            pos.extend(p)
    return found / len(stems), pos


def validate(
    transcript: str,
    members: list[Member],
    candidate: dict,
    now: datetime,
    scope_check: bool = True,
) -> dict:
    spans = word_spans(transcript)
    tk = [k for k, _, _ in spans]
    seg = segment_ids(transcript, members)
    drafts: list[Draft] = []

    for t in candidate.get("tasks", []):
        d = Draft(title=(t.get("title") or "").strip())

        # 1. The task itself must come from the user's words.
        ratio, tpos = _title_positions(d.title, tk)
        if ratio < 0.5:
            d.unsupported = True
            d.drop("task", d.title, "title_not_in_transcript")
        home = Counter(seg[p] for p in tpos).most_common(1)[0][0] if tpos else None

        def in_scope(positions: list[int]) -> list[int]:
            if not scope_check or home is None:
                return positions
            return [p for p in positions if seg[p] == home]

        # 2. Assignee: spoken in this part of the message and exactly one project member.
        name = (t.get("assignee_name") or "").strip()
        if not name:
            d.ask("assignee", "missing")
        else:
            pos = name_in_transcript(name, tk)
            scoped = in_scope(pos)
            if not pos:
                d.drop("assignee", name, "name_not_in_transcript")
                d.ask("assignee", "missing")
            elif not scoped:
                d.drop("assignee", name, "name_in_other_part_of_message")
                d.ask("assignee", "missing")
            else:
                spoken = " ".join(words(transcript)[p] for p in scoped)
                mm = match_member(spoken, members)
                if mm.status == "unique":
                    d.assignee_id = mm.member_ids[0]
                elif mm.status == "ambiguous":
                    d.drop("assignee", name, "several_members_match")
                    d.ask("assignee", "ambiguous", mm.member_ids)
                else:
                    d.drop("assignee", name, "not_a_project_member")
                    d.ask("assignee", "not_a_member")

        # 3. Deadline: only from a phrase the user said; the date is computed here, never by the LLM.
        if t.get("due_date"):
            d.drop("due_date", t["due_date"], "parser_date_ignored_recomputed")
        due_text = (t.get("due_text") or "").strip()
        if due_text:
            dpos = _phrase_positions(due_text, tk)
            if not dpos:
                d.drop("due", due_text, "phrase_not_in_transcript")
            elif not in_scope(dpos):
                d.drop("due", due_text, "phrase_in_other_part_of_message")
            else:
                r = parse_due(due_text, now)
                if r.status == "ok":
                    d.due = r.due.isoformat()
                elif r.status in ("ambiguous", "past"):
                    d.ask("due", r.status)
                else:
                    d.drop("due", due_text, "not_a_date")

        # 4. Priority: a non-default level needs a priority word in this part of the message.
        if home is not None and scope_check:
            part = [i for i, s in enumerate(seg) if s == home]
            text = transcript[spans[part[0]][1] : spans[part[-1]][2]]
        else:
            text = transcript
        detected = detect_priority(text) or "medium"
        asked = t.get("priority") or "medium"
        if asked != detected:
            d.drop("priority", asked, "no_priority_word" if detected == "medium" else "priority_word_differs")
        d.priority = detected

        drafts.append(d)

    selected = [d for d in drafts if not d.unsupported]
    return {
        "drafts": drafts,
        "no_tasks": not selected,
        "needs_clarification": any(d.questions for d in selected),
    }


