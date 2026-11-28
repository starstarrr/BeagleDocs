"""Page-aware chunking with character offsets into the full document text (for evidence highlighting)."""

from __future__ import annotations

import re
from dataclasses import dataclass

from papertrail.ingestion.parsers import PAGE_SEPARATOR

_SENTENCE_END = re.compile(r"(?<=[.!?。！？])\s+|\n\n+")


@dataclass(frozen=True)
class ChunkSpan:
    page: int
    start: int  # offset into the full document text
    end: int
    text: str


def chunk_pages(pages: list[str], target: int = 900, overlap: int = 150) -> list[ChunkSpan]:
    """Greedy sentence packing per page; chunks never cross pages so citations name one page."""
    chunks: list[ChunkSpan] = []
    offset = 0
    for page_no, page in enumerate(pages, start=1):
        if page:
            bounds = [0] + [m.end() for m in _SENTENCE_END.finditer(page)] + [len(page)]
            bounds = sorted(set(bounds))
            start = 0
            while start < len(page):
                end = start
                for b in bounds:
                    if b <= start:
                        continue
                    if b - start > target and end > start:
                        break
                    end = b
                    if b - start >= target:
                        break
                if end <= start:  # a single sentence longer than target: hard split
                    end = min(len(page), start + target)
                text = page[start:end].strip()
                if text:
                    lead = len(page[start:end]) - len(page[start:end].lstrip())
                    chunks.append(
                        ChunkSpan(page_no, offset + start + lead, offset + start + lead + len(text), text)
                    )
                if end >= len(page):
                    break
                # step back by roughly `overlap` characters, aligned to a sentence boundary
                back = max((b for b in bounds if start < b <= end - overlap), default=end)
                start = back if back > start else end
        offset += len(page) + len(PAGE_SEPARATOR)
    return chunks
