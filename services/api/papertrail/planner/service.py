"""Obligation planning on top of ptcore.analyze: order, float, critical path, conflicts, risk, weekly plan."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from papertrail import engine
from papertrail.db.models import Document, Obligation, ObligationEdge
from papertrail.temporal import from_day, to_day

WINDOW_DAYS = 7
CAPACITY_DAYS = 5  # realistic focused work-days per week alongside classes


@dataclass
class PlannedItem:
    id: uuid.UUID
    title: str
    kind: str
    due_date: date | None
    duration_days: int
    status: str
    document_id: uuid.UUID | None
    document_name: str | None
    evidence_quote: str
    confidence: float
    latest_start: date | None = None
    slack_days: int | None = None
    risk: str = "none"  # none | low | medium | high | overdue
    critical: bool = False
    depends_on: list[uuid.UUID] = field(default_factory=list)
    category_id: uuid.UUID | None = None


@dataclass
class ConflictView:
    kind: str
    message: str
    obligation_ids: list[uuid.UUID]
    day: date | None
    severity: str
    category_ids: list[uuid.UUID | None] = field(default_factory=list)  # categories it touches, in order


@dataclass
class Plan:
    today: date
    items: list[PlannedItem]
    conflicts: list[ConflictView]
    critical_path: list[uuid.UUID]
    cycles: list[list[uuid.UUID]]
    engine: str


def _risk(slack: int | None, due: date | None, today: date, status: str) -> str:
    if status != "open":
        return "none"
    if due is not None and due < today:
        return "overdue"
    if slack is None:
        return "none"
    if slack < 0:
        return "high"
    if slack <= 3:
        return "medium"
    if slack <= 10:
        return "low"
    return "none"


async def build_plan(
    session: AsyncSession,
    workspace_id: uuid.UUID,
    today: date,
    overrides: dict[uuid.UUID, date] | None = None,
    include_done: bool = False,
    categories: set[uuid.UUID | None] | None = None,
) -> Plan:
    """categories: only plan for obligations in these categories (None in the set = unsorted items).
    Work that a selected item depends on is still counted, whatever its category, so a filter can never make an
    impossible chain look feasible; conflicts are reported when they involve at least one selected item."""
    q = (
        select(Obligation, Document.filename)
        .outerjoin(Document, Document.id == Obligation.document_id)
        .where(Obligation.workspace_id == workspace_id)
    )
    if not include_done:
        q = q.where(Obligation.status == "open")
    rows = (await session.execute(q)).all()
    obligations = {o.id: (o, name) for o, name in rows}
    edges = [
        (f, t)
        for f, t in (
            await session.execute(
                select(ObligationEdge.from_id, ObligationEdge.to_id).where(
                    ObligationEdge.workspace_id == workspace_id
                )
            )
        ).all()
        if f in obligations and t in obligations
    ]
    selected: set[uuid.UUID] | None = None
    if categories is not None:
        selected = {oid for oid, (o, _) in obligations.items() if o.category_id in categories}
        prerequisites: dict[uuid.UUID, list[uuid.UUID]] = {}
        for f, t in edges:
            prerequisites.setdefault(t, []).append(f)
        keep, stack = set(selected), list(selected)
        while stack:
            for f in prerequisites.get(stack.pop(), []):
                if f not in keep:
                    keep.add(f)
                    stack.append(f)
        obligations = {oid: v for oid, v in obligations.items() if oid in keep}
        edges = [(f, t) for f, t in edges if f in keep and t in keep]

    ids = list(obligations)
    num = {oid: i for i, oid in enumerate(ids)}
    nodes: list[tuple[int, int, int | None]] = []
    for oid in ids:
        o, _ = obligations[oid]
        due = (overrides or {}).get(oid, o.due_date)
        nodes.append((num[oid], o.duration_days, to_day(due) if due else None))
    result: dict[str, Any] = engine.analyze(
        nodes, [(num[f], num[t]) for f, t in edges], to_day(today), WINDOW_DAYS, CAPACITY_DAYS
    )
    latest = {n: v for n, v in result["latest_start"]}
    slack = {n: v for n, v in result["slack"]}
    critical = set(result["critical_path"])
    deps: dict[uuid.UUID, list[uuid.UUID]] = {}
    for f, t in edges:
        deps.setdefault(t, []).append(f)

    items: list[PlannedItem] = []
    for oid in ids:
        o, name = obligations[oid]
        n = num[oid]
        due = (overrides or {}).get(oid, o.due_date)
        s = slack.get(n)
        items.append(
            PlannedItem(
                id=oid,
                title=o.title,
                kind=o.kind,
                due_date=due,
                duration_days=o.duration_days,
                status=o.status,
                document_id=o.document_id,
                document_name=name,
                evidence_quote=o.evidence_quote,
                confidence=o.confidence,
                latest_start=from_day(latest[n]) if n in latest else None,
                slack_days=s,
                risk=_risk(s, due, today, o.status),
                critical=n in critical and s is not None and s <= 7,
                depends_on=deps.get(oid, []),
                category_id=o.category_id,
            )
        )
    if selected is not None:
        items = [it for it in items if it.id in selected]
    items.sort(key=lambda it: (it.due_date is None, it.due_date or date.max, it.title))

    by_num = {num[oid]: oid for oid in ids}
    titles = {oid: obligations[oid][0].title for oid in ids}
    conflicts: list[ConflictView] = []
    # Infeasible nodes on one dependency chain are one problem: report the chain once.
    infeasible = {by_num[c["nodes"][0]]: c for c in result["conflicts"] if c["kind"] == "infeasible"}
    parent = {oid: oid for oid in infeasible}

    def find(x: uuid.UUID) -> uuid.UUID:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for f, t in edges:
        if f in parent and t in parent:
            parent[find(f)] = find(t)
    groups: dict[uuid.UUID, list[uuid.UUID]] = {}
    position = {by_num[n]: i for i, n in enumerate(result["order"])}
    for oid in infeasible:
        groups.setdefault(find(oid), []).append(oid)
    for members in groups.values():
        members.sort(key=lambda m: position.get(m, 0))
        short = -min(infeasible[m]["value"] for m in members)
        last = members[-1]
        if len(members) == 1:
            msg = (
                f"“{titles[last]}” can't be finished in time: it needed to start {short} day(s) ago, "
                "counting the work that must happen first."
            )
        else:
            chain = " → ".join(f"“{titles[m]}”" for m in members)
            msg = f"This chain can't make its deadline: {chain}. It is {short} day(s) short."
        day = from_day(infeasible[last]["day"])
        conflicts.append(ConflictView("infeasible", msg, members, day, "high"))
    for c in result["conflicts"]:
        oids = [by_num[n] for n in c["nodes"]]
        if c["kind"] == "infeasible":
            continue
        if c["kind"] == "order":
            msg = (
                f"“{titles[oids[0]]}” is due {c['value']} day(s) after “{titles[oids[1]]}”, "
                f"but has to be done first."
            )
            sev = "high"
        else:
            msg = (
                f"{len(oids)} obligations need {c['value']} days of work in the week starting "
                f"{from_day(c['day']).strftime('%b %d')}; that is more than {CAPACITY_DAYS} focused days."
            )
            sev = "medium"
        conflicts.append(ConflictView(c["kind"], msg, oids, from_day(c["day"]), sev))
    category_of = {oid: obligations[oid][0].category_id for oid in ids}
    for cv in conflicts:
        cv.category_ids = list(dict.fromkeys(category_of[m] for m in cv.obligation_ids))
    if selected is not None:
        conflicts = [cv for cv in conflicts if any(m in selected for m in cv.obligation_ids)]
    return Plan(
        today=today,
        items=items,
        conflicts=conflicts,
        critical_path=[by_num[n] for n in result["critical_path"]],
        cycles=[[by_num[n] for n in cyc] for cyc in result["cycles"]],
        engine=engine.BACKEND,
    )


def this_week(plan: Plan, days: int = 14) -> list[PlannedItem]:
    """What to work on now: anything overdue, due soon, or whose latest start falls inside the horizon."""
    horizon = plan.today + timedelta(days=days)
    picked = [
        it
        for it in plan.items
        if it.status == "open"
        and (
            it.risk in ("overdue", "high")
            or (it.due_date and it.due_date <= horizon)
            or (it.latest_start and it.latest_start <= horizon)
        )
    ]
    rank = {"overdue": 0, "high": 1, "medium": 2, "low": 3, "none": 4}
    return sorted(picked, key=lambda it: (rank[it.risk], it.latest_start or it.due_date or date.max))
