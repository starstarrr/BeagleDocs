"""Answer verification. Cheap deterministic checks first; a model rewrite only when something is wrong.

Checks: (1) every [S#] citation refers to a real source; (2) every date and money amount stated in the
answer appears in the tool outputs the agent actually saw. Unsupported claims are reported, and the
critic asks the model once to rewrite without them.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from papertrail.temporal import find_dates

_CITE = re.compile(r"\[(S\d+)\]")
_MONEY = re.compile(r"\$\s?\d[\d,]*(?:\.\d+)?")


@dataclass
class Verdict:
    ok: bool
    unknown_citations: list[str] = field(default_factory=list)
    unsupported: list[str] = field(default_factory=list)

    def feedback(self) -> str:
        notes = []
        if self.unknown_citations:
            notes.append("These citations do not exist: " + ", ".join(self.unknown_citations))
        if self.unsupported:
            notes.append(
                "These dates/amounts do not appear in any tool result: " + ", ".join(self.unsupported)
            )
        return "; ".join(notes)


_CITE_VARIANT = re.compile(r"[\[【]\s*(S\d+(?:\s*[,，]\s*S\d+)*)\s*[\]】]")
_STRAY_LENTICULAR = re.compile(r"【[^】]{0,40}】")


def normalize_citations(text: str) -> str:
    """Open models cite as 【S1】, [ S1 ] or [S1, S2]; rewrite to [S1][S2] and drop other 【...】 markers."""

    def fix(m: re.Match[str]) -> str:
        return "".join(f"[{label}]" for label in re.findall(r"S\d+", m.group(1)))

    return _STRAY_LENTICULAR.sub("", _CITE_VARIANT.sub(fix, text))


def _norm_money(s: str) -> str:
    return re.sub(r"[\s,$]", "", s)


def check(answer: str, evidence_text: str, source_labels: set[str]) -> Verdict:
    from datetime import date

    unknown = sorted({c for c in _CITE.findall(answer) if c not in source_labels})
    anchor = date(2000, 1, 1)  # only literal (absolute) dates are compared
    evidence_dates = {m.value for m in find_dates(evidence_text, anchor) if m.kind == "absolute" and m.value}
    evidence_iso = set(re.findall(r"\d{4}-\d{2}-\d{2}", evidence_text))
    unsupported: list[str] = []
    for m in find_dates(answer, anchor):
        if m.kind != "absolute" or m.value is None:
            continue
        if m.value in evidence_dates or m.value.isoformat() in evidence_iso:
            continue
        # month-day without year resolves relative to the anchor; compare month/day only
        if any((d.month, d.day) == (m.value.month, m.value.day) for d in evidence_dates) or any(
            iso[5:] == m.value.isoformat()[5:] for iso in evidence_iso
        ):
            continue
        unsupported.append(m.text)
    evidence_money = {_norm_money(x) for x in _MONEY.findall(evidence_text)}
    unsupported += [x for x in _MONEY.findall(answer) if _norm_money(x) not in evidence_money]
    return Verdict(ok=not unknown and not unsupported, unknown_citations=unknown, unsupported=unsupported)
