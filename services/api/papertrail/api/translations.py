"""POST /workspaces/{id}/translate: cached machine translations of document text (original stays the source)."""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel, Field

from papertrail.api.deps import WorkspaceDep
from papertrail.core.ratelimit import RateLimiter
from papertrail.db.session import scoped_session
from papertrail.translate import translate

router = APIRouter(tags=["translations"])
translate_limiter = RateLimiter(limit=60, window_seconds=300)


class TranslateIn(BaseModel):
    texts: list[str] = Field(min_length=1, max_length=60)
    lang: Literal["zh", "en"]


class TranslateOut(BaseModel):
    translations: list[str | None]
    available: bool  # False: no model right now (offline or daily allowance used); originals only


@router.post("/workspaces/{workspace_id}/translate", response_model=TranslateOut)
async def translate_texts(access: WorkspaceDep, body: TranslateIn) -> TranslateOut:
    translate_limiter.hit(f"translate:{access.user.id}")
    texts = [t[:4000] for t in body.texts]
    async with scoped_session(access.workspace_id) as s:
        out, available = await translate(s, access.workspace_id, texts, body.lang, user_id=access.user.id)
    return TranslateOut(translations=out, available=available)
