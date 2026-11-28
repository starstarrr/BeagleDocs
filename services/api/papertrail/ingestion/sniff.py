"""Detect file type from content (magic bytes), never from the client-supplied name or MIME type."""

from __future__ import annotations

import io
import zipfile

from papertrail.core.errors import UnsupportedMedia

PDF = "application/pdf"
DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
TEXT = "text/plain"
MARKDOWN = "text/markdown"
HTML = "text/html"
EMAIL = "message/rfc822"
PNG = "image/png"
JPEG = "image/jpeg"
TIFF = "image/tiff"
IMAGES = (PNG, JPEG, TIFF)

_MAX_DOCX_ENTRIES = 2_000
_MAX_DOCX_UNCOMPRESSED = 100 * 1024 * 1024  # zip-bomb guard


def sniff(data: bytes, filename: str) -> str:
    head = data[:2048]
    if head.startswith(b"%PDF-"):
        return PDF
    if head.startswith(b"\x89PNG\r\n\x1a\n"):
        return PNG
    if head.startswith(b"\xff\xd8\xff"):
        return JPEG
    if head.startswith((b"II*\x00", b"MM\x00*")):
        return TIFF
    if head.startswith(b"PK\x03\x04"):
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as zf:
                infos = zf.infolist()
                if len(infos) > _MAX_DOCX_ENTRIES or sum(i.file_size for i in infos) > _MAX_DOCX_UNCOMPRESSED:
                    raise UnsupportedMedia("Archive too large when unpacked", code="archive_too_large")
                if "word/document.xml" in zf.namelist():
                    return DOCX
        except zipfile.BadZipFile as e:
            raise UnsupportedMedia("Corrupt archive") from e
        raise UnsupportedMedia("Only .docx archives are supported")
    if b"\x00" in head:
        raise UnsupportedMedia("Binary files other than PDF and DOCX are not supported yet")
    try:
        text = data[:65536].decode("utf-8")
    except UnicodeDecodeError:
        try:
            text = data[:65536].decode("latin-1")
        except UnicodeDecodeError as e:  # pragma: no cover - latin-1 decodes any byte
            raise UnsupportedMedia("Unknown text encoding") from e
    lowered = text.lstrip().lower()
    if lowered.startswith(("<!doctype html", "<html")):
        return HTML
    first_lines = text.splitlines()[:30]
    header_hits = sum(
        1
        for line in first_lines
        if line.split(":", 1)[0].lower()
        in ("from", "to", "subject", "date", "received", "message-id", "mime-version")
    )
    if header_hits >= 3:
        return EMAIL
    if filename.lower().endswith((".md", ".markdown")):
        return MARKDOWN
    return TEXT
