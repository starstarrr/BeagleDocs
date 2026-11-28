"""FastAPI application: API under /api, the built web app served from / (same origin, no CORS needed)."""

from __future__ import annotations

import asyncio
import logging
import time
import uuid
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text

from papertrail import __version__, engine
from papertrail.api import account, agent, auth, members, obligations, workspaces
from papertrail.core.config import get_settings
from papertrail.core.errors import AppError
from papertrail.core.ratelimit import api_limiter
from papertrail.db.session import dispose, global_session
from papertrail.llm.gateway import get_gateway
from papertrail.observability import request_id_var, setup

log = logging.getLogger("papertrail.http")
WEB_DIST = Path(__file__).resolve().parents[1] / "web"  # copied here by the Dockerfile
SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}

CSP = (
    "default-src 'self'; img-src 'self' data: blob:; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
    "font-src 'self' https://fonts.gstatic.com; script-src 'self'; connect-src 'self'; frame-ancestors 'none'; "
    "base-uri 'self'; form-action 'self'"
)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    setup(settings)
    log.info(
        "startup",
        extra={
            "version": __version__,
            "engine": engine.BACKEND,
            "env": settings.env,
            "llm_provider": settings.llm_provider,
        },
    )
    worker_task = None
    if settings.embedded_worker and settings.env != "test":
        from papertrail.worker import embedded_loop

        worker_task = asyncio.create_task(embedded_loop())
    yield
    if worker_task is not None:
        worker_task.cancel()
    await dispose()


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="PaperTrail API",
        version=__version__,
        lifespan=lifespan,
        docs_url="/api/docs" if settings.env != "prod" else None,
        openapi_url="/api/openapi.json",
    )

    @app.middleware("http")
    async def middleware(request: Request, call_next: Callable[[Request], Awaitable[Response]]) -> Response:
        rid = request.headers.get("x-request-id", "")[:64] or uuid.uuid4().hex
        token = request_id_var.set(rid)
        started = time.perf_counter()
        try:
            path = request.url.path
            if path.startswith("/api/"):
                ip = request.headers.get("cf-connecting-ip") or (
                    request.client.host if request.client else "-"
                )
                try:
                    api_limiter.hit("api:" + ip)
                except AppError as e:
                    return _error(e.status_code, e.code, e.message, rid)
                # CSRF: cookie-authenticated writes must carry a header a cross-site form cannot set.
                if (
                    request.method not in SAFE_METHODS
                    and "pt_access" in request.cookies
                    and request.headers.get("x-papertrail-csrf") != "1"
                ):
                    return _error(403, "csrf", "Missing CSRF header", rid)
            response = await call_next(request)
        finally:
            request_id_var.reset(token)
        ms = round((time.perf_counter() - started) * 1000, 1)
        response.headers["X-Request-ID"] = rid
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        if settings.cookie_secure:
            response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        if request.url.path.startswith("/api/"):
            response.headers.setdefault("Cache-Control", "no-store")
            if request.url.path not in ("/healthz", "/readyz"):
                log.info(
                    "request",
                    extra={
                        "method": request.method,
                        "path": request.url.path,
                        "status": response.status_code,
                        "ms": ms,
                        "request_id": rid,
                    },
                )
        else:
            response.headers["Content-Security-Policy"] = CSP
        return response

    @app.exception_handler(AppError)
    async def app_error(request: Request, exc: AppError) -> JSONResponse:
        return _error(exc.status_code, exc.code, exc.message, request_id_var.get())

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
        fields = [".".join(str(p) for p in e["loc"][1:]) for e in exc.errors()][:10]
        return JSONResponse(
            status_code=422,
            content={"error": {"code": "validation_error", "message": "Invalid input", "fields": fields}},
        )

    @app.exception_handler(Exception)
    async def unhandled(request: Request, exc: Exception) -> JSONResponse:
        log.exception("unhandled_error")
        return _error(500, "internal_error", "Something went wrong", request_id_var.get())

    @app.get("/healthz", include_in_schema=False)
    async def healthz() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/readyz", include_in_schema=False)
    async def readyz() -> JSONResponse:
        try:
            async with global_session() as s:
                await s.execute(text("SELECT 1"))
        except Exception:
            return JSONResponse(status_code=503, content={"status": "db_unavailable"})
        return JSONResponse({"status": "ready", "engine": engine.BACKEND, "version": __version__})

    @app.get("/api/meta")
    async def meta() -> dict[str, object]:
        gw = get_gateway()
        return {
            "version": __version__,
            "engine": engine.BACKEND,
            "llm_provider": gw.provider.name,
            "llm_available": gw.available(),
            "demo_enabled": settings.demo_enabled,
        }

    for r in (
        auth.router,
        workspaces.router,
        obligations.router,
        agent.router,
        members.router,
        account.router,
    ):
        app.include_router(r, prefix="/api")

    if WEB_DIST.is_dir():
        app.mount("/assets", StaticFiles(directory=WEB_DIST / "assets"), name="assets")

        @app.get("/{path:path}", include_in_schema=False)
        async def spa(path: str) -> Response:
            if path.startswith("api/"):
                return _error(404, "not_found", "Not found", request_id_var.get())
            candidate = (WEB_DIST / path).resolve()
            if path and candidate.is_file() and candidate.is_relative_to(WEB_DIST):
                return FileResponse(candidate)
            return FileResponse(WEB_DIST / "index.html", headers={"Cache-Control": "no-cache"})

    return app


def _error(status: int, code: str, message: str, rid: str) -> JSONResponse:
    return JSONResponse(
        status_code=status, content={"error": {"code": code, "message": message, "request_id": rid}}
    )


app = create_app()
