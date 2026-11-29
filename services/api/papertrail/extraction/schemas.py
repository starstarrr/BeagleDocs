"""Structured-output contract for obligation extraction (shared by LLM and rule paths)."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

Kind = Literal["deadline", "requirement", "payment", "renewal", "appointment", "task"]
EntityKind = Literal["person", "organization", "program", "course", "place", "form"]


class ExtractedItem(BaseModel):
    title: str = Field(description="Short imperative action, e.g. 'Submit scholarship application'")
    kind: Kind
    quote: str = Field(description="The exact sentence from the document that states this, copied verbatim")
    due_text: str | None = Field(description="The date phrase exactly as written, or null")
    duration_days: int = Field(description="Realistic days of work needed before the due date, 0-30")
    notice_days: int = Field(
        default=0,
        description=(
            "Notice periods: if the action must happen N days BEFORE the date in due_text (e.g. 'give 60 days "
            "written notice before the renewal date'), N; otherwise 0"
        ),
    )
    amount: float | None = Field(description="Money amount if this is a payment, else null")
    currency: str | None = Field(description="ISO currency code if amount is set, else null")
    depends_on: list[int] = Field(
        description="Indexes (0-based, in this list) of items that must be done first"
    )
    confidence: float = Field(description="0-1: how sure you are this is a real obligation for the reader")


class ExtractedEntity(BaseModel):
    name: str
    kind: EntityKind


class Extraction(BaseModel):
    items: list[ExtractedItem]
    entities: list[ExtractedEntity]
    summary: str = Field(description="Two sentences: what this document is and what it asks of the reader")
