"""Evidence contract: an extracted claim is kept only if its quote occurs in the source text.

Matching is exact after normalization (case, whitespace, quote and dash variants), and the match is mapped
back to character offsets in the original text so the UI can highlight it.
"""

from __future__ import annotations

_TRANSLATE = str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"', "–": "-", "—": "-", " ": " "})


def _normalize_with_map(text: str) -> tuple[str, list[int]]:
    out: list[str] = []
    mapping: list[int] = []
    prev_space = True
    for i, ch in enumerate(text.translate(_TRANSLATE)):
        if ch.isspace():
            if prev_space:
                continue
            out.append(" ")
            mapping.append(i)
            prev_space = True
        else:
            out.append(ch.lower())
            mapping.append(i)
            prev_space = False
    while out and out[-1] == " ":
        out.pop()
        mapping.pop()
    return "".join(out), mapping


def normalize(text: str) -> str:
    return _normalize_with_map(text)[0]


class EvidenceIndex:
    """Normalizes a document once; then locates many quotes in it."""

    def __init__(self, text: str) -> None:
        self.text = text
        self.norm, self.map = _normalize_with_map(text)

    def locate(self, quote: str) -> tuple[int, int] | None:
        q = normalize(quote).strip(" .;:,")
        if len(q) < 12:  # too short to be meaningful evidence
            return None
        pos = self.norm.find(q)
        if pos < 0:
            return None
        start = self.map[pos]
        end = self.map[pos + len(q) - 1] + 1
        return start, end
