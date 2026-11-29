"""Content types for files of the built web app.

The slim runtime image has no /etc/mime.types, so Python could not guess some web types and served them as
application/octet-stream (seen live for the .webp brand images). The types the web build uses are named here;
everything else keeps Starlette's default guess.
"""

from __future__ import annotations

from pathlib import Path

STATIC_TYPES = {".webp": "image/webp", ".webmanifest": "application/manifest+json"}


def static_media_type(path: Path) -> str | None:
    return STATIC_TYPES.get(path.suffix.lower())
