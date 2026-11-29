"""The SPA fallback names content types the slim runtime image cannot guess (it has no /etc/mime.types)."""

from __future__ import annotations

from pathlib import Path

from papertrail.core.static_types import static_media_type


def test_webp_images_are_served_as_images() -> None:
    assert static_media_type(Path("web/brand/mark.webp")) == "image/webp"
    assert static_media_type(Path("web/brand/MARK.WEBP")) == "image/webp"


def test_other_files_keep_the_default_guess() -> None:
    assert static_media_type(Path("web/brand/icon-32.png")) is None
    assert static_media_type(Path("web/index.html")) is None
