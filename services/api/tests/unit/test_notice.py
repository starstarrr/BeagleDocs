"""Notice periods: the deadline is the last day notice can be given, not the renewal or end date."""

from __future__ import annotations

from datetime import date

import pytest

from papertrail.extraction.rules import extract, notice_days
from papertrail.extraction.service import _resolve_due

TODAY = date(2026, 11, 28)


@pytest.mark.parametrize(
    ("text", "due", "title"),
    [
        (
            "Your subscription automatically renews on March 31, 2027. "
            "To cancel, you must notify us at least 30 days before the renewal date.",
            date(2027, 3, 1),
            "cancel before it renews",
        ),
        (
            "Your tenancy ends on August 31, 2027. You must give one month's written notice before your tenancy ends.",
            date(2027, 7, 31),
            "end the tenancy",
        ),
        (
            "Either party may terminate this agreement by giving 60 days written notice prior to the end of the "
            "term on June 30, 2027.",
            date(2027, 5, 1),
            "terminate the agreement",
        ),
    ],
)
def test_notice_period_moves_the_deadline_earlier(text: str, due: date, title: str) -> None:
    items = [i for i in extract(text, TODAY).items if i.notice_days]
    assert len(items) == 1 and _resolve_due(items[0], TODAY) == due and title in items[0].title


def test_months_are_calendar_months_and_plain_dates_are_untouched() -> None:
    assert (
        notice_days("Give two months' notice before your lease ends.", date(2027, 3, 31)) == 59
    )  # Jan 31 -> Mar 31
    assert notice_days("Give 10 business days notice before you cancel.", None) == 14
    assert notice_days("Please pay your balance by December 12, 2026.", date(2026, 12, 12)) == 0
    item = extract("Please pay your balance of $54.20 by December 12, 2026.", TODAY).items[0]
    assert item.notice_days == 0 and _resolve_due(item, TODAY) == date(2026, 12, 12)
