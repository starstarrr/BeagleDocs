"""Deterministic extractor: the offline path and the fallback when no model is available.

Precision over recall: a sentence becomes an obligation only with an action cue (verb or "must/required")
and, for dated kinds, a date the temporal engine can resolve. Every quote is an exact source sentence.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date
from typing import Literal

from papertrail.extraction.schemas import ExtractedEntity, ExtractedItem, Extraction, Kind
from papertrail.temporal import deadline_strength, find_dates

_ABBREV = re.compile(
    r"\b(?:a\.m|p\.m|e\.g|i\.e|etc|dr|mr|mrs|ms|prof|no|vs|st|jan|feb|mar|apr|jun|jul|aug|sep|sept|oct|nov|dec|inc|ltd|co)\.$",
    re.I,
)
_BOUNDARY = re.compile(r"[.!?。！？]+(?=\s|$)|\n")
_ACTION = re.compile(
    r"\b(submit|apply|complete|register|enrol|enroll|pay|renew|send|upload|request|attend|provide|sign|return|"
    r"book|schedule|file|declare|confirm|accept|respond|include|obtain|arrange|notify|cancel|update|bring)\b",
    re.I,
)
_REQUIRED = re.compile(r"\b(must|required|need to|needs to|have to|mandatory|should)\b", re.I)
_MONEY = re.compile(r"(?:(CAD|USD|C\$|US\$|\$|€|£|¥)\s?)(\d{1,3}(?:,\d{3})*(?:\.\d{1,2})?|\d+(?:\.\d{1,2})?)")
_COURSE = re.compile(r"\b([A-Z]{3,4})\s?(\d{3}[A-Z]?)\b")
_ORG = re.compile(
    r"\b((?:[A-Z][\w&'.-]+\s){0,5}(?:Scholarship|Award|Bursary|Fellowship|University|College|Program|Programme|"
    r"Office|Department|Bank|Insurance|Agency|Services|Canada|Council|Foundation|Inc\.?|Ltd\.?|Co-op))\b"
)
_DURATIONS: list[tuple[re.Pattern[str], int]] = [
    (re.compile(r"reference|recommendation", re.I), 10),
    (re.compile(r"transcript", re.I), 5),
    (re.compile(r"essay|personal statement|statement of intent|cover letter|portfolio", re.I), 5),
    (re.compile(r"medical|police|background check|biometric", re.I), 14),
    (re.compile(r"interview|appointment|meeting|orientation|exam", re.I), 0),
]
_CURRENCY = {
    "$": "CAD",
    "C$": "CAD",
    "CAD": "CAD",
    "US$": "USD",
    "USD": "USD",
    "€": "EUR",
    "£": "GBP",
    "¥": "CNY",
}


@dataclass(frozen=True)
class Sentence:
    start: int
    end: int
    text: str


def sentences(text: str) -> list[Sentence]:
    """Sentence spans with exact offsets. Does not split inside numbers ($8,420.50), times (6:00 p.m.)
    or common abbreviations (Dr., Sept.)."""
    out: list[Sentence] = []
    start = 0
    for m in _BOUNDARY.finditer(text):
        end = m.end()
        candidate = text[start:end]
        if m.group(0) != "\n" and _ABBREV.search(candidate.rstrip()):
            continue  # "p.m." / "Dr." are not sentence ends
        _emit(out, text, start, end)
        start = end
    _emit(out, text, start, len(text))
    return out


def _emit(out: list[Sentence], text: str, start: int, end: int) -> None:
    raw = text[start:end]
    stripped = raw.strip()
    if len(stripped) < 12:
        return
    lead = len(raw) - len(raw.lstrip())
    out.append(Sentence(start + lead, start + lead + len(stripped), stripped))


def _kind(text: str, has_date: bool, has_money: bool) -> Kind | None:
    t = text.lower()
    if has_money and has_date and re.search(r"\b(pay|fee|tuition|payment|deposit|due|owing|balance)\b", t):
        return "payment"
    if re.search(r"\b(renew|renewal|expire|expires|expiry)\b", t):
        return "renewal"
    if re.search(r"\b(interview|appointment|orientation|meeting|exam|session)\b", t) and has_date:
        return "appointment"
    if has_date and (deadline_strength(text) > 0 or _ACTION.search(text)):
        return "deadline"
    if not has_date and _REQUIRED.search(text) and _ACTION.search(text):
        return "requirement"
    return None


_DATE_GLUE = re.compile(
    r"\s*\b(?:by|on|before|no later than|until|at|during the week of|the week of)\s*$", re.I
)
_PREAMBLE = re.compile(
    r"^(?:our records show that|please note that|note that|we remind you that|this is to confirm that|"
    r"please)\s+(?:your\s+)?",
    re.I,
)
_TZ_WORDS = re.compile(
    r"^\s*(?:(?:Pacific|Eastern|Central|Mountain|Atlantic)\s+)?(?:(?:Standard|Daylight)\s+)?Time\b", re.I
)
_PASSIVE = re.compile(
    r"^(.{3,60}?)\s+(?:must|should|need to)\s+be\s+(submitted|returned|paid|completed|signed|received|uploaded|sent)\b(.*)$",
    re.I,
)
_PASSIVE_VERB = {
    "submitted": "Submit",
    "returned": "Return",
    "paid": "Pay",
    "completed": "Complete",
    "signed": "Sign",
    "received": "Deliver",
    "uploaded": "Upload",
    "sent": "Send",
}
_SUBJECT_DUE = re.compile(r"^(.{3,80}?)\s+(?:is|are)\s+due\b", re.I)
_LEAD_TIME = re.compile(r"\bneed(?:s)?\s+at\s+least\s+(\w+)\s+(days?|weeks?)\s+to\s+([^.;]{3,80})", re.I)
_NUMBER_WORDS = {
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
    "fourteen": 14,
    "thirty": 30,
}


def _title(text: str, date_spans: list[tuple[int, int]], kind: str = "task") -> str:
    """Short action title: start at the action verb, drop the date phrase (shown separately)."""
    for start, end in sorted(date_spans, reverse=True):
        head = _DATE_GLUE.sub("", text[:start])
        tail = re.sub(r"^\s*(?:at\s+[\d:.]+\s*(?:a\.m\.|p\.m\.|am|pm)?(?:\s*[A-Z]{2,3}T?)?)?", "", text[end:])
        tail = _TZ_WORDS.sub("", tail)
        text = (head + " " + tail.lstrip(" ,")).strip()
    text = _PREAMBLE.sub("", text.strip())
    due_subject = _SUBJECT_DUE.match(text)
    if due_subject:
        subject = due_subject.group(1).strip()
        core = subject if kind != "payment" else "Pay " + subject[0].lower() + subject[1:]
        core = core + (" due" if kind != "payment" else "")
        return core[0].upper() + core[1:]
    passive = _PASSIVE.match(text)
    if passive:
        subject = passive.group(1).strip()
        text = (
            f"{_PASSIVE_VERB[passive.group(2).lower()]} {subject[0].lower()}{subject[1:]}{passive.group(3)}"
        )
    m = _ACTION.search(text)
    core = text[m.start() :] if m and m.start() < len(text) * 0.6 else text
    core = re.sub(r"\s+", " ", core).strip(" .;:,")
    core = re.sub(r"\s+([;:,.])", r"\1", core)
    core = core[0].upper() + core[1:] if core else core
    return core if len(core) <= 90 else core[:87].rsplit(" ", 1)[0] + "…"


def _duration(text: str, kind: Kind) -> int:
    for pattern, days in _DURATIONS:
        if pattern.search(text):
            return days
    return {"appointment": 0, "payment": 1, "renewal": 2, "requirement": 3}.get(kind, 1)


def extract(text: str, anchor: date) -> Extraction:
    items: list[ExtractedItem] = []
    sentence_of_item: list[int] = []
    sents = sentences(text)
    for si, s in enumerate(sents):
        mentions = [m for m in find_dates(s.text, anchor) if m.value is not None]
        money = _MONEY.search(s.text)
        kind = _kind(s.text, bool(mentions), bool(money))
        if kind is None:
            continue
        best = max(mentions, key=lambda m: m.confidence) if mentions else None
        amount = float(money.group(2).replace(",", "")) if money and kind == "payment" else None
        currency = _CURRENCY.get(money.group(1), "CAD") if money and kind == "payment" else None
        strength = deadline_strength(s.text)
        confidence = round(min(0.95, 0.45 + 0.25 * strength + (0.2 * best.confidence if best else 0.1)), 2)
        items.append(
            ExtractedItem(
                title=_title(s.text, [(m.start, m.end) for m in mentions], kind),
                kind=kind,
                quote=s.text,
                due_text=best.text if best else None,
                duration_days=_duration(s.text, kind),
                amount=amount,
                currency=currency,
                depends_on=[],
                confidence=confidence,
            )
        )
        sentence_of_item.append(si)

    # Lead time stated by someone else ("I need at least three weeks to write a strong letter"): a task that
    # starts after the previous dated item in the same document and takes that long.
    for si, s in enumerate(sents):
        lt = _LEAD_TIME.search(s.text)
        if not lt:
            continue
        n_raw = lt.group(1).lower()
        n = int(n_raw) if n_raw.isdigit() else _NUMBER_WORDS.get(n_raw)
        if n is None:
            continue
        days = n * (7 if lt.group(2).lower().startswith("week") else 1)
        what = lt.group(3).strip()
        prior = [i for i, si2 in enumerate(sentence_of_item) if items[i].due_text]
        items.append(
            ExtractedItem(
                title=f"Allow {n_raw} {lt.group(2).lower()} to {what}",
                kind="task",
                quote=s.text,
                due_text=None,
                duration_days=days,
                amount=None,
                currency=None,
                depends_on=prior[-1:] if prior else [],
                confidence=0.7,
            )
        )
        sentence_of_item.append(si)

    # Requirements usually feed the nearest application/submission deadline in the same document.
    deadlines = [i for i, it in enumerate(items) if it.kind == "deadline"]
    for i, it in enumerate(items):
        if it.kind != "requirement" or not deadlines:
            continue
        preferred = [d for d in deadlines if re.search(r"applica|submi", items[d].quote, re.I)] or deadlines
        target = min(preferred, key=lambda d: abs(sentence_of_item[d] - sentence_of_item[i]))
        items[target].depends_on.append(i)

    entities: dict[tuple[str, str], ExtractedEntity] = {}
    for m in _COURSE.finditer(text):
        name = f"{m.group(1)} {m.group(2)}"
        entities.setdefault(("course", name), ExtractedEntity(name=name, kind="course"))
    for m in _ORG.finditer(text):
        name = m.group(1).strip()
        if len(name.split()) >= 2:
            ekind: Literal["program", "organization"] = (
                "program"
                if re.search(r"Scholarship|Award|Bursary|Fellowship|Program|Co-op", name)
                else "organization"
            )
            entities.setdefault((ekind, name.lower()), ExtractedEntity(name=name, kind=ekind))
    first = re.sub(r"^[#>*\-\s]+", "", sents[0].text).strip() if sents else ""
    summary = (first[:200] + ("…" if len(first) > 200 else "")) if first else ""
    if summary and summary[-1] not in ".!?…":
        summary += "."
    dated = sum(1 for it in items if it.due_text)
    if items:
        noun = "obligation" if len(items) == 1 else "obligations"
        summary += f" {len(items)} {noun} found, {dated} with a date."
    return Extraction(items=items, entities=list(entities.values()), summary=summary.strip())
