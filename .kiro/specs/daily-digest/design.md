# Design: daily digest

- New module `services/api/papertrail/digest/__init__.py` + `digest/service.py` exporting `Digest`, `DigestItem`,
  `build_digest`, `render_text`, `render_html`.
- `DigestItem`: frozen dataclass with `id, title, due_date: date | None, latest_start: date | None,
  document_name: str | None, risk: str`.
- Uses `papertrail.planner.service.Plan` / `PlannedItem` as input (read them; do not modify the planner).
- Route: add `GET /digest` to `services/api/papertrail/api/obligations.py` next to `/plan`, reusing `build_plan`
  and `local_today`; do not change other routes.
- Tests: `services/api/tests/unit/test_digest.py` (pure functions with constructed PlannedItem/Plan objects).
