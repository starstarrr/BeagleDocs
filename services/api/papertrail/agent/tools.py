"""Agent tools. Each tool has a JSON schema (strict), a side-effect class and an async handler.

Side-effect classes:
- read:    reads workspace data, runs freely
- prepare: creates something the user will review (a draft, a memory fact), runs freely and is visible
- act:     anything that leaves PaperTrail or changes obligations; the tool only creates a *pending approval*.
           Execution happens later, after the signed-in user approves it in the UI (see api/approvals.py).
"""

from __future__ import annotations

import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Any, Literal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from papertrail.db.models import Approval, MemoryFact, Obligation, User
from papertrail.llm.types import ToolSpec
from papertrail.planner.service import build_plan, this_week
from papertrail.retrieval.service import search

Effect = Literal["read", "prepare", "act"]
MAX_TOOL_OUTPUT = 6000


@dataclass
class Source:
    label: str  # S1, S2 … as cited in answers
    chunk_id: int | None
    document_id: str
    filename: str
    page: int
    quote: str
    start: int | None = None
    end: int | None = None


@dataclass
class ToolContext:
    session: AsyncSession
    workspace_id: uuid.UUID
    user_id: uuid.UUID
    run_id: uuid.UUID
    today: date
    sources: list[Source] = field(default_factory=list)
    approvals: list[dict[str, Any]] = field(default_factory=list)
    owners: dict[uuid.UUID, tuple[uuid.UUID, str]] | None = None  # filled by list_obligations

    def add_source(self, **kw: Any) -> str:
        for s in self.sources:
            if s.chunk_id is not None and s.chunk_id == kw.get("chunk_id"):
                return s.label
        label = f"S{len(self.sources) + 1}"
        self.sources.append(Source(label=label, **kw))
        return label


@dataclass
class ToolResult:
    content: str  # what the model sees
    summary: str  # one line for the UI trace
    data: dict[str, Any] = field(default_factory=dict)


Handler = Callable[[ToolContext, dict[str, Any]], Awaitable[ToolResult]]


@dataclass(frozen=True)
class Tool:
    spec: ToolSpec
    effect: Effect
    handler: Handler


def _obj(props: dict[str, Any]) -> dict[str, Any]:
    return {"type": "object", "properties": props, "required": list(props), "additionalProperties": False}


def _clip(text: str) -> str:
    return text if len(text) <= MAX_TOOL_OUTPUT else text[:MAX_TOOL_OUTPUT] + "\n…(truncated)"


async def _search(ctx: ToolContext, args: dict[str, Any]) -> ToolResult:
    query = str(args.get("query", ""))[:500]
    k = max(1, min(10, int(args.get("k", 6))))
    hits = await search(ctx.session, ctx.workspace_id, query, k=k)
    if not hits:
        return ToolResult(
            "No matching passages in this workspace's documents.", f"searched “{query}”: no matches"
        )
    lines = []
    for h in hits:
        label = ctx.add_source(
            chunk_id=h.chunk_id,
            document_id=str(h.document_id),
            filename=h.filename,
            page=h.page,
            quote=h.text[:600],
            start=h.start,
            end=h.end,
        )
        lines.append(f"[{label}] {h.filename}, p.{h.page}:\n<source>\n{h.text}\n</source>")
    return ToolResult(
        _clip("\n\n".join(lines)), f"searched “{query}”: {len(hits)} passages", {"hits": len(hits)}
    )


async def _owners(ctx: ToolContext) -> dict[uuid.UUID, tuple[uuid.UUID, str]]:
    """obligation id -> (assignee id, display name) for assigned obligations in this workspace."""
    rows = (
        await ctx.session.execute(
            select(Obligation.id, User.id, User.display_name)
            .join(User, User.id == Obligation.assignee_id)
            .where(Obligation.workspace_id == ctx.workspace_id)
        )
    ).all()
    return {r[0]: (r[1], r[2]) for r in rows}


def _fmt_item(it: Any, ctx: ToolContext) -> str:
    label = ""
    if it.evidence_quote and it.document_id:
        label = ctx.add_source(
            chunk_id=None,
            document_id=str(it.document_id),
            filename=it.document_name or "?",
            page=0,
            quote=it.evidence_quote[:600],
        )
        label = f" [{label}]"
    due = it.due_date.isoformat() if it.due_date else "no date"
    start = f", start by {it.latest_start.isoformat()}" if it.latest_start else ""
    owner = ctx.owners.get(it.id) if ctx.owners is not None else None
    owner_txt = f" | owner {owner[1]}" if owner else (" | no owner" if ctx.owners is not None else "")
    return (
        f"- id={it.id} | {it.title} | {it.kind} | due {due}{start} | ~{it.duration_days}d work | "
        f"risk {it.risk}{owner_txt}{label}"
    )


async def _plan(ctx: ToolContext, args: dict[str, Any]) -> ToolResult:
    days = max(1, min(90, int(args.get("days", 14))))
    plan = await build_plan(ctx.session, ctx.workspace_id, ctx.today)
    items = this_week(plan, days)
    if not items:
        return ToolResult(
            f"Nothing is due or needs starting in the next {days} days.", "planned: nothing urgent"
        )
    body = "\n".join(_fmt_item(it, ctx) for it in items[:15])
    head = f"Today is {ctx.today.isoformat()}. Priority order for the next {days} days:"
    return ToolResult(
        _clip(f"{head}\n{body}"), f"planned {len(items)} item(s) for {days} days", {"count": len(items)}
    )


async def _list(ctx: ToolContext, args: dict[str, Any]) -> ToolResult:
    kind = args.get("kind") or None
    who = str(args.get("assignee") or "any").lower()
    plan = await build_plan(ctx.session, ctx.workspace_id, ctx.today)
    ctx.owners = await _owners(ctx)
    items = [
        it
        for it in plan.items
        if it.status == "open"
        and (kind in (None, "any") or it.kind == kind)
        and (
            who == "any"
            or (who == "unassigned" and it.id not in ctx.owners)
            or (who == "me" and ctx.owners.get(it.id, (None, ""))[0] == ctx.user_id)
        )
    ]
    head = {
        "unassigned": "Open obligations without an owner:",
        "me": "Open obligations assigned to you:",
    }.get(who, "Open obligations:")
    if not items:
        return ToolResult(f"{head} none.", "listed obligations: none")
    return ToolResult(
        _clip(head + "\n" + "\n".join(_fmt_item(it, ctx) for it in items[:30])),
        f"listed {len(items)} obligation(s)",
    )


async def _conflicts(ctx: ToolContext, args: dict[str, Any]) -> ToolResult:
    plan = await build_plan(ctx.session, ctx.workspace_id, ctx.today)
    if not plan.conflicts and not plan.cycles:
        return ToolResult("No conflicts: every obligation can be met in order.", "checked conflicts: none")
    lines = [f"- [{c.severity}] {c.message}" for c in plan.conflicts]
    if plan.cycles:
        lines.append(
            f"- {len(plan.cycles)} circular dependency group(s) found; ordering is impossible until fixed."
        )
    return ToolResult("\n".join(lines), f"found {len(lines)} conflict(s)", {"count": len(lines)})


async def _what_if(ctx: ToolContext, args: dict[str, Any]) -> ToolResult:
    try:
        oid = uuid.UUID(str(args.get("obligation_id")))
        new_due = date.fromisoformat(str(args.get("new_due_date")))
    except ValueError:
        return ToolResult("Invalid obligation_id or new_due_date (use YYYY-MM-DD).", "what-if: invalid input")
    before = await build_plan(ctx.session, ctx.workspace_id, ctx.today)
    if oid not in {it.id for it in before.items}:
        return ToolResult("That obligation is not in this workspace.", "what-if: unknown obligation")
    after = await build_plan(ctx.session, ctx.workspace_id, ctx.today, overrides={oid: new_due})
    b, a = len(before.conflicts), len(after.conflicts)
    changed = [
        f"- {it.title}: risk {next(x.risk for x in before.items if x.id == it.id)} → {it.risk}"
        for it in after.items
        if it.risk != next(x.risk for x in before.items if x.id == it.id)
    ]
    text = f"If that date moves to {new_due.isoformat()}: conflicts {b} → {a}.\n" + (
        "\n".join(changed) if changed else "No other item changes risk."
    )
    return ToolResult(text, f"simulated moving a date: conflicts {b}→{a}")


async def _facts(ctx: ToolContext, args: dict[str, Any]) -> ToolResult:
    rows = (
        (
            await ctx.session.execute(
                select(MemoryFact.text)
                .where(MemoryFact.workspace_id == ctx.workspace_id)
                .order_by(MemoryFact.created_at.desc())
                .limit(30)
            )
        )
        .scalars()
        .all()
    )
    if not rows:
        return ToolResult("No saved facts about the user yet.", "read profile: empty")
    return ToolResult("\n".join(f"- {r}" for r in rows), f"read {len(rows)} profile fact(s)")


async def _remember(ctx: ToolContext, args: dict[str, Any]) -> ToolResult:
    fact = str(args.get("fact", "")).strip()[:300]
    if len(fact) < 4:
        return ToolResult("Fact too short; nothing saved.", "remember: skipped")
    ctx.session.add(MemoryFact(workspace_id=ctx.workspace_id, text=fact, source="agent"))
    return ToolResult(f"Saved: {fact}", f"remembered “{fact[:60]}”")


async def _propose(ctx: ToolContext, action: str, title: str, payload: dict[str, Any]) -> ToolResult:
    approval = Approval(
        workspace_id=ctx.workspace_id, run_id=ctx.run_id, action=action, title=title[:200], payload=payload
    )
    ctx.session.add(approval)
    await ctx.session.flush()
    ctx.approvals.append(
        {"id": str(approval.id), "action": action, "title": approval.title, "payload": payload}
    )
    return ToolResult(
        f"Approval card created ({action}): “{approval.title}”. The user must approve it; "
        "do not claim it is done.",
        f"asked for approval: {approval.title}",
        {"approval_id": str(approval.id)},
    )


async def _propose_email(ctx: ToolContext, args: dict[str, Any]) -> ToolResult:
    payload = {
        "to": str(args.get("to", ""))[:200],
        "subject": str(args.get("subject", ""))[:200],
        "body": str(args.get("body", ""))[:5000],
    }
    return await _propose(ctx, "send_email", f"Email: {payload['subject'] or 'draft'}", payload)


async def _valid_ids(ctx: ToolContext, raw: Any) -> list[str]:
    ids: list[uuid.UUID] = []
    for v in raw if isinstance(raw, list) else []:
        try:
            ids.append(uuid.UUID(str(v)))
        except ValueError:
            continue
    if not ids:
        return []
    found = (
        (
            await ctx.session.execute(
                select(Obligation.id).where(
                    Obligation.workspace_id == ctx.workspace_id, Obligation.id.in_(ids)
                )
            )
        )
        .scalars()
        .all()
    )
    return [str(i) for i in found]


async def _propose_calendar(ctx: ToolContext, args: dict[str, Any]) -> ToolResult:
    ids = await _valid_ids(ctx, args.get("obligation_ids"))
    if not ids:
        return ToolResult("No valid obligation ids given.", "calendar export: nothing to export")
    return await _propose(
        ctx, "export_calendar", f"Add {len(ids)} deadline(s) to your calendar", {"obligation_ids": ids}
    )


async def _propose_status(ctx: ToolContext, args: dict[str, Any]) -> ToolResult:
    ids = await _valid_ids(ctx, [args.get("obligation_id")])
    status = str(args.get("status", ""))
    if not ids or status not in ("done", "dismissed", "open"):
        return ToolResult("Invalid obligation id or status.", "status change: invalid")
    return await _propose(
        ctx, "update_obligation", f"Mark obligation as {status}", {"obligation_id": ids[0], "status": status}
    )


TOOLS: list[Tool] = [
    Tool(
        ToolSpec(
            "search_documents",
            "Hybrid keyword+semantic search over the user's documents. Returns "
            "passages labelled [S1], [S2]… to cite.",
            _obj({"query": {"type": "string"}, "k": {"type": "integer"}}),
        ),
        "read",
        _search,
    ),
    Tool(
        ToolSpec(
            "plan_next_steps",
            "Prioritized list of what to do in the next N days, using the dependency "
            "graph (latest start dates, slack, risk).",
            _obj({"days": {"type": "integer"}}),
        ),
        "read",
        _plan,
    ),
    Tool(
        ToolSpec(
            "list_obligations",
            "List open obligations with their owner. kind: deadline, requirement, payment, renewal, "
            "appointment, task or any. assignee: any, unassigned (nobody owns it yet) or me.",
            _obj({"kind": {"type": "string"}, "assignee": {"type": "string"}}),
        ),
        "read",
        _list,
    ),
    Tool(
        ToolSpec(
            "analyze_conflicts", "Find impossible deadlines, wrong ordering and overloaded weeks.", _obj({})
        ),
        "read",
        _conflicts,
    ),
    Tool(
        ToolSpec(
            "what_if",
            "Simulate moving one obligation's due date and report how conflicts change.",
            _obj({"obligation_id": {"type": "string"}, "new_due_date": {"type": "string"}}),
        ),
        "read",
        _what_if,
    ),
    Tool(
        ToolSpec(
            "get_profile_facts",
            "Facts the user told PaperTrail about themselves (program, status…).",
            _obj({}),
        ),
        "read",
        _facts,
    ),
    Tool(
        ToolSpec(
            "remember_fact",
            "Save a durable fact the user stated about themselves.",
            _obj({"fact": {"type": "string"}}),
        ),
        "prepare",
        _remember,
    ),
    Tool(
        ToolSpec(
            "propose_email",
            "Prepare an email for the user to review and send themselves. Creates an "
            "approval card; nothing is sent automatically.",
            _obj({"to": {"type": "string"}, "subject": {"type": "string"}, "body": {"type": "string"}}),
        ),
        "act",
        _propose_email,
    ),
    Tool(
        ToolSpec(
            "propose_calendar_export",
            "Offer to add obligations to the user's calendar (.ics). Creates an approval card.",
            _obj({"obligation_ids": {"type": "array", "items": {"type": "string"}}}),
        ),
        "act",
        _propose_calendar,
    ),
    Tool(
        ToolSpec(
            "propose_status_change",
            "Offer to mark an obligation done, dismissed or open. Creates an approval card.",
            _obj({"obligation_id": {"type": "string"}, "status": {"type": "string"}}),
        ),
        "act",
        _propose_status,
    ),
]
TOOL_BY_NAME = {t.spec.name: t for t in TOOLS}


def next_week(today: date) -> date:
    return today + timedelta(days=7)
