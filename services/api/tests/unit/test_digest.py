"""Unit tests for papertrail.digest: build_digest, render_text, render_html."""

from __future__ import annotations

import html
import uuid
from datetime import date

from hypothesis import given, settings
from hypothesis import strategies as st

from papertrail.digest.service import (
    build_digest,
    render_html,
    render_text,
)
from papertrail.planner.service import ConflictView, Plan, PlannedItem

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

TODAY = date(2026, 11, 20)


def _item(
    *,
    title: str = "Test obligation",
    due_date: date | None = None,
    latest_start: date | None = None,
    status: str = "open",
    document_name: str | None = None,
    risk: str = "none",
) -> PlannedItem:
    return PlannedItem(
        id=uuid.uuid4(),
        title=title,
        kind="deadline",
        due_date=due_date,
        duration_days=1,
        status=status,
        document_id=None,
        document_name=document_name,
        evidence_quote="",
        confidence=1.0,
        latest_start=latest_start,
        slack_days=None,
        risk=risk,
    )


def _plan(items: list[PlannedItem], conflicts: list[ConflictView] | None = None) -> Plan:
    return Plan(
        today=TODAY,
        items=items,
        conflicts=conflicts or [],
        critical_path=[],
        cycles=[],
        engine="python",
    )


def _conflict(message: str = "Some conflict.") -> ConflictView:
    return ConflictView(
        kind="overload",
        message=message,
        obligation_ids=[],
        day=TODAY,
        severity="medium",
    )


# ---------------------------------------------------------------------------
# Req 1: Digest content
# ---------------------------------------------------------------------------


class TestBuildDigest:
    def test_overdue_item_before_today(self) -> None:
        """Req 1.2: overdue contains items whose due_date < today."""
        it = _item(due_date=date(2026, 11, 19))
        digest = build_digest(_plan([it]))
        assert len(digest.overdue) == 1
        assert digest.overdue[0].title == it.title

    def test_start_today_latest_start_on_today(self) -> None:
        """Req 1.3: start_today contains items whose latest_start <= today and not overdue."""
        it = _item(due_date=date(2026, 11, 25), latest_start=TODAY)
        digest = build_digest(_plan([it]))
        assert len(digest.start_today) == 1
        assert len(digest.overdue) == 0

    def test_start_today_latest_start_before_today(self) -> None:
        """Req 1.3: latest_start in the past also goes to start_today (not overdue, since due_date >= today)."""
        it = _item(due_date=date(2026, 11, 25), latest_start=date(2026, 11, 18))
        digest = build_digest(_plan([it]))
        assert len(digest.start_today) == 1

    def test_due_this_week_within_horizon(self) -> None:
        """Req 1.4: due_this_week contains items due within horizon_days after today."""
        it = _item(due_date=TODAY + __import__("datetime").timedelta(days=5))
        digest = build_digest(_plan([it]))
        assert len(digest.due_this_week) == 1
        assert len(digest.overdue) == 0
        assert len(digest.start_today) == 0

    def test_due_this_week_excludes_items_beyond_horizon(self) -> None:
        """Items due after horizon do not appear in any section."""
        it = _item(due_date=TODAY + __import__("datetime").timedelta(days=10))
        digest = build_digest(_plan([it]), horizon_days=7)
        assert len(digest.due_this_week) == 0

    def test_due_this_week_includes_exactly_horizon_boundary(self) -> None:
        """Item due exactly on today + horizon_days is included."""
        from datetime import timedelta

        it = _item(due_date=TODAY + timedelta(days=7))
        digest = build_digest(_plan([it]), horizon_days=7)
        assert len(digest.due_this_week) == 1

    def test_conflicts_included(self) -> None:
        """Req 1.5: conflicts section equals plan.conflicts."""
        conflicts = [_conflict("Chain impossible."), _conflict("Overloaded week.")]
        digest = build_digest(_plan([], conflicts))
        assert len(digest.conflicts) == 2

    def test_item_in_at_most_one_section(self) -> None:
        """Req 1.6: an item appears in at most one of overdue / start_today / due_this_week."""
        # Overdue item should NOT also appear in start_today even if latest_start <= today
        it = _item(due_date=date(2026, 11, 19), latest_start=date(2026, 11, 18))
        digest = build_digest(_plan([it]))
        assert len(digest.overdue) == 1
        assert len(digest.start_today) == 0
        assert len(digest.due_this_week) == 0

    def test_done_items_excluded(self) -> None:
        """Only open items appear in sections."""
        done = _item(due_date=date(2026, 11, 19), status="done")
        dismissed = _item(due_date=date(2026, 11, 19), status="dismissed")
        digest = build_digest(_plan([done, dismissed]))
        assert len(digest.overdue) == 0

    def test_is_empty_when_all_sections_empty(self) -> None:
        """Req 1.7: is_empty is True and headline says nothing urgent."""
        digest = build_digest(_plan([]))
        assert digest.is_empty
        assert "nothing" in digest.headline.lower() or "urgent" in digest.headline.lower()

    def test_is_empty_false_when_items_present(self) -> None:
        it = _item(due_date=date(2026, 11, 19))
        digest = build_digest(_plan([it]))
        assert not digest.is_empty

    def test_sections_sorted_by_due_date_then_title(self) -> None:
        """Items within each section are sorted by due_date then title."""
        from datetime import timedelta

        a = _item(title="Zebra", due_date=TODAY - timedelta(days=1))
        b = _item(title="Alpha", due_date=TODAY - timedelta(days=1))
        c = _item(title="Middle", due_date=TODAY - timedelta(days=2))
        digest = build_digest(_plan([a, b, c]))
        # Earliest due date first; within same date, alphabetical
        assert digest.overdue[0].title == "Middle"
        assert digest.overdue[1].title == "Alpha"
        assert digest.overdue[2].title == "Zebra"

    def test_no_due_date_item_no_latest_start_not_placed(self) -> None:
        """Open item with no due_date and no latest_start never enters a section."""
        it = _item()
        digest = build_digest(_plan([it]))
        assert len(digest.overdue) == 0
        assert len(digest.start_today) == 0
        assert len(digest.due_this_week) == 0


# ---------------------------------------------------------------------------
# Req 2: render_text
# ---------------------------------------------------------------------------


class TestRenderText:
    def test_headline_present(self) -> None:
        """Req 2.3: headline is first line of text output."""
        it = _item(due_date=date(2026, 11, 19))
        digest = build_digest(_plan([it]))
        text = render_text(digest)
        assert text.startswith(digest.headline)

    def test_bullet_format(self) -> None:
        """Req 2.1: bullet is '- <title> — due <Mon D> (<source document>)'."""
        it = _item(title="Submit OSAP", due_date=date(2026, 11, 25), document_name="guide.pdf")
        digest = build_digest(_plan([it]))
        text = render_text(digest)
        assert "- Submit OSAP — due Nov 25 (guide.pdf)" in text

    def test_bullet_no_document(self) -> None:
        it = _item(title="Some task", due_date=date(2026, 11, 25))
        digest = build_digest(_plan([it]))
        text = render_text(digest)
        assert "- Some task — due Nov 25" in text
        assert "(" not in text.split("due Nov 25")[1].split("\n")[0]

    def test_empty_sections_omitted(self) -> None:
        """Req 2.1: sections not present when empty."""
        it = _item(due_date=date(2026, 11, 19))
        digest = build_digest(_plan([it]))
        text = render_text(digest)
        assert "Start today" not in text
        assert "Due this week" not in text

    def test_all_sections_present_when_populated(self) -> None:
        from datetime import timedelta

        overdue_item = _item(title="Overdue", due_date=TODAY - timedelta(days=1))
        start_item = _item(title="Start", due_date=TODAY + timedelta(days=10), latest_start=TODAY)
        week_item = _item(title="Week", due_date=TODAY + timedelta(days=5))
        conflict = _conflict("A conflict message.")
        digest = build_digest(_plan([overdue_item, start_item, week_item], [conflict]))
        text = render_text(digest)
        assert "Overdue" in text
        assert "Start today" in text
        assert "Due this week" in text
        assert "Conflicts" in text
        assert "A conflict message." in text

    def test_headline_counts_overdue_and_start_today(self) -> None:
        """Req 2.3: headline counts overdue items and items to start today."""
        from datetime import timedelta

        overdue_item = _item(due_date=TODAY - timedelta(days=1))
        start_item1 = _item(due_date=TODAY + timedelta(days=10), latest_start=TODAY)
        start_item2 = _item(due_date=TODAY + timedelta(days=10), latest_start=TODAY - timedelta(days=1))
        digest = build_digest(_plan([overdue_item, start_item1, start_item2]))
        assert "1 overdue" in digest.headline
        assert "2 to start today" in digest.headline

    def test_no_due_date_renders_as_no_due_date(self) -> None:
        """Items with no due_date render gracefully."""
        it = _item(latest_start=TODAY)
        digest = build_digest(_plan([it]))
        text = render_text(digest)
        assert "no due date" in text


# ---------------------------------------------------------------------------
# Req 2: render_html
# ---------------------------------------------------------------------------


class TestRenderHtml:
    def test_no_script_tag(self) -> None:
        """Req 2.2: HTML output must not contain <script."""
        it = _item(title="<script>alert(1)</script>", due_date=date(2026, 11, 19))
        digest = build_digest(_plan([it]))
        output = render_html(digest)
        assert "<script" not in output

    def test_title_is_escaped(self) -> None:
        """Req 2.2: user-supplied strings are html.escaped."""
        it = _item(title='<b>Bold & "quoted"</b>', due_date=date(2026, 11, 19))
        digest = build_digest(_plan([it]))
        output = render_html(digest)
        assert "&lt;b&gt;" in output
        assert "&amp;" in output
        assert "&quot;" in output

    def test_conflict_message_is_escaped(self) -> None:
        conflict = _conflict("<img src=x onerror=alert(1)>")
        digest = build_digest(_plan([], [conflict]))
        output = render_html(digest)
        assert "<img" not in output
        assert "&lt;img" in output

    def test_document_name_is_escaped(self) -> None:
        it = _item(due_date=date(2026, 11, 19), document_name='<evil attr="x">')
        digest = build_digest(_plan([it]))
        output = render_html(digest)
        assert "<evil" not in output

    def test_headline_in_output(self) -> None:
        digest = build_digest(_plan([]))
        output = render_html(digest)
        assert digest.headline in output or html_escape_round_trip(digest.headline) in output


def html_escape_round_trip(s: str) -> str:
    import html

    return html.escape(s)


# ---------------------------------------------------------------------------
# Hypothesis properties
# ---------------------------------------------------------------------------


def _st_planned_item(today: date) -> st.SearchStrategy[PlannedItem]:
    from datetime import timedelta

    return st.fixed_dictionaries(
        {
            "title": st.text(alphabet=st.characters(blacklist_categories=["Cs"]), min_size=1, max_size=80),
            "due_offset": st.integers(-10, 20),
            "latest_start_offset": st.one_of(st.none(), st.integers(-5, 10)),
            "status": st.sampled_from(["open", "done", "dismissed"]),
            "document_name": st.one_of(st.none(), st.text(min_size=1, max_size=40)),
        }
    ).map(
        lambda d: PlannedItem(
            id=uuid.uuid4(),
            title=d["title"],
            kind="deadline",
            due_date=today + timedelta(days=d["due_offset"]),
            duration_days=1,
            status=d["status"],
            document_id=None,
            document_name=d["document_name"],
            evidence_quote="",
            confidence=1.0,
            latest_start=(
                today + timedelta(days=d["latest_start_offset"])
                if d["latest_start_offset"] is not None
                else None
            ),
            slack_days=None,
            risk="none",
        )
    )


@given(st.lists(_st_planned_item(TODAY), min_size=0, max_size=20))
@settings(max_examples=200)
def test_hypothesis_each_open_item_in_at_most_one_section(items: list[PlannedItem]) -> None:
    """Every open item appears in at most one section of overdue / start_today / due_this_week."""
    plan = _plan(items)
    digest = build_digest(plan)

    seen: set[str] = set()
    for section in (digest.overdue, digest.start_today, digest.due_this_week):
        for it in section:
            assert it.id not in seen, f"Item {it.title!r} appeared in multiple sections"
            seen.add(it.id)


@given(
    st.lists(
        st.fixed_dictionaries(
            {
                "title": st.text(
                    alphabet=st.characters(blacklist_categories=["Cs"]), min_size=1, max_size=80
                ),
            }
        ).map(lambda d: _item(title=d["title"], due_date=date(2026, 11, 19))),
        min_size=0,
        max_size=10,
    ),
    st.lists(
        st.text(alphabet=st.characters(blacklist_categories=["Cs"]), min_size=1, max_size=80).map(_conflict),
        min_size=0,
        max_size=5,
    ),
)
@settings(max_examples=200)
def test_hypothesis_html_no_unescaped_lt_from_titles(
    items: list[PlannedItem], conflicts: list[ConflictView]
) -> None:
    """HTML output never contains a raw '<' that came from user-supplied title or conflict text."""
    plan = _plan(items, conflicts)
    digest = build_digest(plan)
    output = render_html(digest)

    # Collect every title and conflict message fed in
    user_strings = [it.title for it in items] + [c.message for c in conflicts]

    # Strip the fixed markup the renderer itself emits; whatever '<' remains must have come from user text.
    import re

    text_only = re.sub(r"</?(?:p|strong|h3|ul|li|span|em|br)\b[^>]*>", "", output)
    assert "<" not in text_only, f"Unescaped '<' from user input in HTML: {output!r}"
    for s in user_strings:
        if "<" in s:
            assert html.escape(s) in output
