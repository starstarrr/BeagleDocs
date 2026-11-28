"""Unit tests for papertrail.temporal.

Covers every concrete example from requirements.md plus span-invariant checks.
"""

from __future__ import annotations

from datetime import date, timedelta

import pytest

from papertrail.temporal import (
    deadline_strength,
    find_dates,
    from_day,
    to_day,
)

ANCHOR = date(2027, 1, 15)


# ---------------------------------------------------------------------------
# to_day / from_day  (Requirement 3)
# ---------------------------------------------------------------------------


def test_to_day_epoch() -> None:
    assert to_day(date(1970, 1, 1)) == 0


def test_to_day_one() -> None:
    assert to_day(date(1970, 1, 2)) == 1


def test_from_day_epoch() -> None:
    assert from_day(0) == date(1970, 1, 1)


def test_round_trip_known() -> None:
    d = date(2025, 6, 15)
    assert from_day(to_day(d)) == d


def test_negative_day() -> None:
    assert to_day(date(1969, 12, 31)) == -1
    assert from_day(-1) == date(1969, 12, 31)


# ---------------------------------------------------------------------------
# Absolute date formats  (Requirement 1.2)
# ---------------------------------------------------------------------------


def test_march_1_2027() -> None:
    results = find_dates("Applications due March 1, 2027.", ANCHOR)
    assert any(m.value == date(2027, 3, 1) and m.kind == "absolute" and m.confidence == 0.95 for m in results)


def test_mar_1_2027_no_comma() -> None:
    results = find_dates("Mar 1 2027", ANCHOR)
    assert results[0].value == date(2027, 3, 1)


def test_1_march_2027() -> None:
    results = find_dates("1 March 2027", ANCHOR)
    assert results[0].value == date(2027, 3, 1)


def test_march_1st_no_year() -> None:
    # anchor 2027-01-15 → next March 1 is 2027-03-01
    results = find_dates("March 1st", ANCHOR)
    assert results[0].value == date(2027, 3, 1)
    assert results[0].kind == "absolute"
    assert results[0].confidence == 0.8


def test_sept_30_no_year() -> None:
    results = find_dates("Sept. 30", ANCHOR)
    assert results[0].value == date(2027, 9, 30)


def test_december_4_time_suffix() -> None:
    results = find_dates("December 4 at 2:00 PM PT", ANCHOR)
    assert results[0].value == date(2027, 12, 4)
    assert results[0].text == "December 4 at 2:00 PM PT"


def test_iso() -> None:
    results = find_dates("2027-03-01", ANCHOR)
    assert results[0].value == date(2027, 3, 1)
    assert results[0].confidence == 0.95


def test_slash_full_year() -> None:
    results = find_dates("03/01/2027", ANCHOR)
    assert results[0].value == date(2027, 3, 1)


def test_slash_short_year() -> None:
    results = find_dates("3/1/27", ANCHOR)
    assert results[0].value == date(2027, 3, 1)


def test_slash_day_first_when_first_field_gt_12() -> None:
    results = find_dates("15/06/2027", ANCHOR)
    assert results[0].value == date(2027, 6, 15)


def test_month_year_only() -> None:
    results = find_dates("March 2027", ANCHOR)
    assert results[0].value == date(2027, 3, 1)
    assert results[0].kind == "month"
    assert results[0].confidence == 0.6


# ---------------------------------------------------------------------------
# Invalid / excluded patterns  (Requirement 1.6, 1.7)
# ---------------------------------------------------------------------------


def test_invalid_date_february_30_skipped() -> None:
    results = find_dates("February 30, 2027", ANCHOR)
    # The invalid date must not appear; a "month" match for "February 2027" may appear.
    assert all(m.value != date(2027, 2, 30) for m in results)
    assert not any(
        m.kind == "absolute" and m.value is not None and m.value.month == 2 and m.value.day == 30
        for m in results
    )


def test_bare_year_not_matched() -> None:
    results = find_dates("In the year 2027 things changed.", ANCHOR)
    assert not any(m.text.strip() == "2027" for m in results)


def test_money_not_matched() -> None:
    assert find_dates("Pay $1,500 now.", ANCHOR) == []


def test_version_not_matched() -> None:
    assert find_dates("Version 1.2.3 released.", ANCHOR) == []


def test_time_alone_not_matched() -> None:
    # A bare time like "2:00 PM" should not produce a date mention.
    results = find_dates("Meeting at 2:00 PM.", ANCHOR)
    assert results == []


# ---------------------------------------------------------------------------
# Year-resolution window  (Requirement 1.3)
# ---------------------------------------------------------------------------


def test_no_year_within_window() -> None:
    # anchor=2027-01-15; window_start=2026-12-16; "January 1" is 2027-01-01 ≥ window_start
    results = find_dates("January 1", date(2027, 1, 15))
    assert results[0].value == date(2027, 1, 1)


def test_no_year_rolls_to_next_year() -> None:
    # anchor=2027-06-01; window_start=2027-05-02; "March 1" is 2027-03-01 < window_start → 2028
    results = find_dates("March 1", date(2027, 6, 1))
    assert results[0].value == date(2028, 3, 1)


# ---------------------------------------------------------------------------
# Relative expressions  (Requirement 1.4, 1.5)
# ---------------------------------------------------------------------------


def test_within_30_days_of_receipt() -> None:
    results = find_dates("Submit within 30 days of receipt.", ANCHOR)
    assert any(m.value == ANCHOR + timedelta(days=30) and m.kind == "relative" for m in results)


def test_within_number_word_thirty() -> None:
    results = find_dates("within thirty (30) days of this letter", ANCHOR)
    assert results[0].value == ANCHOR + timedelta(days=30)


def test_in_7_days() -> None:
    results = find_dates("in 7 days", ANCHOR)
    assert results[0].value == ANCHOR + timedelta(days=7)
    assert results[0].kind == "relative"


def test_in_2_weeks() -> None:
    results = find_dates("in 2 weeks", ANCHOR)
    assert results[0].value == ANCHOR + timedelta(weeks=2)


def test_5_business_days() -> None:
    # anchor=2027-01-15 (Friday)
    # +1 Mon 18, +2 Tue 19, +3 Wed 20, +4 Thu 21, +5 Fri 22
    results = find_dates("within 5 business days of receipt", date(2027, 1, 15))
    assert results[0].value == date(2027, 1, 22)
    assert results[0].kind == "relative"


def test_today() -> None:
    results = find_dates("Submit today.", ANCHOR)
    assert results[0].value == ANCHOR


def test_tomorrow() -> None:
    results = find_dates("Submit tomorrow.", ANCHOR)
    assert results[0].value == ANCHOR + timedelta(days=1)


def test_next_monday() -> None:
    # anchor=2027-01-15 (Friday) → next Monday = 2027-01-18
    results = find_dates("Due next Monday.", date(2027, 1, 15))
    assert results[0].value == date(2027, 1, 18)


def test_next_weekday_same_weekday_advances_full_week() -> None:
    # anchor=2027-01-15 (Friday) → "next Friday" = 2027-01-22
    results = find_dates("next Friday", date(2027, 1, 15))
    assert results[0].value == date(2027, 1, 22)


def test_number_word_one() -> None:
    results = find_dates("in one day", ANCHOR)
    assert results[0].value == ANCHOR + timedelta(days=1)


# ---------------------------------------------------------------------------
# Span properties  (Requirement 1.1)
# ---------------------------------------------------------------------------


def test_spans_index_original_text() -> None:
    text = "Deadline is March 1, 2027 and also 2026-11-15."
    for m in find_dates(text, ANCHOR):
        assert text[m.start : m.end] == m.text


def test_no_overlapping_spans() -> None:
    text = "Applications due March 1, 2027. Submit within 30 days."
    results = find_dates(text, ANCHOR)
    for i, a in enumerate(results):
        for b in results[i + 1 :]:
            assert a.end <= b.start, f"overlap: {a} vs {b}"


def test_ordered_by_start() -> None:
    text = "First 2027-01-20 then March 15, 2027."
    starts = [m.start for m in find_dates(text, ANCHOR)]
    assert starts == sorted(starts)


def test_longest_match_wins_over_month_year() -> None:
    # "March 1, 2027" is longer than "March 2027"; the full date must win.
    results = find_dates("Due March 1, 2027.", ANCHOR)
    assert results[0].kind == "absolute"
    assert results[0].value == date(2027, 3, 1)
    # No separate "month" mention for "March 2027" should survive.
    assert all(m.kind != "month" for m in results)


# ---------------------------------------------------------------------------
# Ordinal suffixes and weekday prefix  (Requirement 1.2)
# ---------------------------------------------------------------------------


def test_ordinal_1st() -> None:
    assert find_dates("March 1st, 2027", ANCHOR)[0].value == date(2027, 3, 1)


def test_ordinal_2nd() -> None:
    assert find_dates("June 2nd, 2027", ANCHOR)[0].value == date(2027, 6, 2)


def test_ordinal_3rd() -> None:
    assert find_dates("July 3rd, 2027", ANCHOR)[0].value == date(2027, 7, 3)


def test_ordinal_4th() -> None:
    assert find_dates("April 4th, 2027", ANCHOR)[0].value == date(2027, 4, 4)


def test_weekday_prefix() -> None:
    assert find_dates("Friday, March 1, 2027", ANCHOR)[0].value == date(2027, 3, 1)


def test_case_insensitive() -> None:
    assert find_dates("MARCH 1, 2027", ANCHOR)[0].value == date(2027, 3, 1)


def test_lowercase() -> None:
    assert find_dates("march 1, 2027", ANCHOR)[0].value == date(2027, 3, 1)


# ---------------------------------------------------------------------------
# deadline_strength  (Requirement 2)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "sentence,expected",
    [
        ("The deadline is March 1.", 1.0),
        ("Payment due on March 1.", 1.0),
        ("Submit no later than March 1.", 1.0),
        ("Must be received by March 1.", 1.0),
        ("Applications close on March 1.", 1.0),
        ("Offer expires March 1.", 1.0),
        ("Last day to apply is March 1.", 1.0),
        ("Before March 1.", 1.0),
        ("Submit by March 1.", 0.5),
        ("Until March 1.", 0.5),
        ("On or before March 1.", 0.5),
        ("Starting March 1.", 0.5),
        ("The meeting is on March 1.", 0.0),
        ("", 0.0),
        ("by 11:59 tonight", 1.0),  # "11:59" is a strong cue
    ],
)
def test_deadline_strength(sentence: str, expected: float) -> None:
    assert deadline_strength(sentence) == expected


def test_timezone_suffix_does_not_eat_words() -> None:
    """Regression (found in review): the case-insensitive timezone suffix consumed 'Paci' of 'Pacific'."""
    text = "Submit by Monday, December 14, 2026 at 11:59 p.m. Pacific Time."
    (m,) = find_dates(text, date(2026, 11, 1))
    assert m.text.endswith("p.m.")
    assert find_dates("due December 4 at 2:00 PM PT.", date(2026, 11, 1))[0].text.endswith("PT")
