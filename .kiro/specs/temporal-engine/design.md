# Design: temporal engine

Module: `services/api/papertrail/temporal/` with `__init__.py` re-exporting `DateMention`, `find_dates`,
`deadline_strength`, `to_day`, `from_day`. Implementation in `parser.py`.

- `DateMention` is a frozen dataclass: `start: int, end: int, text: str, value: date | None, kind: Literal["absolute",
  "month", "relative"], confidence: float`.
- Approach: a list of compiled regexes (`re.IGNORECASE`), each with a resolver function. Collect all candidate
  matches, drop invalid dates, then resolve overlaps greedily by (longer span, earlier start).
- Month names: full, 3-letter and `Sept`, optional trailing `.`.
- Times (`at 2:00 PM PT`, `11:59 p.m.`) extend the span but do not change the date; timezone text is kept in `text`.
- Business days: skip Saturday/Sunday only (no holiday calendar in v1).
- No global state; `anchor` is always passed in.

Tests: `services/api/tests/unit/test_temporal.py` (examples from requirements) and
`services/api/tests/property/test_temporal_properties.py` (Hypothesis properties).
