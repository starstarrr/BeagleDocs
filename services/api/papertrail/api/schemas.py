"""HTTP request/response models (kept separate from DB models)."""

from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import Annotated, Any, Literal

from pydantic import BaseModel, EmailStr, Field, StringConstraints


class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=10, max_length=200)
    display_name: str = Field(min_length=1, max_length=80)


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(max_length=200)


class UserOut(BaseModel):
    id: uuid.UUID
    email: str
    display_name: str
    is_demo: bool
    language: str = "en"


class UserPatch(BaseModel):
    language: Literal["en", "zh"]


class WorkspaceIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    pack: Literal["student", "personal", "business"] = "student"
    timezone: str = Field(default="America/Vancouver", max_length=64)


class WorkspaceOut(BaseModel):
    id: uuid.UUID
    name: str
    pack: str
    timezone: str
    role: str
    starter_questions: list[str] = []


class DocumentOut(BaseModel):
    id: uuid.UUID
    filename: str
    mime: str
    size_bytes: int
    status: str
    error_code: str | None
    page_count: int
    summary: str
    duplicate_of: uuid.UUID | None
    created_at: datetime
    obligation_count: int = 0


class DocumentDetail(DocumentOut):
    text: str
    highlights: list[dict[str, Any]] = []


class ObligationOut(BaseModel):
    id: uuid.UUID
    title: str
    kind: str
    due_date: date | None
    due_text: str
    duration_days: int
    status: str
    confidence: float
    amount: float | None
    currency: str | None
    document_id: uuid.UUID | None
    document_name: str | None
    evidence_quote: str
    evidence_start: int | None
    evidence_end: int | None
    page: int | None
    source: str
    latest_start: date | None = None
    slack_days: int | None = None
    risk: str = "none"
    assignee_id: uuid.UUID | None = None
    assignee_name: str | None = None
    critical: bool = False
    depends_on: list[uuid.UUID] = []
    category_id: uuid.UUID | None = None
    category_source: str | None = None  # "rule" | "llm" | "user"; None = not sorted yet


class ObligationPatch(BaseModel):
    status: Literal["open", "done", "dismissed"] | None = None
    due_date: date | None = None
    duration_days: int | None = Field(default=None, ge=0, le=60)
    title: str | None = Field(default=None, min_length=1, max_length=300)
    assignee_id: uuid.UUID | None = None  # send null to unassign; must be a member of the workspace
    category_id: uuid.UUID | None = None  # send null to keep it unsorted; pins the user's choice


class ObligationCreate(BaseModel):
    title: str = Field(min_length=1, max_length=300)
    kind: Literal["deadline", "requirement", "payment", "renewal", "appointment", "task"] = "task"
    due_date: date | None = None
    duration_days: int = Field(default=1, ge=0, le=60)
    category_id: uuid.UUID | None = None  # omitted: sorted by keyword rules


class EdgeIn(BaseModel):
    from_id: uuid.UUID
    to_id: uuid.UUID


class ConflictOut(BaseModel):
    kind: str
    message: str
    obligation_ids: list[uuid.UUID]
    day: date | None
    severity: str
    category_ids: list[uuid.UUID | None] = []


class PlanOut(BaseModel):
    today: date
    obligations: list[ObligationOut]
    conflicts: list[ConflictOut]
    critical_path: list[uuid.UUID]
    focus: list[uuid.UUID]
    engine: str
    stats: dict[str, int]


class AskIn(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    history: list[tuple[str, str]] = Field(default_factory=list, max_length=6)


class ApprovalOut(BaseModel):
    id: uuid.UUID
    action: str
    title: str
    payload: dict[str, Any]
    status: str
    result: dict[str, Any]
    created_at: datetime


class FactIn(BaseModel):
    text: str = Field(min_length=3, max_length=300)


class FactOut(BaseModel):
    id: uuid.UUID
    text: str
    source: str
    created_at: datetime


class DigestItemOut(BaseModel):
    id: str
    title: str
    due_date: date | None
    latest_start: date | None
    document_name: str | None
    risk: str


class DigestSectionsOut(BaseModel):
    overdue: list[DigestItemOut]
    start_today: list[DigestItemOut]
    due_this_week: list[DigestItemOut]
    conflicts: list[ConflictOut]


class DigestOut(BaseModel):
    headline: str
    sections: DigestSectionsOut
    text: str
    html: str


CategoryName = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=40, pattern=r"^[^\x00-\x1f\x7f]+$")
]


class CategoryOut(BaseModel):
    id: uuid.UUID
    name: str
    position: int
    count: int = 0  # open obligations in it


class CategoriesOut(BaseModel):
    categories: list[CategoryOut]
    unsorted: int = 0  # open obligations without a category


class CategoryIn(BaseModel):
    name: CategoryName


class CategoryPatch(BaseModel):
    name: CategoryName | None = None
    position: int | None = Field(default=None, ge=0, le=1000)


class CategoryAutoIn(BaseModel):
    reset: bool = False  # True: re-sort everything not placed by hand; False: only unsorted items


class CategoryAutoOut(BaseModel):
    pinned: int
    model: int
    rules: int
