"""Test configuration.

Integration tests need PostgreSQL + pgvector. CI provides PAPERTRAIL_TEST_DATABASE_URL (superuser); locally the
embedded `pgserver` is used. Either way migrations run as the admin role, and the app connects as a separate
NON-superuser role so row-level security is really enforced (superusers bypass RLS).
"""

from __future__ import annotations

import asyncio
import os
from collections.abc import AsyncIterator, Iterator
from pathlib import Path

import pytest

os.environ.setdefault("PAPERTRAIL_ENV", "test")
os.environ.setdefault("PAPERTRAIL_LLM_PROVIDER", "offline")
os.environ.setdefault("PAPERTRAIL_EMBEDDED_WORKER", "false")
APP_ROLE = "pt_app_test"
APP_PASSWORD = "pt_app_test_pw"  # test-only credential for a throwaway local role


def _admin_url() -> str | None:
    url = os.environ.get("PAPERTRAIL_TEST_DATABASE_URL")
    if url:
        return url
    try:
        import pgserver
    except ImportError:
        return None
    root = Path(__file__).resolve().parents[3] / ".pgdata"
    srv = pgserver.get_server(str(root), cleanup_mode=None)
    srv.psql("SELECT 1")
    exists = srv.psql("SELECT 1 FROM pg_database WHERE datname='papertrail_test'")
    if "(0 rows)" in exists:
        srv.psql("CREATE DATABASE papertrail_test")
    return f"postgresql+asyncpg://postgres@/papertrail_test?host={root}"


@pytest.fixture(scope="session")
def database_url(tmp_path_factory: pytest.TempPathFactory) -> Iterator[str]:
    admin = _admin_url()
    if admin is None:
        pytest.skip("no PostgreSQL available for integration tests")
    os.environ["PAPERTRAIL_STORAGE_DIR"] = str(tmp_path_factory.mktemp("blobs"))

    async def prepare() -> None:
        from sqlalchemy import text
        from sqlalchemy.ext.asyncio import create_async_engine

        engine = create_async_engine(admin, isolation_level="AUTOCOMMIT")
        async with engine.connect() as conn:
            await conn.execute(text("DROP SCHEMA IF EXISTS public CASCADE"))
            await conn.execute(text("CREATE SCHEMA public"))
            role = (
                await conn.execute(text("SELECT 1 FROM pg_roles WHERE rolname=:r"), {"r": APP_ROLE})
            ).first()
            if role is None:
                await conn.execute(
                    text(f"CREATE ROLE {APP_ROLE} LOGIN PASSWORD '{APP_PASSWORD}' NOSUPERUSER")
                )
        await engine.dispose()

    asyncio.run(prepare())
    os.environ["PAPERTRAIL_DATABASE_URL"] = admin
    from alembic import command
    from alembic.config import Config

    cfg = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    cfg.set_main_option(
        "script_location", str(Path(__file__).resolve().parents[1] / "papertrail/db/migrations")
    )
    command.upgrade(cfg, "head")

    async def grant() -> None:
        from sqlalchemy import text
        from sqlalchemy.ext.asyncio import create_async_engine

        engine = create_async_engine(admin, isolation_level="AUTOCOMMIT")
        async with engine.connect() as conn:
            await conn.execute(text(f"GRANT USAGE ON SCHEMA public TO {APP_ROLE}"))
            await conn.execute(
                text(f"GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO {APP_ROLE}")
            )
            await conn.execute(text(f"GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO {APP_ROLE}"))
        await engine.dispose()

    asyncio.run(grant())
    if "host=" in admin:  # unix socket (pgserver): role connects without a password over the socket
        app_url = admin.replace("postgres@", f"{APP_ROLE}@")
    else:
        app_url = admin.replace("papertrail:papertrail@", f"{APP_ROLE}:{APP_PASSWORD}@")
    os.environ["PAPERTRAIL_DATABASE_URL"] = app_url
    from papertrail.core.config import get_settings

    get_settings.cache_clear()
    yield app_url


@pytest.fixture
async def client(database_url: str) -> AsyncIterator[object]:
    import httpx

    from papertrail.core import ratelimit
    from papertrail.db import session as db_session
    from papertrail.llm import gateway
    from papertrail.main import create_app

    await db_session.dispose()
    gateway.set_gateway(None)
    for limiter in (
        ratelimit.auth_limiter,
        ratelimit.upload_limiter,
        ratelimit.agent_limiter,
        ratelimit.demo_limiter,
        ratelimit.api_limiter,
    ):
        limiter._hits.clear()  # each test starts with fresh in-process limits
    app = create_app()
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(
        transport=transport, base_url="http://test", headers={"x-papertrail-csrf": "1"}
    ) as c:
        yield c
    await db_session.dispose()
