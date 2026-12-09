"""Categories of a workspace: list, create, rename/reorder, delete, and sort items automatically."""

from __future__ import annotations

import uuid

from fastapi import APIRouter
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from papertrail.api.deps import WorkspaceDep
from papertrail.api.schemas import (
    CategoriesOut,
    CategoryAutoIn,
    CategoryAutoOut,
    CategoryIn,
    CategoryOut,
    CategoryPatch,
)
from papertrail.categories.service import MAX_CATEGORIES, classify, ensure_defaults, next_position
from papertrail.core.config import get_settings
from papertrail.core.errors import AppError, Conflict, NotFound
from papertrail.core.ratelimit import RateLimiter
from papertrail.db.models import Category, Obligation
from papertrail.db.session import scoped_session

router = APIRouter(prefix="/workspaces/{workspace_id}", tags=["categories"])
auto_limiter = RateLimiter(limit=10, window_seconds=300)
UNSORTED = "none"  # filter token for items without a category


def parse_filter(raw: str | None) -> set[uuid.UUID | None] | None:
    """`?categories=<id>,<id>,none` → the set of category ids (None = unsorted). Absent or empty = no filter."""
    if raw is None or not raw.strip():
        return None
    out: set[uuid.UUID | None] = set()
    for part in raw.split(","):
        token = part.strip()
        if not token:
            continue
        if token == UNSORTED:
            out.add(None)
            continue
        try:
            out.add(uuid.UUID(token))
        except ValueError as e:
            raise AppError("Unknown category in the filter", code="bad_category_filter") from e
    return out or None


async def _list(access: WorkspaceDep) -> CategoriesOut:
    async with scoped_session(access.workspace_id) as s:
        cats = await ensure_defaults(s, access.workspace_id)
        counts = dict(
            (
                await s.execute(
                    select(Obligation.category_id, func.count())
                    .where(Obligation.workspace_id == access.workspace_id, Obligation.status == "open")
                    .group_by(Obligation.category_id)
                )
            ).all()
        )
    return CategoriesOut(
        categories=[
            CategoryOut(id=c.id, name=c.name, position=c.position, count=counts.get(c.id, 0)) for c in cats
        ],
        unsorted=counts.get(None, 0),
    )


async def _same_name(
    s: AsyncSession, workspace_id: uuid.UUID, name: str, exclude: uuid.UUID | None = None
) -> bool:
    q = select(Category.id).where(
        Category.workspace_id == workspace_id, func.lower(Category.name) == name.lower()
    )
    if exclude is not None:
        q = q.where(Category.id != exclude)
    return (await s.scalar(q)) is not None


@router.get("/categories", response_model=CategoriesOut)
async def list_categories(access: WorkspaceDep) -> CategoriesOut:
    return await _list(access)


@router.post("/categories", response_model=CategoryOut, status_code=201)
async def create_category(access: WorkspaceDep, body: CategoryIn) -> CategoryOut:
    access.require_write()
    async with scoped_session(access.workspace_id) as s:
        cats = await ensure_defaults(s, access.workspace_id)
        if len(cats) >= MAX_CATEGORIES:
            raise Conflict(
                f"A workspace can have up to {MAX_CATEGORIES} categories", code="too_many_categories"
            )
        if await _same_name(s, access.workspace_id, body.name):
            raise Conflict("A category with this name already exists", code="category_exists")
        c = Category(
            workspace_id=access.workspace_id,
            name=body.name,
            position=await next_position(s, access.workspace_id),
        )
        s.add(c)
        await s.flush()
        return CategoryOut(id=c.id, name=c.name, position=c.position, count=0)


@router.patch("/categories/{category_id}", response_model=CategoryOut)
async def patch_category(access: WorkspaceDep, category_id: uuid.UUID, body: CategoryPatch) -> CategoryOut:
    access.require_write()
    async with scoped_session(access.workspace_id) as s:
        c = await s.get(Category, category_id)
        if c is None or c.workspace_id != access.workspace_id:
            raise NotFound("Category not found")
        if body.name is not None and body.name != c.name:
            if await _same_name(s, access.workspace_id, body.name, exclude=c.id):
                raise Conflict("A category with this name already exists", code="category_exists")
            c.name = body.name
        if body.position is not None:
            c.position = body.position
        await s.flush()
        count = await s.scalar(
            select(func.count()).where(Obligation.category_id == c.id, Obligation.status == "open")
        )
        return CategoryOut(id=c.id, name=c.name, position=c.position, count=count or 0)


@router.delete("/categories/{category_id}", status_code=204)
async def delete_category(access: WorkspaceDep, category_id: uuid.UUID) -> None:
    """Its items become unsorted (and can be sorted again automatically); pins to it are removed."""
    access.require_write()
    async with scoped_session(access.workspace_id) as s:
        c = await s.get(Category, category_id)
        if c is None or c.workspace_id != access.workspace_id:
            raise NotFound("Category not found")
        await s.execute(
            update(Obligation)
            .where(Obligation.workspace_id == access.workspace_id, Obligation.category_id == c.id)
            .values(category_id=None, category_source=None)
        )
        await s.delete(c)


@router.post("/categories/auto", response_model=CategoryAutoOut)
async def auto_sort(access: WorkspaceDep, body: CategoryAutoIn) -> CategoryAutoOut:
    """Sort items with the model (or keyword rules offline). Items the user placed by hand never move."""
    access.require_write()
    auto_limiter.hit(f"categories:{access.user.id}")
    stats = await classify(
        access.workspace_id,
        reset=body.reset,
        use_model=get_settings().demo_uses_model or not access.user.is_demo,
        user_id=access.user.id,
    )
    return CategoryAutoOut(pinned=stats.pinned, model=stats.model, rules=stats.rules)
