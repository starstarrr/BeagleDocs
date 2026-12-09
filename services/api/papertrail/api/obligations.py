"""Obligations, plan (timeline + conflicts), context graph and calendar export."""

from __future__ import annotations

import itertools
import uuid
from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Query, Response
from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from papertrail.api.categories import parse_filter
from papertrail.api.deps import WorkspaceDep
from papertrail.api.schemas import (
    ConflictOut,
    DigestItemOut,
    DigestOut,
    DigestSectionsOut,
    EdgeIn,
    ObligationCreate,
    ObligationOut,
    ObligationPatch,
    PlanOut,
)
from papertrail.categories.service import pin, rule_category
from papertrail.core.errors import Conflict, NotFound
from papertrail.db.models import (
    Category,
    Document,
    Entity,
    EntityMention,
    Membership,
    Obligation,
    ObligationEdge,
    User,
    Workspace,
)
from papertrail.db.session import global_session, scoped_session
from papertrail.digest.service import build_digest, render_html, render_text
from papertrail.i18n import conflict_message, digest_headline
from papertrail.planner.service import PlannedItem, build_plan, this_week

router = APIRouter(prefix="/workspaces/{workspace_id}", tags=["obligations"])


def local_today(tz: str) -> date:
    try:
        return datetime.now(ZoneInfo(tz)).date()
    except (KeyError, ValueError):
        return datetime.now(UTC).date()


async def member_names(workspace_id: uuid.UUID) -> dict[uuid.UUID, str]:
    async with global_session() as s:
        rows = (
            await s.execute(
                select(User.id, User.display_name)
                .join(Membership, Membership.user_id == User.id)
                .where(Membership.workspace_id == workspace_id)
            )
        ).all()
    return {r.id: r.display_name for r in rows}


def _out(it: PlannedItem, o: Obligation, names: dict[uuid.UUID, str] | None = None) -> ObligationOut:
    return ObligationOut(
        assignee_id=o.assignee_id,
        assignee_name=(names or {}).get(o.assignee_id) if o.assignee_id else None,
        id=o.id,
        title=o.title,
        kind=o.kind,
        due_date=it.due_date,
        due_text=o.due_text,
        duration_days=o.duration_days,
        status=o.status,
        confidence=o.confidence,
        amount=float(o.amount) if o.amount is not None else None,
        currency=o.currency,
        document_id=o.document_id,
        document_name=it.document_name,
        evidence_quote=o.evidence_quote,
        evidence_start=o.evidence_start,
        evidence_end=o.evidence_end,
        page=o.page,
        source=o.source,
        latest_start=it.latest_start,
        slack_days=it.slack_days,
        risk=it.risk,
        critical=it.critical,
        depends_on=it.depends_on,
        category_id=o.category_id,
        category_source=o.category_source,
    )


async def _bump(s: AsyncSession, workspace_id: uuid.UUID) -> None:
    await s.execute(
        update(Workspace)
        .where(Workspace.id == workspace_id)
        .values(index_version=Workspace.index_version + 1)
    )


@router.get("/plan", response_model=PlanOut)
async def get_plan(
    access: WorkspaceDep,
    include_done: bool = False,
    as_of: date | None = Query(default=None, description="Override 'today' (demo, what-if)"),
    categories: str | None = Query(
        default=None,
        max_length=2000,
        description="Only these categories: comma-separated ids, 'none' = unsorted",
    ),
) -> PlanOut:
    today = as_of or local_today(access.timezone)
    selected = parse_filter(categories)
    async with scoped_session(access.workspace_id) as s:
        plan = await build_plan(s, access.workspace_id, today, include_done=include_done, categories=selected)
        obs = {
            o.id: o
            for o in (
                await s.execute(select(Obligation).where(Obligation.workspace_id == access.workspace_id))
            )
            .scalars()
            .all()
        }
    names = await member_names(access.workspace_id)
    items = [_out(it, obs[it.id], names) for it in plan.items if it.id in obs]
    focus = [it.id for it in this_week(plan)]
    stats = {
        "open": sum(1 for i in items if i.status == "open"),
        "overdue": sum(1 for i in items if i.risk == "overdue"),
        "high_risk": sum(1 for i in items if i.risk == "high"),
        "due_14_days": sum(
            1 for i in items if i.due_date and today <= i.due_date <= today + timedelta(days=14)
        ),
        "conflicts": len(plan.conflicts),
    }
    return PlanOut(
        today=today,
        obligations=items,
        conflicts=[
            ConflictOut(**{**c.__dict__, "message": conflict_message(c.message, access.user.language)})
            for c in plan.conflicts
        ],
        critical_path=plan.critical_path,
        focus=focus,
        engine=plan.engine,
        stats=stats,
    )


@router.get("/digest", response_model=DigestOut)
async def get_digest(
    access: WorkspaceDep,
    horizon_days: int = Query(default=7, ge=1, le=90, description="Days ahead for 'due this week'"),
    categories: str | None = Query(default=None, max_length=2000, description="Same filter as /plan"),
) -> DigestOut:
    today = local_today(access.timezone)
    selected = parse_filter(categories)
    async with scoped_session(access.workspace_id) as s:
        plan = await build_plan(s, access.workspace_id, today, categories=selected)
    digest = build_digest(plan, horizon_days=horizon_days)
    lang = access.user.language
    sections = DigestSectionsOut(
        overdue=[DigestItemOut(**item.__dict__) for item in digest.overdue],
        start_today=[DigestItemOut(**item.__dict__) for item in digest.start_today],
        due_this_week=[DigestItemOut(**item.__dict__) for item in digest.due_this_week],
        conflicts=[
            ConflictOut(**{**c.__dict__, "message": conflict_message(c.message, lang)})
            for c in digest.conflicts
        ],
    )
    return DigestOut(
        headline=digest_headline(digest.headline, lang),
        sections=sections,
        text=render_text(digest, lang),
        html=render_html(digest, lang),
    )


@router.post("/obligations", response_model=ObligationOut, status_code=201)
async def create_obligation(access: WorkspaceDep, body: ObligationCreate) -> ObligationOut:
    access.require_write()
    async with scoped_session(access.workspace_id) as s:
        category_id, category_source = await _category_for_new(s, access.workspace_id, body)
        o = Obligation(
            workspace_id=access.workspace_id,
            title=body.title,
            kind=body.kind,
            due_date=body.due_date,
            duration_days=body.duration_days,
            source="user",
            confidence=1.0,
            fingerprint=uuid.uuid4().hex,
            category_id=category_id,
            category_source=category_source,
        )
        s.add(o)
        await s.flush()
        await s.refresh(o)
        it = PlannedItem(o.id, o.title, o.kind, o.due_date, o.duration_days, o.status, None, None, "", 1.0)
        return _out(it, o)


@router.patch("/obligations/{obligation_id}", response_model=ObligationOut)
async def patch_obligation(
    access: WorkspaceDep, obligation_id: uuid.UUID, body: ObligationPatch
) -> ObligationOut:
    access.require_write()
    async with scoped_session(access.workspace_id) as s:
        o = await s.get(Obligation, obligation_id)
        if o is None or o.workspace_id != access.workspace_id:
            raise NotFound("Obligation not found")
        changes = body.model_dump(exclude_unset=True)
        names = await member_names(access.workspace_id)
        if changes.get("assignee_id") is not None and changes["assignee_id"] not in names:
            raise Conflict("The assignee must be a member of this workspace", code="not_a_member")
        if "category_id" in changes:
            category_id = changes.pop("category_id")
            if category_id is not None:
                c = await s.get(Category, category_id)
                if c is None or c.workspace_id != access.workspace_id:
                    raise NotFound("Category not found")
            await pin(s, access.workspace_id, o, category_id)
        for field, value in changes.items():
            setattr(o, field, value)
        await s.flush()
        name = (await s.get(Document, o.document_id)).filename if o.document_id else None  # type: ignore[union-attr]
        it = PlannedItem(
            o.id,
            o.title,
            o.kind,
            o.due_date,
            o.duration_days,
            o.status,
            o.document_id,
            name,
            o.evidence_quote,
            o.confidence,
        )
        return _out(it, o, names)


async def _category_for_new(
    s: AsyncSession, workspace_id: uuid.UUID, body: ObligationCreate
) -> tuple[uuid.UUID | None, str | None]:
    if body.category_id is not None:
        c = await s.get(Category, body.category_id)
        if c is None or c.workspace_id != workspace_id:
            raise NotFound("Category not found")
        return c.id, "user"
    cats = (
        await s.execute(
            select(Category).where(Category.workspace_id == workspace_id).order_by(Category.position)
        )
    ).scalars()
    by_name = {c.name: c.id for c in cats}
    name = rule_category(list(by_name), title=body.title, kind=body.kind, quote="", filename="", amount=None)
    return (by_name[name], "rule") if name else (None, None)


@router.post("/edges", status_code=201)
async def add_edge(access: WorkspaceDep, body: EdgeIn) -> dict[str, str]:
    access.require_write()
    if body.from_id == body.to_id:
        raise Conflict("An obligation cannot depend on itself")
    async with scoped_session(access.workspace_id) as s:
        found = (
            await s.execute(
                select(Obligation.id).where(
                    Obligation.workspace_id == access.workspace_id,
                    Obligation.id.in_([body.from_id, body.to_id]),
                )
            )
        ).all()
        if len(found) != 2:
            raise NotFound("Obligation not found")
        s.add(
            ObligationEdge(
                workspace_id=access.workspace_id,
                from_id=body.from_id,
                to_id=body.to_id,
                reason="added by user",
                source="user",
            )
        )
    return {"status": "created"}


@router.delete("/edges", status_code=204)
async def remove_edge(access: WorkspaceDep, from_id: uuid.UUID, to_id: uuid.UUID) -> None:
    access.require_write()
    async with scoped_session(access.workspace_id) as s:
        await s.execute(
            delete(ObligationEdge).where(
                ObligationEdge.workspace_id == access.workspace_id,
                ObligationEdge.from_id == from_id,
                ObligationEdge.to_id == to_id,
            )
        )


@router.get("/search")
async def search_documents(
    access: WorkspaceDep, q: str = Query(min_length=1, max_length=500), k: int = Query(default=8, ge=1, le=20)
) -> list[dict[str, object]]:
    """Hybrid (BM25 + vector, RRF, MMR) search over this workspace's documents."""
    from papertrail.retrieval.service import search

    async with scoped_session(access.workspace_id) as s:
        hits = await search(s, access.workspace_id, q, k=k)
    return [
        {
            "document_id": str(h.document_id),
            "filename": h.filename,
            "page": h.page,
            "start": h.start,
            "end": h.end,
            "text": h.text,
            "score": round(h.score, 5),
        }
        for h in hits
    ]


@router.get("/graph")
async def get_graph(
    access: WorkspaceDep,
    categories: str | None = Query(default=None, max_length=2000, description="Same filter as /plan"),
) -> dict[str, object]:
    """Context graph: documents, obligations, entities and how they connect."""
    today = local_today(access.timezone)
    selected = parse_filter(categories)
    async with scoped_session(access.workspace_id) as s:
        plan = await build_plan(s, access.workspace_id, today, categories=selected)
        docs = (
            await s.execute(
                select(Document.id, Document.filename, Document.status).where(
                    Document.workspace_id == access.workspace_id
                )
            )
        ).all()
        ents = (
            await s.execute(
                select(Entity.id, Entity.name, Entity.kind).where(Entity.workspace_id == access.workspace_id)
            )
        ).all()
        mentions = (
            await s.execute(
                select(EntityMention.entity_id, EntityMention.document_id)
                .where(EntityMention.workspace_id == access.workspace_id)
                .distinct()
            )
        ).all()
    if selected is not None:
        # A filtered graph shows only the documents behind the selected items, and what those documents mention.
        shown = {it.document_id for it in plan.items if it.document_id}
        docs = [d for d in docs if d.id in shown]
        mentions = [m for m in mentions if m.document_id in shown]
    nodes: list[dict[str, object]] = [
        {"id": str(d.id), "type": "document", "label": d.filename} for d in docs
    ]
    nodes += [
        {
            "id": str(it.id),
            "type": "obligation",
            "label": it.title,
            "kind": it.kind,
            "risk": it.risk,
            "due": it.due_date.isoformat() if it.due_date else None,
            "critical": it.critical,
            "category_id": str(it.category_id) if it.category_id else None,
        }
        for it in plan.items
    ]
    linked_entities = {m.entity_id for m in mentions}
    nodes += [
        {"id": str(e.id), "type": "entity", "label": e.name, "kind": e.kind}
        for e in ents
        if e.id in linked_entities
    ]
    edges: list[dict[str, object]] = []
    for it in plan.items:
        if it.document_id:
            edges.append({"source": str(it.document_id), "target": str(it.id), "type": "states"})
        edges += [{"source": str(d), "target": str(it.id), "type": "depends_on"} for d in it.depends_on]
    edges += [
        {"source": str(m.entity_id), "target": str(m.document_id), "type": "mentions"} for m in mentions
    ]
    for c in plan.conflicts:
        ids = c.obligation_ids
        edges += [
            {"source": str(a), "target": str(b), "type": "conflicts", "message": c.message}
            for a, b in itertools.pairwise(ids)
        ]
    return {"nodes": nodes, "edges": edges}


def ics_calendar(
    obligations: list[Obligation], tz: str, *, name: str | None = None, titles: dict[str, str] | None = None
) -> str:
    """titles: optional display title per original title (e.g. "中文 · English" for a Chinese reader)."""
    now = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//BeagleDocs//EN", "CALSCALE:GREGORIAN"]
    if name:
        safe = name.replace("\\", "\\\\").replace(",", "\\,").replace(";", r"\;").replace("\n", " ")[:120]
        lines += [f"X-WR-CALNAME:{safe}", "REFRESH-INTERVAL;VALUE=DURATION:PT6H", "X-PUBLISHED-TTL:PT6H"]
    for o in obligations:
        if o.due_date is None:
            continue
        title = (
            (titles or {})
            .get(o.title, o.title)
            .replace("\\", "\\\\")
            .replace(",", "\\,")
            .replace(";", r"\;")
            .replace("\n", " ")
        )
        quote = (
            (o.evidence_quote or "")[:400]
            .replace("\\", "\\\\")
            .replace(",", "\\,")
            .replace(";", r"\;")
            .replace("\n", " ")
        )
        lines += [
            "BEGIN:VEVENT",
            f"UID:{o.id}@papertrail",
            f"DTSTAMP:{now}",
            f"DTSTART;VALUE=DATE:{o.due_date.strftime('%Y%m%d')}",
            f"DTEND;VALUE=DATE:{(o.due_date + timedelta(days=1)).strftime('%Y%m%d')}",
            f"SUMMARY:{title}",
            f"DESCRIPTION:{quote}",
            "BEGIN:VALARM",
            "TRIGGER:-P3D",
            "ACTION:DISPLAY",
            f"DESCRIPTION:{title}",
            "END:VALARM",
            "END:VEVENT",
        ]
    lines.append("END:VCALENDAR")
    return "\r\n".join(lines) + "\r\n"


@router.get("/calendar.ics")
async def calendar(access: WorkspaceDep) -> Response:
    async with scoped_session(access.workspace_id) as s:
        obs = (
            (
                await s.execute(
                    select(Obligation).where(
                        Obligation.workspace_id == access.workspace_id, Obligation.status == "open"
                    )
                )
            )
            .scalars()
            .all()
        )
    return Response(
        ics_calendar(list(obs), access.timezone),
        media_type="text/calendar",
        headers={"Content-Disposition": 'attachment; filename="papertrail.ics"'},
    )
