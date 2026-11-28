# Requirements: daily digest

## Introduction
A proactive summary the user can read each morning (and that a future scheduler can email): what is overdue,
what must be started today to stay feasible, what is due this week, and which conflicts need a decision. It is
computed from the existing `Plan` (papertrail.planner.service) with no model call, so it is free and deterministic.

## Requirement 1: Digest content
**User story:** As a student, I want one short message each morning telling me what to do today, so I never
discover a deadline too late.

1. WHEN `build_digest(plan, horizon_days=7)` is called THEN the system SHALL return a `Digest` with sections
   `overdue`, `start_today`, `due_this_week`, `conflicts`, each a list ordered by due date then title.
2. `overdue` SHALL contain open items whose `due_date` is before `plan.today`.
3. `start_today` SHALL contain open items whose `latest_start` is on or before `plan.today` and that are not
   overdue.
4. `due_this_week` SHALL contain open items due within `horizon_days` days after today that are in neither
   previous section.
5. `conflicts` SHALL contain `plan.conflicts` messages.
6. An item SHALL appear in at most one of the first three sections.
7. WHEN every section is empty THEN `Digest.is_empty` SHALL be true and `headline` SHALL say there is nothing urgent.

## Requirement 2: Rendering
1. `render_text(digest)` SHALL return plain text with a headline and one bullet per item:
   `- <title> — due <Mon D> (<source document>)`, sections omitted when empty.
2. `render_html(digest)` SHALL return an HTML fragment with every user-supplied string escaped
   (`html.escape`); it SHALL NOT contain `<script`.
3. The headline SHALL count overdue items and items to start today, e.g. "1 overdue, 2 to start today".

## Requirement 3: API
1. `GET /api/workspaces/{workspace_id}/digest` SHALL return JSON `{headline, sections: {...}, text, html}` for an
   authorized member, using the workspace's local "today", and 404 for non-members (existing dependency).

## Non-functional
- No database writes, no network calls, no model calls.
- mypy --strict clean. Unit tests with hand-built `Plan` objects; a Hypothesis property that every open item
  appears in at most one section and that HTML output never contains an unescaped `<` from titles.
