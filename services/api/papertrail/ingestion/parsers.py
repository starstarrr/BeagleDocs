"""Turn a file into pages of plain text. Runs in the worker, never in a request handler."""

from __future__ import annotations

import email
import email.policy
import html
import io
import re
from dataclasses import dataclass
from datetime import date

from papertrail.core.errors import AppError
from papertrail.ingestion import sniff as types

PAGE_SEPARATOR = "\n\n"


@dataclass
class ParsedDocument:
    pages: list[str]
    doc_date: date | None = None
    title: str = ""

    @property
    def text(self) -> str:
        return PAGE_SEPARATOR.join(self.pages)


class ParseError(AppError):
    code = "parse_failed"


_WS = re.compile(r"[ \t ]+")
_BLANKS = re.compile(r"\n{3,}")


def clean(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n").replace("\x00", "")
    text = _WS.sub(" ", text)
    text = "\n".join(line.strip() for line in text.split("\n"))
    return _BLANKS.sub("\n\n", text).strip()


def _pdf(data: bytes, max_pages: int) -> ParsedDocument:
    from pypdf import PdfReader
    from pypdf.errors import PdfReadError

    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted:
            raise ParseError("Password-protected PDFs are not supported", code="pdf_encrypted")
        if len(reader.pages) > max_pages:
            raise ParseError(f"PDF has more than {max_pages} pages", code="too_many_pages")
        pages = [clean(p.extract_text() or "") for p in reader.pages]
    except PdfReadError as e:
        raise ParseError("Could not read this PDF", code="pdf_unreadable") from e
    if not any(pages):
        raise ParseError("No text layer found (scanned PDF)", code="no_text")
    created = None
    try:
        meta_date = reader.metadata.creation_date if reader.metadata else None
        created = meta_date.date() if meta_date else None
    except (ValueError, TypeError, AttributeError):
        created = None
    return ParsedDocument(pages=pages, doc_date=created)


def _docx(data: bytes) -> ParsedDocument:
    import docx

    d = docx.Document(io.BytesIO(data))
    parts = [p.text for p in d.paragraphs]
    for table in d.tables:
        for row in table.rows:
            parts.append(" | ".join(cell.text for cell in row.cells))
    created = d.core_properties.created.date() if d.core_properties.created else None
    return ParsedDocument(pages=[clean("\n".join(parts))], doc_date=created)


_TAGS = re.compile(r"<(script|style)[^>]*>.*?</\1>|<[^>]+>", re.S | re.I)
_BLOCK = re.compile(r"</?(p|div|br|li|tr|h[1-6]|table|section)[^>]*>", re.I)


def _html(text: str) -> ParsedDocument:
    text = _BLOCK.sub("\n", text)
    return ParsedDocument(pages=[clean(html.unescape(_TAGS.sub(" ", text)))])


def _email(data: bytes) -> ParsedDocument:
    msg = email.message_from_bytes(data, policy=email.policy.default)
    header = "\n".join(f"{h}: {msg[h]}" for h in ("From", "To", "Date", "Subject") if msg[h])
    body = ""
    part = msg.get_body(preferencelist=("plain", "html"))
    if part is not None:
        content = part.get_content()
        body = _html(content).text if part.get_content_type() == "text/html" else str(content)
    doc_date = None
    try:
        dt = msg["Date"].datetime if msg["Date"] else None
        doc_date = dt.date() if dt else None
    except (AttributeError, ValueError, TypeError):
        doc_date = None
    return ParsedDocument(
        pages=[clean(header + "\n\n" + body)], doc_date=doc_date, title=str(msg["Subject"] or "")
    )


def parse(data: bytes, mime: str, max_pages: int = 300) -> ParsedDocument:
    if mime in types.IMAGES:
        raise ParseError("Images need OCR", code="no_text")
    if mime == types.PDF:
        return _pdf(data, max_pages)
    if mime == types.DOCX:
        return _docx(data)
    if mime == types.EMAIL:
        return _email(data)
    text = data.decode("utf-8", errors="replace")
    if mime == types.HTML:
        return _html(text)
    return ParsedDocument(pages=[clean(text)])


def from_ocr_pages(pages: list[str]) -> ParsedDocument:
    cleaned = [clean(p) for p in pages]
    if not any(cleaned):
        raise ParseError("OCR found no readable text", code="no_text")
    return ParsedDocument(pages=cleaned)
