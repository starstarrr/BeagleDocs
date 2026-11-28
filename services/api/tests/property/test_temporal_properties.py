"""Hypothesis property tests for papertrail.temporal.

Properties from requirements Non-functional section:
  1. round-trip to_day / from_day
  2. any date formatted as "%B %d, %Y", "%Y-%m-%d", "%d %B %Y" is found with
     exactly that value when embedded in random surrounding text
  3. spans index the original text exactly (text[m.start:m.end] == m.text)
  4. results never overlap
"""

from __future__ import annotations

from datetime import date, timedelta

from hypothesis import given, settings
from hypothesis import strategies as st

from papertrail.temporal import find_dates, from_day, to_day

# ---------------------------------------------------------------------------
# Shared strategies
# ---------------------------------------------------------------------------

# Dates wide enough to exercise year transitions, but bounded so strftime works.
_dates = st.dates(min_value=date(1800, 1, 1), max_value=date(2200, 12, 31))

# Noise that cannot be mistaken for a date: only plain Latin letters and spaces,
# no digits, slashes, hyphens, or month names.
_MONTH_NAMES = {
    "january",
    "february",
    "march",
    "april",
    "may",
    "june",
    "july",
    "august",
    "september",
    "october",
    "november",
    "december",
    "jan",
    "feb",
    "mar",
    "apr",
    "jun",
    "jul",
    "aug",
    "sep",
    "sept",
    "oct",
    "nov",
    "dec",
}

_noise = (
    st.text(
        alphabet="bcdfghjkpqrsuvwxyz BCDFGHJKPQRSUVWXYZ!?,;:",
        min_size=1,
        max_size=40,
    )
    .filter(lambda s: s.strip() != "")
    .filter(lambda s: s.strip().lower() not in _MONTH_NAMES)
    .filter(lambda s: not any(w.lower() in _MONTH_NAMES for w in s.split()))
)

# ---------------------------------------------------------------------------
# Property 1 — to_day / from_day round-trips
# ---------------------------------------------------------------------------


@given(_dates)
def test_roundtrip_to_day(d: date) -> None:
    """from_day(to_day(d)) == d for every date."""
    assert from_day(to_day(d)) == d


@given(st.integers(min_value=-200_000, max_value=200_000))
def test_roundtrip_from_day(n: int) -> None:
    """to_day(from_day(n)) == n for every integer."""
    assert to_day(from_day(n)) == n


@given(_dates, _dates)
def test_to_day_monotone(d1: date, d2: date) -> None:
    """to_day preserves chronological order."""
    if d1 < d2:
        assert to_day(d1) < to_day(d2)
    elif d1 == d2:
        assert to_day(d1) == to_day(d2)
    else:
        assert to_day(d1) > to_day(d2)


# ---------------------------------------------------------------------------
# Property 2 — formatted dates are found with the correct value
# ---------------------------------------------------------------------------


@given(_dates, _noise, _noise)
@settings(max_examples=300)
def test_find_dates_mdy_full_format(d: date, prefix: str, suffix: str) -> None:
    """%B %d, %Y format: found with the right value and span."""
    formatted = d.strftime("%B %d, %Y")
    text = prefix + " " + formatted + " " + suffix
    # Anchor well before so year inference cannot interfere.
    anchor = d - timedelta(days=90)
    results = find_dates(text, anchor)
    matching = [m for m in results if m.value == d]
    assert len(matching) >= 1, f"Did not find {d} in {text!r}"
    for m in matching:
        assert text[m.start : m.end] == m.text


@given(_dates, _noise, _noise)
@settings(max_examples=300)
def test_find_dates_iso_format(d: date, prefix: str, suffix: str) -> None:
    """%Y-%m-%d format: found with the right value and span."""
    formatted = d.strftime("%Y-%m-%d")
    text = prefix + " " + formatted + " " + suffix
    anchor = d - timedelta(days=90)
    results = find_dates(text, anchor)
    matching = [m for m in results if m.value == d]
    assert len(matching) >= 1, f"Did not find {d} in {text!r}"
    for m in matching:
        assert text[m.start : m.end] == m.text


@given(_dates, _noise, _noise)
@settings(max_examples=300)
def test_find_dates_dmy_format(d: date, prefix: str, suffix: str) -> None:
    """%d %B %Y format: found with the right value and span."""
    formatted = d.strftime("%d %B %Y")
    text = prefix + " " + formatted + " " + suffix
    anchor = d - timedelta(days=90)
    results = find_dates(text, anchor)
    matching = [m for m in results if m.value == d]
    assert len(matching) >= 1, f"Did not find {d} in {text!r}"
    for m in matching:
        assert text[m.start : m.end] == m.text


# ---------------------------------------------------------------------------
# Property 3 — spans index original text exactly
# ---------------------------------------------------------------------------


@given(st.text(min_size=0, max_size=200), _dates)
def test_spans_index_text(text: str, anchor: date) -> None:
    """Every returned mention satisfies text[m.start:m.end] == m.text."""
    for m in find_dates(text, anchor):
        assert text[m.start : m.end] == m.text


# ---------------------------------------------------------------------------
# Property 4 — results never overlap
# ---------------------------------------------------------------------------


@given(st.text(min_size=0, max_size=200), _dates)
def test_no_overlaps(text: str, anchor: date) -> None:
    """No two returned mentions share any character position."""
    results = find_dates(text, anchor)
    for i, a in enumerate(results):
        for b in results[i + 1 :]:
            assert a.end <= b.start, f"overlap: {a!r} vs {b!r}"


# ---------------------------------------------------------------------------
# Property 5 — results ordered by start
# ---------------------------------------------------------------------------


@given(st.text(min_size=0, max_size=200), _dates)
def test_ordered_by_start(text: str, anchor: date) -> None:
    """Results are sorted by start position."""
    results = find_dates(text, anchor)
    starts = [m.start for m in results]
    assert starts == sorted(starts)
