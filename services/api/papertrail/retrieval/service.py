"""Hybrid retrieval over one workspace: BM25 + vectors (ptcore) fused with RRF, diversified with MMR.

Each API replica keeps per-workspace indexes in an LRU cache. A workspace's `index_version` is bumped by
ingestion; a stale cached index is rebuilt on the next query, so replicas converge without coordination.
"""

from __future__ import annotations

import asyncio
import logging
import time
import uuid
from collections import OrderedDict
from dataclasses import dataclass, field
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from papertrail import engine
from papertrail.core.config import EMBEDDING_DIM
from papertrail.core.errors import UpstreamError
from papertrail.db.models import Chunk, Document, Workspace
from papertrail.llm.gateway import get_gateway

log = logging.getLogger(__name__)
MAX_CACHED_CHUNKS = 300_000


@dataclass
class ChunkMeta:
    document_id: uuid.UUID
    page: int
    start: int
    end: int
    text: str


@dataclass
class WorkspaceIndex:
    version: int
    bm25: Any
    vectors: Any | None
    meta: dict[int, ChunkMeta] = field(default_factory=dict)


@dataclass(frozen=True)
class Hit:
    chunk_id: int
    document_id: uuid.UUID
    filename: str
    page: int
    start: int
    end: int
    text: str
    score: float


class IndexCache:
    def __init__(self) -> None:
        self._items: OrderedDict[uuid.UUID, WorkspaceIndex] = OrderedDict()
        self._locks: dict[uuid.UUID, asyncio.Lock] = {}

    def _total(self) -> int:
        return sum(len(i.meta) for i in self._items.values())

    async def get(self, session: AsyncSession, workspace_id: uuid.UUID) -> WorkspaceIndex:
        version = (
            await session.execute(select(Workspace.index_version).where(Workspace.id == workspace_id))
        ).scalar_one()
        cached = self._items.get(workspace_id)
        if cached is not None and cached.version == version:
            self._items.move_to_end(workspace_id)
            return cached
        lock = self._locks.setdefault(workspace_id, asyncio.Lock())
        async with lock:
            cached = self._items.get(workspace_id)
            if cached is not None and cached.version == version:
                return cached
            started = time.perf_counter()
            idx = await self._build(session, workspace_id, version)
            self._items[workspace_id] = idx
            self._items.move_to_end(workspace_id)
            while self._total() > MAX_CACHED_CHUNKS and len(self._items) > 1:
                self._items.popitem(last=False)
            log.info(
                "index_built",
                extra={
                    "chunks": len(idx.meta),
                    "ms": round((time.perf_counter() - started) * 1000),
                    "engine": engine.BACKEND,
                },
            )
            return idx

    async def _build(self, session: AsyncSession, workspace_id: uuid.UUID, version: int) -> WorkspaceIndex:
        rows = (
            await session.execute(
                select(
                    Chunk.id,
                    Chunk.document_id,
                    Chunk.page,
                    Chunk.char_start,
                    Chunk.char_end,
                    Chunk.text,
                    Chunk.embedding,
                ).where(Chunk.workspace_id == workspace_id)
            )
        ).all()
        bm25 = engine.Bm25Index()
        vectors = engine.VectorIndex(EMBEDDING_DIM)
        meta: dict[int, ChunkMeta] = {}
        have_vectors = False
        for cid, did, page, start, end, text, emb in rows:
            bm25.add(cid, text)
            if emb is not None:
                try:
                    vectors.add(cid, [float(x) for x in emb])
                    have_vectors = True
                except ValueError:
                    pass
            meta[cid] = ChunkMeta(did, page, start, end, text)
        return WorkspaceIndex(version, bm25, vectors if have_vectors else None, meta)

    def invalidate(self, workspace_id: uuid.UUID) -> None:
        self._items.pop(workspace_id, None)


cache = IndexCache()


async def search(
    session: AsyncSession,
    workspace_id: uuid.UUID,
    query: str,
    k: int = 8,
    document_ids: set[uuid.UUID] | None = None,
    diversity: float = 0.7,
) -> list[Hit]:
    idx = await cache.get(session, workspace_id)
    if not idx.meta or not query.strip():
        return []
    pool = max(50, k * 6)
    lexical = idx.bm25.search(query, pool)
    lists: list[list[int]] = [[cid for cid, _ in lexical]]
    if idx.vectors is not None:
        try:
            qvec = (await get_gateway().embed([query]))[0]
            lists.append([cid for cid, _ in idx.vectors.search(qvec, pool)])
        except (UpstreamError, ValueError):
            log.info("vector_search_skipped")
    fused = engine.rrf(lists)
    if document_ids is not None:
        fused = [(cid, s) for cid, s in fused if idx.meta[cid].document_id in document_ids]
    fused = fused[:pool]
    if not fused:
        return []
    if idx.vectors is not None and len(fused) > k:
        top = fused[0][1]
        ids = [cid for cid, _ in fused]
        rel = [s / top for _, s in fused]
        order = idx.vectors.mmr(ids, rel, diversity, k)
        missing = [cid for cid in ids if cid not in set(order)]  # chunks without vectors keep fused order
        chosen = (order + missing)[:k]
    else:
        chosen = [cid for cid, _ in fused[:k]]
    scores = dict(fused)
    doc_ids = {idx.meta[c].document_id for c in chosen}
    names = dict(
        (await session.execute(select(Document.id, Document.filename).where(Document.id.in_(doc_ids)))).all()
    )
    return [
        Hit(
            c,
            idx.meta[c].document_id,
            names.get(idx.meta[c].document_id, "?"),
            idx.meta[c].page,
            idx.meta[c].start,
            idx.meta[c].end,
            idx.meta[c].text,
            scores[c],
        )
        for c in chosen
    ]
