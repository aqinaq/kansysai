"""Match spoken names against project members only (FR-12 AC4).

A name matches a member when one of its words equals the member's first name, surname or alias
(in key form, so Latin/Cyrillic and Kazakh letters compare equal), allowing case endings
("Даниярға", "Данияра", "Дане") and one small typo in longer names.
"""

from __future__ import annotations

from dataclasses import dataclass
from difflib import SequenceMatcher

from .text import keys, with_suffix

# Russian endings that replace the final -а/-я of a name: Дана -> Дану, Дане, Даны, Даной.
_A_STEM_ENDINGS = {"у", "е", "ы", "и", "ои", "еи", "ю"}


def word_matches_name(token: str, name: str) -> bool:
    """token and name are key() forms of single words."""
    if not token or not name:
        return False
    if with_suffix(token, name):
        return True
    if name[-1] in "ая" and token[:-1] == name[:-1] and token[-1:] in _A_STEM_ENDINGS:
        return True
    if name[-1] in "ая" and token[:-2] == name[:-1] and token[-2:] in _A_STEM_ENDINGS:
        return True
    if len(name) >= 5 and abs(len(token) - len(name)) <= 1:
        return SequenceMatcher(None, token, name).ratio() >= 0.83
    return False


@dataclass(frozen=True)
class Member:
    id: str
    name: str
    aliases: tuple[str, ...] = ()

    def name_parts(self) -> list[list[str]]:
        """[[first, surname], ...] in key form, for the main name and every alias."""
        return [keys(n) for n in (self.name, *self.aliases)]


def members_from(raw: list[dict]) -> list[Member]:
    return [Member(m["id"], m["name"], tuple(m.get("aliases", ()))) for m in raw]


@dataclass(frozen=True)
class MemberMatch:
    status: str  # unique | ambiguous | none
    member_ids: tuple[str, ...] = ()


def match_member(spoken: str, members: list[Member]) -> MemberMatch:
    """spoken: the words of the name as they occur in the transcript (e.g. 'Данияра')."""
    spoken_keys = [k for k in keys(spoken) if len(k) >= 2]
    if not spoken_keys:
        return MemberMatch("none")
    scored: list[tuple[int, str]] = []
    for m in members:
        best = 0
        for parts in m.name_parts():
            hits = sum(any(word_matches_name(s, p) for p in parts) for s in spoken_keys)
            first_hit = any(word_matches_name(s, parts[0]) for s in spoken_keys)
            if hits:
                best = max(best, hits * 2 + (1 if first_hit else 0))
        if best:
            scored.append((best, m.id))
    if not scored:
        return MemberMatch("none")
    top = max(s for s, _ in scored)
    ids = tuple(i for s, i in scored if s == top)
    return MemberMatch("unique" if len(ids) == 1 else "ambiguous", ids)


def name_in_transcript(name: str, transcript_keys: list[str]) -> list[int]:
    """Positions of transcript words that are a form of any word of `name`."""
    name_keys = keys(name)
    return [i for i, t in enumerate(transcript_keys) if any(word_matches_name(t, n) for n in name_keys)]
