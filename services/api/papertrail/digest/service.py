"""Daily digest service: build, render text, render HTML from a Plan."""

from __future__ import annotations

import html
from dataclasses import dataclass
from datetime import date, timedelta

from papertrail.planner.service import ConflictView, Plan, PlannedItem

# ---------------------------------------------------------------------------
# Data model
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class DigestItem:
    id: str
    title: str
    due_date: date | None
    latest_start: date | None
    document_name: str | None
    risk: str


@dataclass(frozen=True)
class Digest:
    today: date
    overdue: list[DigestItem]
    start_today: list[DigestItem]
    due_this_week: list[DigestItem]
    conflicts: list[ConflictView]
    headline: str

    @property
    def is_empty(self) -> bool:
        return not self.overdue and not self.start_today and not self.due_this_week and not self.conflicts


# ---------------------------------------------------------------------------
# Builder
# ---------------------------------------------------------------------------

_SORT_KEY = lambda it: (it.due_date is None, it.due_date or date.max, it.title)  # noqa: E731


def _to_item(it: PlannedItem) -> DigestItem:
    return DigestItem(
        id=str(it.id),
        title=it.title,
        due_date=it.due_date,
        latest_start=it.latest_start,
        document_name=it.document_name,
        risk=it.risk,
    )


def _open(it: PlannedItem) -> bool:
    return it.status == "open"


def build_digest(plan: Plan, horizon_days: int = 7) -> Digest:
    """Classify open PlannedItems into digest sections and build a Digest."""
    horizon = plan.today + timedelta(days=horizon_days)

    overdue: list[DigestItem] = []
    start_today: list[DigestItem] = []
    due_this_week: list[DigestItem] = []

    for it in plan.items:
        if not _open(it):
            continue
        # Section 1: overdue (due_date < today)
        if it.due_date is not None and it.due_date < plan.today:
            overdue.append(_to_item(it))
            continue
        # Section 2: must start today (latest_start <= today, not already overdue)
        if it.latest_start is not None and it.latest_start <= plan.today:
            start_today.append(_to_item(it))
            continue
        # Section 3: due within horizon (not in previous sections)
        if it.due_date is not None and it.due_date <= horizon:
            due_this_week.append(_to_item(it))

    overdue.sort(key=_SORT_KEY)
    start_today.sort(key=_SORT_KEY)
    due_this_week.sort(key=_SORT_KEY)

    headline = _make_headline(overdue, start_today)

    return Digest(
        today=plan.today,
        overdue=overdue,
        start_today=start_today,
        due_this_week=due_this_week,
        conflicts=list(plan.conflicts),
        headline=headline,
    )


def _make_headline(overdue: list[DigestItem], start_today: list[DigestItem]) -> str:
    if not overdue and not start_today:
        return "Nothing urgent today."
    parts: list[str] = []
    if overdue:
        n = len(overdue)
        parts.append(f"{n} overdue")
    if start_today:
        n = len(start_today)
        parts.append(f"{n} to start today")
    return ", ".join(parts) + "."


# ---------------------------------------------------------------------------
# Renderers
# ---------------------------------------------------------------------------

_MONTH_ABBR = {
    1: "Jan",
    2: "Feb",
    3: "Mar",
    4: "Apr",
    5: "May",
    6: "Jun",
    7: "Jul",
    8: "Aug",
    9: "Sep",
    10: "Oct",
    11: "Nov",
    12: "Dec",
}


def _fmt_date(d: date | None) -> str:
    if d is None:
        return "no due date"
    return f"{_MONTH_ABBR[d.month]} {d.day}"


def _bullet(it: DigestItem) -> str:
    source = f" ({it.document_name})" if it.document_name else ""
    return f"- {it.title} — due {_fmt_date(it.due_date)}{source}"


def render_text(digest: Digest) -> str:
    """Plain-text rendering of a Digest."""
    lines: list[str] = [digest.headline]

    if digest.overdue:
        lines.append("\nOverdue")
        lines.extend(_bullet(it) for it in digest.overdue)

    if digest.start_today:
        lines.append("\nStart today")
        lines.extend(_bullet(it) for it in digest.start_today)

    if digest.due_this_week:
        lines.append("\nDue this week")
        lines.extend(_bullet(it) for it in digest.due_this_week)

    if digest.conflicts:
        lines.append("\nConflicts")
        for c in digest.conflicts:
            lines.append(f"- {c.message}")

    return "\n".join(lines)


def _html_bullet(it: DigestItem) -> str:
    title = html.escape(it.title)
    due = html.escape(_fmt_date(it.due_date))
    source = f" ({html.escape(it.document_name)})" if it.document_name else ""
    return f"<li>{title} — due {due}{source}</li>"


def render_html(digest: Digest) -> str:
    """HTML fragment rendering of a Digest. All user strings are html.escape'd."""
    parts: list[str] = []
    parts.append(f"<p><strong>{html.escape(digest.headline)}</strong></p>")

    if digest.overdue:
        parts.append("<h3>Overdue</h3><ul>")
        parts.extend(_html_bullet(it) for it in digest.overdue)
        parts.append("</ul>")

    if digest.start_today:
        parts.append("<h3>Start today</h3><ul>")
        parts.extend(_html_bullet(it) for it in digest.start_today)
        parts.append("</ul>")

    if digest.due_this_week:
        parts.append("<h3>Due this week</h3><ul>")
        parts.extend(_html_bullet(it) for it in digest.due_this_week)
        parts.append("</ul>")

    if digest.conflicts:
        parts.append("<h3>Conflicts</h3><ul>")
        for c in digest.conflicts:
            parts.append(f"<li>{html.escape(c.message)}</li>")
        parts.append("</ul>")

    return "\n".join(parts)
