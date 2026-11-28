"""Temporal engine: date extraction, deadline classification, day-number utilities.

All functions are pure and deterministic.  No network access.  No NLP dependency
beyond python-dateutil for calendar arithmetic (not used directly here, but it is
available for callers who need it).
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Literal

# ---------------------------------------------------------------------------
# Public data types
# ---------------------------------------------------------------------------

Kind = Literal["absolute", "month", "relative"]


@dataclass(frozen=True, slots=True)
class DateMention:
    """A resolved date expression found in a document.

    Attributes:
        start: Start index (inclusive) of the matched span in the source text.
        end: End index (exclusive) of the matched span in the source text.
        text: The raw substring ``source[start:end]``.
        value: Resolved calendar date, or ``None`` when resolution fails.
        kind: ``"absolute"`` for a pinned calendar date, ``"month"`` for a
            month-only expression (value = first day of that month),
            ``"relative"`` for anchor-relative offsets.
        confidence: Float in ``[0, 1]``; higher means more certain.
    """

    start: int
    end: int
    text: str
    value: date | None
    kind: Kind
    confidence: float


# ---------------------------------------------------------------------------
# Day-number utilities  (Requirement 3)
# ---------------------------------------------------------------------------

_EPOCH = date(1970, 1, 1)


def to_day(d: date) -> int:
    """Return the number of days since 1970-01-01 (epoch day).

    Args:
        d: Any :class:`datetime.date`.

    Returns:
        Integer day offset from the epoch; negative for dates before 1970.
    """
    return (d - _EPOCH).days


def from_day(n: int) -> date:
    """Inverse of :func:`to_day`.

    Args:
        n: Integer day offset from 1970-01-01.

    Returns:
        The corresponding :class:`datetime.date`.
    """
    return _EPOCH + timedelta(days=n)


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

# Month name → 1-12.  Supports full names, 3-letter abbreviations, and "Sept".
_MONTH_MAP: dict[str, int] = {
    "january": 1,
    "jan": 1,
    "february": 2,
    "feb": 2,
    "march": 3,
    "mar": 3,
    "april": 4,
    "apr": 4,
    "may": 5,
    "june": 6,
    "jun": 6,
    "july": 7,
    "jul": 7,
    "august": 8,
    "aug": 8,
    "september": 9,
    "sep": 9,
    "sept": 9,
    "october": 10,
    "oct": 10,
    "november": 11,
    "nov": 11,
    "december": 12,
    "dec": 12,
}

# English number words 1-30 (Requirement 1.4).
_WORD_TO_INT: dict[str, int] = {
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
    "eleven": 11,
    "twelve": 12,
    "thirteen": 13,
    "fourteen": 14,
    "fifteen": 15,
    "sixteen": 16,
    "seventeen": 17,
    "eighteen": 18,
    "nineteen": 19,
    "twenty": 20,
    "twenty-one": 21,
    "twenty-two": 22,
    "twenty-three": 23,
    "twenty-four": 24,
    "twenty-five": 25,
    "twenty-six": 26,
    "twenty-seven": 27,
    "twenty-eight": 28,
    "twenty-nine": 29,
    "thirty": 30,
}

# ---------------------------------------------------------------------------
# Regex building-blocks
# ---------------------------------------------------------------------------

# Month names: full names first (longest match), then 3-letter + "Sept", optional ".".
_MONTH_PAT = (
    r"(?:January|February|March|April|May|June|July|August|September|October|November|December"
    r"|Sept|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\.?"
)

# Optional ordinal suffix.
_ORD = r"(?:st|nd|rd|th)?"

# Optional weekday prefix (day name + comma/space).
_WDAY_PREFIX = r"(?:(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)[,\s]+)?"

# Optional time-of-day suffix: "at 2:00 PM PT", "at 11:59 p.m.", "at noon".
_TIME_SUFFIX = (
    r"(?:"
    r"\s+at\s+\d{1,2}(?::\d{2})?\s*(?:[aApP]\.?[mM]\.?)(?:\s+(?-i:[A-Z]{2,4})\b)?"
    r"|\s+at\s+noon"
    r")?"
)

# Number word OR plain digit(s), optionally followed by parenthesised digit form
# e.g. "thirty (30)" → matches whole thing so we can strip the paren part.
_NUM = (
    r"(?:"
    r"(?:twenty-(?:one|two|three|four|five|six|seven|eight|nine)"
    r"|thirty|twenty|nineteen|eighteen|seventeen|sixteen|fifteen|fourteen|thirteen|twelve|eleven"
    r"|ten|nine|eight|seven|six|five|four|three|two|one)"
    r"(?:\s*\(\s*\d+\s*\))?"  # optional "(30)"
    r"|\d+"
    r")"
)


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------


def _parse_month(token: str) -> int:
    """Convert a month token (possibly with trailing dot) to 1–12."""
    return _MONTH_MAP[token.rstrip(".").lower()]


def _safe_date(year: int, month: int, day: int) -> date | None:
    """Return date(year, month, day), or None if the combination is invalid."""
    try:
        return date(year, month, day)
    except ValueError:
        return None


def _resolve_year(month: int, day: int, anchor: date) -> date | None:
    """Pick the nearest year on or after (anchor − 30 days) for a bare month/day."""
    window_start = anchor - timedelta(days=30)
    for year_offset in (0, 1):
        d = _safe_date(window_start.year + year_offset, month, day)
        if d is not None and d >= window_start:
            return d
    return None


def _parse_number(token: str) -> int:
    """Parse a number-word (or digit string, optionally with parenthesised form) to int."""
    token = token.strip()
    # Strip parenthesised part: "thirty (30)" → "thirty"
    token = re.sub(r"\s*\(\s*\d+\s*\)", "", token).strip()
    if re.fullmatch(r"\d+", token):
        return int(token)
    return _WORD_TO_INT[token.lower()]


def _add_business_days(start: date, n: int) -> date:
    """Return the date that is *n* business days (Mon–Fri) after *start*."""
    d = start
    for _ in range(n):
        d += timedelta(days=1)
        while d.weekday() >= 5:  # Saturday=5, Sunday=6
            d += timedelta(days=1)
    return d


def _next_weekday(anchor: date, name: str) -> date:
    """Return the next occurrence of *name* strictly after *anchor*."""
    target = {
        "monday": 0,
        "tuesday": 1,
        "wednesday": 2,
        "thursday": 3,
        "friday": 4,
        "saturday": 5,
        "sunday": 6,
    }[name.lower()]
    days_ahead = (target - anchor.weekday()) % 7
    if days_ahead == 0:
        days_ahead = 7
    return anchor + timedelta(days=days_ahead)


def _add_months(d: date, n: int) -> date:
    """Add *n* calendar months to *d*, clamping to the last day of the target month."""
    total_months = d.month - 1 + n
    year = d.year + total_months // 12
    month = total_months % 12 + 1
    # Clamp day to last day of target month.
    result = _safe_date(year, month, d.day)
    if result is None:
        # Day overflows (e.g. Jan 31 + 1 month → Feb 28/29).
        import calendar

        last = calendar.monthrange(year, month)[1]
        result = date(year, month, last)
    return result


# ---------------------------------------------------------------------------
# Pattern registry
# ---------------------------------------------------------------------------

# Each entry: (compiled_pattern, resolver_function).
# resolver(match, anchor) -> DateMention | None
_PATTERNS: list[tuple[re.Pattern[str], Callable[[re.Match[str], date], DateMention | None]]] = []


def _register(
    pattern: str,
) -> Callable[
    [Callable[[re.Match[str], date], DateMention | None]],
    Callable[[re.Match[str], date], DateMention | None],
]:
    """Compile *pattern* and register its decorated resolver."""

    def decorator(
        fn: Callable[[re.Match[str], date], DateMention | None],
    ) -> Callable[[re.Match[str], date], DateMention | None]:
        _PATTERNS.append((re.compile(pattern, re.IGNORECASE), fn))
        return fn

    return decorator


# ---------------------------------------------------------------------------
# Pattern 1: "March 1, 2027" / "Mar. 1st, 2027" / with optional weekday + time
# ---------------------------------------------------------------------------
@_register(rf"{_WDAY_PREFIX}({_MONTH_PAT})\s+(\d{{1,2}}){_ORD}[,\s]+(\d{{4}}){_TIME_SUFFIX}")
def _resolve_mdy_full(m: re.Match[str], anchor: date) -> DateMention | None:
    value = _safe_date(int(m.group(3)), _parse_month(m.group(1)), int(m.group(2)))
    if value is None:
        return None
    return DateMention(m.start(), m.end(), m.group(0), value, "absolute", 0.95)


# ---------------------------------------------------------------------------
# Pattern 2: "1 March 2027" / "1st March 2027"
# ---------------------------------------------------------------------------
@_register(rf"{_WDAY_PREFIX}(\d{{1,2}}){_ORD}\s+({_MONTH_PAT})\s+(\d{{4}}){_TIME_SUFFIX}")
def _resolve_dmy_full(m: re.Match[str], anchor: date) -> DateMention | None:
    value = _safe_date(int(m.group(3)), _parse_month(m.group(2)), int(m.group(1)))
    if value is None:
        return None
    return DateMention(m.start(), m.end(), m.group(0), value, "absolute", 0.95)


# ---------------------------------------------------------------------------
# Pattern 3: "March 1st" / "Sept. 30" (no year)
# ---------------------------------------------------------------------------
@_register(rf"{_WDAY_PREFIX}({_MONTH_PAT})\s+(\d{{1,2}}){_ORD}{_TIME_SUFFIX}")
def _resolve_mdy_noyear(m: re.Match[str], anchor: date) -> DateMention | None:
    value = _resolve_year(_parse_month(m.group(1)), int(m.group(2)), anchor)
    if value is None:
        return None
    return DateMention(m.start(), m.end(), m.group(0), value, "absolute", 0.8)


# ---------------------------------------------------------------------------
# Pattern 4: "1st March" / "1 March" (no year)
# ---------------------------------------------------------------------------
@_register(rf"{_WDAY_PREFIX}(\d{{1,2}}){_ORD}\s+({_MONTH_PAT}){_TIME_SUFFIX}")
def _resolve_dmy_noyear(m: re.Match[str], anchor: date) -> DateMention | None:
    value = _resolve_year(_parse_month(m.group(2)), int(m.group(1)), anchor)
    if value is None:
        return None
    return DateMention(m.start(), m.end(), m.group(0), value, "absolute", 0.8)


# ---------------------------------------------------------------------------
# Pattern 5: ISO "2027-03-01"
# ---------------------------------------------------------------------------
@_register(r"(\d{4})-(\d{2})-(\d{2})")
def _resolve_iso(m: re.Match[str], anchor: date) -> DateMention | None:
    value = _safe_date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    if value is None:
        return None
    return DateMention(m.start(), m.end(), m.group(0), value, "absolute", 0.95)


# ---------------------------------------------------------------------------
# Pattern 6: Slash "03/01/2027" or "3/1/27"
# If first field > 12 treat as day/month/year; otherwise month/day/year.
# ---------------------------------------------------------------------------
@_register(r"\b(\d{1,2})/(\d{1,2})/(\d{2,4})\b")
def _resolve_slash(m: re.Match[str], anchor: date) -> DateMention | None:
    a, b, c = int(m.group(1)), int(m.group(2)), int(m.group(3))
    year = c if c >= 100 else (2000 + c if c < 70 else 1900 + c)
    value = _safe_date(year, b, a) if a > 12 else _safe_date(year, a, b)
    if value is None:
        return None
    return DateMention(m.start(), m.end(), m.group(0), value, "absolute", 0.95)


# ---------------------------------------------------------------------------
# Pattern 7: "March 2027" (month-year, no day) → kind "month", confidence 0.6
# ---------------------------------------------------------------------------
@_register(rf"({_MONTH_PAT})\s+(\d{{4}})")
def _resolve_month_year(m: re.Match[str], anchor: date) -> DateMention | None:
    value = _safe_date(int(m.group(2)), _parse_month(m.group(1)), 1)
    if value is None:
        return None
    return DateMention(m.start(), m.end(), m.group(0), value, "month", 0.6)


# ---------------------------------------------------------------------------
# Pattern 8: "within N days/weeks/months [of/from/after (…)]"
# ---------------------------------------------------------------------------
_WITHIN_PAT = (
    r"within\s+"
    + rf"({_NUM})"
    + r"\s+(business\s+)?"
    + r"(days?|weeks?|months?)"
    + r"(?:\s+(?:of|from|after)"
    + r"(?:\s+(?:the\s+date\s+of\s+)?(?:this\s+)?(?:letter|receipt|receiving|issuance|notice|date))?)?"
)


@_register(_WITHIN_PAT)
def _resolve_within(m: re.Match[str], anchor: date) -> DateMention | None:
    num = _parse_number(m.group(1))
    is_business = m.group(2) is not None
    unit = m.group(3).lower().rstrip("s")  # "day", "week", "month"
    value = _apply_offset(anchor, num, unit, is_business)
    return DateMention(m.start(), m.end(), m.group(0), value, "relative", 0.7)


# ---------------------------------------------------------------------------
# Pattern 9: "in N days/weeks/months"
# ---------------------------------------------------------------------------
_IN_PAT = r"\bin\s+" + rf"({_NUM})" + r"\s+(business\s+)?" + r"(days?|weeks?|months?)\b"


@_register(_IN_PAT)
def _resolve_in(m: re.Match[str], anchor: date) -> DateMention | None:
    num = _parse_number(m.group(1))
    is_business = m.group(2) is not None
    unit = m.group(3).lower().rstrip("s")
    value = _apply_offset(anchor, num, unit, is_business)
    return DateMention(m.start(), m.end(), m.group(0), value, "relative", 0.7)


# ---------------------------------------------------------------------------
# Pattern 10: "today"
# ---------------------------------------------------------------------------
@_register(r"\btoday\b")
def _resolve_today(m: re.Match[str], anchor: date) -> DateMention | None:
    return DateMention(m.start(), m.end(), m.group(0), anchor, "relative", 0.7)


# ---------------------------------------------------------------------------
# Pattern 11: "tomorrow"
# ---------------------------------------------------------------------------
@_register(r"\btomorrow\b")
def _resolve_tomorrow(m: re.Match[str], anchor: date) -> DateMention | None:
    return DateMention(m.start(), m.end(), m.group(0), anchor + timedelta(days=1), "relative", 0.7)


# ---------------------------------------------------------------------------
# Pattern 12: "next <weekday>"
# ---------------------------------------------------------------------------
@_register(r"\bnext\s+(Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)\b")
def _resolve_next_weekday(m: re.Match[str], anchor: date) -> DateMention | None:
    return DateMention(
        m.start(),
        m.end(),
        m.group(0),
        _next_weekday(anchor, m.group(1)),
        "relative",
        0.7,
    )


# ---------------------------------------------------------------------------
# Shared offset helper (used by patterns 8 & 9)
# ---------------------------------------------------------------------------


def _apply_offset(anchor: date, num: int, unit: str, is_business: bool) -> date:
    """Return anchor + num * unit, applying business-day logic when requested."""
    if is_business and unit == "day":
        return _add_business_days(anchor, num)
    if unit == "day":
        return anchor + timedelta(days=num)
    if unit == "week":
        return anchor + timedelta(weeks=num)
    # month
    return _add_months(anchor, num)


# ---------------------------------------------------------------------------
# Overlap resolution  (Requirement 1.1)
# ---------------------------------------------------------------------------


def _resolve_overlaps(mentions: list[DateMention]) -> list[DateMention]:
    """Remove overlapping spans, keeping the longest (ties → earlier start).

    Strategy: sort by descending span length then ascending start; keep any
    candidate that does not overlap an already-accepted mention.
    """
    candidates = sorted(mentions, key=lambda x: (-(x.end - x.start), x.start))
    kept: list[DateMention] = []
    for cand in candidates:
        for k in kept:
            if cand.start < k.end and cand.end > k.start:
                break  # overlaps a kept span
        else:
            kept.append(cand)
    return sorted(kept, key=lambda x: x.start)


# ---------------------------------------------------------------------------
# Public API — find_dates
# ---------------------------------------------------------------------------


def find_dates(text: str, anchor: date) -> list[DateMention]:
    """Find all date expressions in *text* relative to *anchor*.

    Patterns are matched case-insensitively.  Overlapping spans are resolved by
    keeping the longest match; ties go to the earlier start position.  Invalid
    calendar dates (e.g. February 30) are discarded.

    Args:
        text: Document text to search.
        anchor: Reference date used for relative expressions and year inference.

    Returns:
        :class:`DateMention` list ordered by ``start``, with non-overlapping spans.
    """
    candidates: list[DateMention] = []
    for pattern, resolver in _PATTERNS:
        for m in pattern.finditer(text):
            mention = resolver(m, anchor)
            if mention is not None:
                candidates.append(mention)
    return _resolve_overlaps(candidates)


# ---------------------------------------------------------------------------
# Public API — deadline_strength  (Requirement 2)
# ---------------------------------------------------------------------------

_WEAK_RE = re.compile(
    r"\b(?:by|until|on\s+or\s+before|starting)\b",
    re.IGNORECASE,
)
# Strong cues — NOTE: "before" here is only matched when it is NOT part of
# "on or before" (which is a weak cue).  We handle this by checking for the
# "on or before" substring before deciding whether a "before" hit is strong.
_STRONG_RE = re.compile(
    r"\b(?:deadline|due|no\s+later\s+than|must\s+be\s+received\s+by"
    r"|11:59|before|expires?|closes?|last\s+day)\b",
    re.IGNORECASE,
)
# Matches "on or before" so we can exclude it from the strong "before" check.
_ON_OR_BEFORE_RE = re.compile(r"\bon\s+or\s+before\b", re.IGNORECASE)


def deadline_strength(sentence: str) -> float:
    """Score how strongly *sentence* signals a deadline.

    ``on or before`` is a weak cue even though it contains the strong word
    ``before``.  ``must be received by`` is a strong cue even though it
    contains the weak word ``by``.

    Args:
        sentence: A single sentence of document text.

    Returns:
        ``1.0`` for strong cues (``deadline``, ``no later than``, ``before``,
        ``expires``, …), ``0.5`` for weak cues (``by``, ``until``,
        ``on or before``, ``starting``), ``0.0`` otherwise.
    """
    # Build the set of character positions covered by weak "on or before" spans
    # so we can exclude "before" hits that fall inside them.
    oob_ranges = [(m.start(), m.end()) for m in _ON_OR_BEFORE_RE.finditer(sentence)]

    for m in _STRONG_RE.finditer(sentence):
        # If this hit is "before" and it falls entirely within an "on or before"
        # span, don't treat it as strong.
        inside_oob = any(ws <= m.start() and m.end() <= we for ws, we in oob_ranges)
        if inside_oob:
            continue
        return 1.0

    if _WEAK_RE.search(sentence):
        return 0.5
    return 0.0
