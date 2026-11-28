"""Engine/session management. Tenant work must go through `scoped_session` so RLS sees the workspace."""

from __future__ import annotations

import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine

from papertrail.core.config import get_settings

_engine: AsyncEngine | None = None
_factory: async_sessionmaker[AsyncSession] | None = None


def normalize_url(url: str) -> str:
    """Accept plain postgres:// URLs (Render, Prisma Postgres) and use the asyncpg driver."""
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            return "postgresql+asyncpg://" + url[len(prefix) :]
    return url


def get_engine() -> AsyncEngine:
    global _engine, _factory
    if _engine is None:
        s = get_settings()
        url = normalize_url(s.database_url)
        connect_args: dict[str, object] = {}
        if "sslmode=require" in url:  # asyncpg uses `ssl`, not libpq's sslmode
            url = url.replace("?sslmode=require", "").replace("&sslmode=require", "")
            connect_args["ssl"] = "require"
        _engine = create_async_engine(
            url,
            pool_size=s.db_pool_size,
            max_overflow=s.db_pool_size,
            pool_pre_ping=True,
            pool_recycle=1800,
            connect_args=connect_args,
        )
        _factory = async_sessionmaker(_engine, expire_on_commit=False)
    return _engine


def session_factory() -> async_sessionmaker[AsyncSession]:
    get_engine()
    assert _factory is not None
    return _factory


@asynccontextmanager
async def global_session() -> AsyncIterator[AsyncSession]:
    """Session for non-tenant tables (users, workspaces, memberships, jobs)."""
    async with session_factory()() as session:
        yield session


@asynccontextmanager
async def scoped_session(workspace_id: uuid.UUID) -> AsyncIterator[AsyncSession]:
    """Session bound to one workspace: sets app.workspace_id for row-level security in this transaction."""
    async with session_factory()() as session, session.begin():
        await session.execute(
            text("SELECT set_config('app.workspace_id', :ws, true)"), {"ws": str(workspace_id)}
        )
        yield session


async def dispose() -> None:
    global _engine, _factory
    if _engine is not None:
        await _engine.dispose()
    _engine = None
    _factory = None
