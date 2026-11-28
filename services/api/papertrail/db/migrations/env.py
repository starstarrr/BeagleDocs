"""Alembic environment (async). URL comes from PAPERTRAIL_DATABASE_URL."""

from __future__ import annotations

import asyncio

from alembic import context
from sqlalchemy.engine import Connection

from papertrail.db.models import Base
from papertrail.db.session import dispose, get_engine

target_metadata = Base.metadata


def _run(connection: Connection) -> None:
    context.configure(connection=connection, target_metadata=target_metadata, compare_type=True)
    with context.begin_transaction():
        context.run_migrations()


async def _main() -> None:
    async with get_engine().connect() as conn:
        await conn.run_sync(_run)
    await dispose()


if context.is_offline_mode():
    raise SystemExit("offline migrations are not supported; set PAPERTRAIL_DATABASE_URL")
asyncio.run(_main())
