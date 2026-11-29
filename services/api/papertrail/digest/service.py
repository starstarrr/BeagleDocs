"""Daily digest service: build, render text, render HTML from a Plan."""

from __future__ import annotations

import html
from dataclasses import dataclass
from datetime import date, timedelta

from papertrail.i18n import ZH_DIGEST, conflict_message, digest_headline, zh_date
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


def _fmt_date(d: date | None, lang: str = "en") -> str:
    if lang == "zh":
        return zh_date(d)
    if d is None:
        return "no due date"
    return f"{_MONTH_ABBR[d.month]} {d.day}"


def _label(text: str, lang: str) -> str:
    return ZH_DIGEST.get(text, text) if lang == "zh" else text


def _bullet(it: DigestItem, lang: str = "en") -> str:
    source = f" ({it.document_name})" if it.document_name else ""
    return f"- {it.title} — {_label('due', lang)} {_fmt_date(it.due_date, lang)}{source}"


def render_text(digest: Digest, lang: str = "en") -> str:
    """Plain-text rendering of a Digest (section labels and dates in `lang`; titles stay as written)."""
    lines: list[str] = [digest_headline(digest.headline, lang)]

    if digest.overdue:
        lines.append("\n" + _label("Overdue", lang))
        lines.extend(_bullet(it, lang) for it in digest.overdue)

    if digest.start_today:
        lines.append("\n" + _label("Start today", lang))
        lines.extend(_bullet(it, lang) for it in digest.start_today)

    if digest.due_this_week:
        lines.append("\n" + _label("Due this week", lang))
        lines.extend(_bullet(it, lang) for it in digest.due_this_week)

    if digest.conflicts:
        lines.append("\n" + _label("Conflicts", lang))
        for c in digest.conflicts:
            lines.append(f"- {conflict_message(c.message, lang)}")

    return "\n".join(lines)


def _html_bullet(it: DigestItem, lang: str = "en") -> str:
    title = html.escape(it.title)
    due = html.escape(_fmt_date(it.due_date, lang))
    source = f" ({html.escape(it.document_name)})" if it.document_name else ""
    return f"<li>{title} — {_label('due', lang)} {due}{source}</li>"


def render_html(digest: Digest, lang: str = "en") -> str:
    """HTML fragment rendering of a Digest. All user strings are html.escape'd."""
    parts: list[str] = []
    parts.append(f"<p><strong>{html.escape(digest_headline(digest.headline, lang))}</strong></p>")

    for key, items in (
        ("Overdue", digest.overdue),
        ("Start today", digest.start_today),
        ("Due this week", digest.due_this_week),
    ):
        if items:
            parts.append(f"<h3>{_label(key, lang)}</h3><ul>")
            parts.extend(_html_bullet(it, lang) for it in items)
            parts.append("</ul>")

    if digest.conflicts:
        parts.append(f"<h3>{_label('Conflicts', lang)}</h3><ul>")
        for c in digest.conflicts:
            parts.append(f"<li>{html.escape(conflict_message(c.message, lang))}</li>")
        parts.append("</ul>")

    return "\n".join(parts)
