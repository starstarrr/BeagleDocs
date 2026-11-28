"""Cross-document dependency inference ("universal context").

Documents about the same program (same scholarship, same co-op employer…) are connected: the loose ends of
one document (items nothing else depends on) feed the main deadline of the other. Example: a professor's
email saying a reference letter needs three weeks becomes a prerequisite of the scholarship application
deadline from the application guide, so the planner can see the letter will be late.
"""

from __future__ import annotations

import re
import uuid
from collections import defaultdict

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from papertrail.db.models import Entity, EntityMention, Obligation, ObligationEdge

_MAIN = re.compile(r"applica|submi|deadline", re.I)


def _reaches(edges: dict[uuid.UUID, set[uuid.UUID]], src: uuid.UUID, dst: uuid.UUID) -> bool:
    stack, seen = [src], set()
    while stack:
        n = stack.pop()
        if n == dst:
            return True
        if n in seen:
            continue
        seen.add(n)
        stack.extend(edges.get(n, ()))
    return False


async def link_documents(session: AsyncSession, workspace_id: uuid.UUID, document_id: uuid.UUID) -> int:
    rows = (
        await session.execute(
            select(EntityMention.document_id, Entity.normalized, Entity.name)
            .join(Entity, Entity.id == EntityMention.entity_id)
            .where(EntityMention.workspace_id == workspace_id, Entity.kind == "program")
        )
    ).all()
    programs_of: dict[uuid.UUID, dict[str, str]] = defaultdict(dict)
    for doc, norm, name in rows:
        programs_of[doc][norm] = name
    mine = programs_of.get(document_id, {})
    partners = {
        d: set(p) & set(mine) for d, p in programs_of.items() if d != document_id and set(p) & set(mine)
    }
    if not partners:
        return 0

    obs = (
        (
            await session.execute(
                select(Obligation).where(Obligation.workspace_id == workspace_id, Obligation.status == "open")
            )
        )
        .scalars()
        .all()
    )
    edge_rows = (
        await session.execute(
            select(ObligationEdge.from_id, ObligationEdge.to_id).where(
                ObligationEdge.workspace_id == workspace_id
            )
        )
    ).all()
    out_edges: dict[uuid.UUID, set[uuid.UUID]] = defaultdict(set)
    for f, t in edge_rows:
        out_edges[f].add(t)
    by_doc: dict[uuid.UUID, list[Obligation]] = defaultdict(list)
    for o in obs:
        if o.document_id:
            by_doc[o.document_id].append(o)

    def main_deadline(doc: uuid.UUID) -> Obligation | None:
        cands = [
            o for o in by_doc[doc] if o.kind == "deadline" and o.due_date and _MAIN.search(o.evidence_quote)
        ]
        return min(cands, key=lambda o: o.due_date) if cands else None  # type: ignore[arg-type,return-value]

    def sinks(doc: uuid.UUID) -> list[Obligation]:
        return [
            o
            for o in by_doc[doc]
            if not out_edges.get(o.id) and o.kind in ("task", "deadline", "requirement")
        ]

    added = 0
    for partner, shared in partners.items():
        for src_doc, dst_doc in ((document_id, partner), (partner, document_id)):
            target = main_deadline(dst_doc)
            if target is None:
                continue
            for o in sinks(src_doc):
                if o.id == target.id or (o.due_date and target.due_date and o.due_date > target.due_date):
                    continue
                if _reaches(out_edges, target.id, o.id):  # would create a cycle
                    continue
                name = mine.get(next(iter(shared)), "")
                await session.execute(
                    insert(ObligationEdge)
                    .values(
                        id=uuid.uuid4(),
                        workspace_id=workspace_id,
                        from_id=o.id,
                        to_id=target.id,
                        reason=f"same program: {name}"[:300],
                        source="linker",
                    )
                    .on_conflict_do_nothing()
                )
                out_edges[o.id].add(target.id)
                added += 1
    return added
