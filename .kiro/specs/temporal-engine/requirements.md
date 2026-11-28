# Requirements: temporal engine

## Introduction
Paperwork states dates in many forms. The temporal engine finds date expressions in text and resolves them to
calendar dates relative to an anchor (the document date or upload date), so obligations get a real `due_date`.
It is pure Python, deterministic, has no network access and no third-party NLP dependency (python-dateutil allowed).

## Requirement 1: Find date expressions
**User story:** As the extraction service, I want every date mention in a sentence with its character span, so I
can attach the right date to an obligation and highlight it.

1. WHEN `find_dates(text, anchor)` is called THEN the system SHALL return a list of `DateMention(start, end, text,
   value: date | None, kind, confidence)` ordered by `start`, with non-overlapping spans (longest match wins).
2. The system SHALL recognize, case-insensitively, with optional weekday prefix and ordinal suffixes (1st, 2nd, 3rd, 4th):
   - `March 1, 2027`, `Mar 1 2027`, `1 March 2027`, `March 1st`, `Sept. 30`, `December 4 at 2:00 PM PT`
   - ISO `2027-03-01`; slash `03/01/2027` and `3/1/27` (month first; if the first number is > 12, day first)
   - `March 2027` (kind `month`, value = first day of month, confidence 0.6)
3. WHEN a month-day expression has no year THEN the system SHALL choose the first such date on or after the
   anchor minus 30 days (kind `absolute`, confidence 0.8). Explicit years give confidence 0.95.
4. The system SHALL recognize relative expressions anchored on the anchor date:
   - `within N days|weeks|months of|from|after (the date of) this letter|receipt|receiving ...` → anchor + N units
   - `in N days|weeks` → anchor + N
   - `N business days` (Mon–Fri) after the anchor
   kind `relative`, confidence 0.7. Number words one to thirty are supported ("thirty (30) days" → 30).
5. The system SHALL recognize `today`, `tomorrow`, and `next <weekday>` (kind `relative`).
6. IF a candidate is not a real calendar date (e.g. `February 30`) THEN the system SHALL skip it.
7. The system SHALL NOT treat bare years (`2027`), times alone, money (`$1,500`), or version numbers (`1.2.3`) as dates.

## Requirement 2: Deadline phrasing
1. WHEN `deadline_strength(sentence)` is called THEN the system SHALL return 1.0 if the sentence contains a strong
   deadline cue (`deadline`, `due`, `no later than`, `must be received by`, `by 11:59`, `before`, `expires`,
   `closes`, `last day`), 0.5 for weak cues (`by`, `until`, `on or before`, `starting`), else 0.0.

## Requirement 3: Day numbers for the planner
1. The system SHALL expose `to_day(d: date) -> int` (days since 1970-01-01) and `from_day(n: int) -> date`, which
   are inverses.

## Non-functional
- Pure functions, fully typed (mypy strict), each public function documented.
- Property-based tests with Hypothesis: round-trip `to_day/from_day`; any `date` formatted as `"%B %d, %Y"`,
  `"%Y-%m-%d"` or `"%d %B %Y"` inside random surrounding text is found with exactly that value; spans index the
  original text exactly (`text[m.start:m.end] == m.text`); results never overlap.
