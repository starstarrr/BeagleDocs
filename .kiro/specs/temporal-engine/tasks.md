# Tasks: temporal engine

- [x] 1. Create `papertrail/temporal/__init__.py` and `parser.py` with `DateMention`, `to_day`, `from_day` _(Req 3)_
- [x] 2. Absolute date patterns: month-name forms, ISO, slash forms, month-year _(Req 1.2, 1.3, 1.6, 1.7)_
- [x] 3. Relative patterns: within/in N units, business days, today/tomorrow/next weekday, number words _(Req 1.4, 1.5)_
- [x] 4. Overlap resolution and ordering _(Req 1.1)_
- [x] 5. `deadline_strength` _(Req 2)_
- [x] 6. Unit tests for every example in the requirements _(all)_
- [x] 7. Hypothesis property tests listed under Non-functional
- [x] 8. `uv run pytest services/api/tests -k temporal` and `uv run mypy services/api/papertrail/temporal` pass
