# PoC: never-invent validation layer for the command parser

Capstone Assignment 2, part D. Owner: Akbope Bakytkeldy. Risk addressed: **R03** (the parser invents or
mis-attributes an assignee, deadline or task) and ADR-02 (deterministic validation after the LLM).

## 1. Technical question (fixed before testing, 22 Dec 2026)

Can a deterministic layer that runs **after** the LLM parser (FR-12) guarantee that no invented assignee,
deadline or task reaches the draft screen, without throwing away the correct values the parser found?

The layer never trusts the parser's own values. It accepts a field only when it can find the evidence
in the transcript itself:

| Field | Rule |
|---|---|
| Task | At least half of the title's content words occur in the transcript; otherwise the draft is marked *unsupported* and is not pre-selected. |
| Assignee | The spoken name occurs in the transcript **and** matches exactly one project member (kk/ru/en spelling, Latin or Cyrillic, case endings, small typos). Not a member or several matches: empty field + clarification question. |
| Deadline | The parser returns only the spoken phrase (`due_text`). The phrase must occur in the transcript; the date is recomputed by our own normaliser in the project timezone. A date the parser computed itself is ignored. Vague phrases ("next week") give a question, not a date. |
| Priority | A non-default priority needs a priority word in the transcript; otherwise `medium`. |
| Scope (v2) | The deadline phrase and the name must be in the same part of the message as the task title (parts are split at sentence ends and at member-name mentions). |

## 2. Success criteria (fixed before testing)

| ID | Criterion | Threshold |
|---|---|---|
| P1 | Invented assignees, deadlines and tasks that pass the layer, over all injected errors in the 10-command set | **0** |
| P2 | Correct parser values removed by the layer (false rejections) | **≤ 1** (≥ 95 % kept) |
| P3 | Date normaliser unit cases (kk, ru, en, mixed; relative, weekday, absolute, vague, past) | **≥ 30 cases, 100 % pass** |
| P4 | Field F1 for assignee and deadline after the layer vs the rule baseline (A1, Section 4) on the same transcripts | **not lower** than the baseline |
| P5 | Time to validate all 10 commands on a laptop CPU | **< 1 s** (the drafts budget is 20 s, NFR-01) |

## 3. Setup and data

* Python 3.11, standard library only; `pytest` for the tests. No network, no GPU, no model weights.
* `data/commands.json`: 10 transcripts written from the supervisor's seven scenarios (20 Oct 2026) and the
  A1 core demo: 4 ru, 2 kk, 2 en, 2 mixed; one non-task; one non-member; one ambiguous name; one vague date.
  Fixed reference time **Tue 22 Dec 2026 10:00, Asia/Almaty**. Gold tasks were written before any code ran.
* Each command has a **candidate parser output**: what an LLM could return, written by hand, with labelled
  injected errors (invented person, non-member, deadline not said, wrong computed date, invented task,
  ambiguous name resolved at random, invented priority, deadline or name moved to the wrong task).
  **Limitation:** these are not real LLM outputs. No local LLM was installed on the test machine; BE-12 will
  feed real outputs through the same `validate()` call.
* Baseline: `never_invent/baseline.py`, the rule-based extractor from A1 Section 4 (exact member names,
  fixed list of date phrases, keyword priorities).

## 4. Reproduce

```bash
cd poc
python3 -m venv .venv && .venv/bin/pip install pytest
.venv/bin/python -m pytest -q                 # unit + criteria tests
.venv/bin/python eval_poc.py                  # prints the results table, writes results/poc_results.json
.venv/bin/python eval_poc.py --no-scope       # v1 of the layer (without the scope rule), for comparison
```

## 5. Results

Runs of 22 Dec 2026, Python 3.11.3, Apple M1 (arm64), standard library only. Raw output: `results/`.

| | Rule baseline | Parser output, not validated | Validator v1 (no scope rule) | Validator v2 |
|---|---|---|---|---|
| Injected errors caught | — | — | 9 / 11 | **11 / 11** |
| Invented assignee / deadline / task on the board | 1 / 0 / 0 | 5 / 5 / 2 | 1 / 1 / 0 | **0 / 0 / 0** |
| Field F1 assignee | 0.800 | 0.769 | 0.909 | **0.952** |
| Field F1 deadline | 0.957 | 0.692 | 0.917 | **0.957** |
| Field F1 priority | 1.000 | 0.867 | 1.000 | 1.000 |
| Correct values removed | — | — | 0 | **0** |
| Clarification asked where expected | — | — | 4 / 4 | 4 / 4 |
| Time for 10 commands | — | — | 27.5 ms | 27.2 ms |

`pytest`: 98 passed (49 date cases, 25 name cases, 13 validator rules, the criteria test). P1–P5 pass for v2;
v1 failed P1 (E8, E9: a deadline or a name taken from the other task in the same message) and P4 (deadline F1),
which led to the scope rule.

**Limitations.** Ten hand-written transcripts and hand-written parser outputs; the injected errors, the
validator and the baseline were written by the same person with the set visible, so these numbers show that the
rules work as designed, not how often a real LLM makes each error. The scope rule depends on sentence
punctuation and on names being said; raw STT text has no punctuation (punctuation restoration is out of scope).
The layer checks evidence, not intent: a non-task built from the user's own words passes (see
`test_known_limitation_a_non_task_with_matching_words_passes`). Next: the same `validate()` call on real BE-12
outputs and on the FE-15 recordings (≥ 30 by 15 Jan).
