"""Connected mail accounts (Gmail, read-only). OAuth: authorization code + PKCE, state bound to an encrypted cookie."""

from __future__ import annotations

import json
import secrets
import time
import uuid
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Cookie, Response
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, Field
from sqlalchemy import select, update

from papertrail.api.deps import WorkspaceDep, current_user
from papertrail.audit import audit
from papertrail.connectors import google
from papertrail.connectors.sync import DEFAULT_QUERY, revoke_and_delete
from papertrail.core.config import get_settings
from papertrail.core.crypto import DecryptionError, decrypt, encrypt
from papertrail.core.errors import Conflict, Forbidden, NotFound, Unauthorized, UpstreamError
from papertrail.core.ratelimit import RateLimiter
from papertrail.db.models import EmailConnection, Job, Membership, Workspace
from papertrail.db.session import global_session, scoped_session
from papertrail.jobs.queue import enqueue

router = APIRouter(tags=["connections"])
OAUTH_COOKIE = "pt_oauth"
COOKIE_PATH = "/api/connections/google"
FLOW_SECONDS = 600
sync_limiter = RateLimiter(limit=6, window_seconds=3600)
_CTX = "oauth-flow"


class ConnectionOut(BaseModel):
    id: uuid.UUID
    provider: str
    account_email: str
    query: str
    status: str
    last_error: str | None
    last_sync_at: datetime | None
    imported_count: int
    mine: bool


class ConnectionPatch(BaseModel):
    query: str = Field(min_length=1, max_length=500)


def _out(c: EmailConnection, user_id: uuid.UUID) -> ConnectionOut:
    return ConnectionOut(
        id=c.id,
        provider=c.provider,
        account_email=c.account_email,
        query=c.query,
        status=c.status,
        last_error=c.last_error,
        last_sync_at=c.last_sync_at,
        imported_count=c.imported_count,
        mine=c.user_id == user_id,
    )


def _settings_url(ws: uuid.UUID | str | None, result: str) -> str:
    return f"/w/{ws}/settings?connected={result}#email" if ws else "/"


@router.get("/workspaces/{workspace_id}/connections", response_model=list[ConnectionOut])
async def list_connections(access: WorkspaceDep) -> list[ConnectionOut]:
    async with scoped_session(access.workspace_id) as s:
        rows = (
            (
                await s.execute(
                    select(EmailConnection)
                    .where(EmailConnection.workspace_id == access.workspace_id)
                    .order_by(EmailConnection.created_at)
                )
            )
            .scalars()
            .all()
        )
    return [_out(c, access.user.id) for c in rows]


@router.get("/workspaces/{workspace_id}/connections/google/start", include_in_schema=False)
async def google_start(access: WorkspaceDep) -> Response:
    """Browser navigation (not fetch): sets the flow cookie and redirects to Google's consent screen."""
    access.require_write()
    if not google.configured():
        raise Conflict("Gmail import is not set up on this server", code="gmail_not_configured")
    nonce = secrets.token_urlsafe(24)
    verifier, challenge = google.new_pkce()
    flow = {
        "n": nonce,
        "v": verifier,
        "w": str(access.workspace_id),
        "u": str(access.user.id),
        "e": int(time.time()) + FLOW_SECONDS,
    }
    resp = RedirectResponse(
        google.authorization_url(nonce, challenge, login_hint=access.user.email), status_code=302
    )
    resp.set_cookie(
        OAUTH_COOKIE,
        encrypt(json.dumps(flow), context=_CTX),
        max_age=FLOW_SECONDS,
        path=COOKIE_PATH,
        httponly=True,
        secure=get_settings().cookie_secure,
        samesite="lax",
    )
    return resp


@router.get("/connections/google/callback", include_in_schema=False)
async def google_callback(
    state: str = "",
    code: str = "",
    error: str = "",
    pt_oauth: Annotated[str | None, Cookie()] = None,
    pt_access: Annotated[str | None, Cookie()] = None,
) -> Response:
    """Google redirects here. The encrypted, httpOnly flow cookie proves this browser started the flow (as which
    user, for which workspace); if a session is present it must be that same user. The session itself is optional
    because the 15-minute access cookie can expire while the user is on Google's consent screen."""
    try:
        flow = json.loads(decrypt(pt_oauth or "", context=_CTX))
    except (DecryptionError, ValueError):
        flow = None
    ws = flow.get("w") if isinstance(flow, dict) else None
    result = "error"
    if isinstance(flow, dict) and error == "access_denied":
        result = "cancelled"
    elif (
        isinstance(flow, dict)
        and not error
        and code
        and secrets.compare_digest(state.encode(), str(flow.get("n", "")).encode())
        and int(flow.get("e", 0)) >= time.time()
    ):
        flow_user = uuid.UUID(str(flow["u"]))
        signed_in = await _signed_in(pt_access)
        if signed_in is None or signed_in == flow_user:
            result = await _finish(flow_user, uuid.UUID(str(ws)), code, str(flow["v"]))
    resp = RedirectResponse(_settings_url(ws, result), status_code=302)
    resp.delete_cookie(OAUTH_COOKIE, path=COOKIE_PATH)
    return resp


async def _signed_in(pt_access: str | None) -> uuid.UUID | None:
    if not pt_access:
        return None
    try:
        return (await current_user(pt_access=pt_access, authorization=None)).id
    except Unauthorized:
        return None


async def _finish(user_id: uuid.UUID, ws: uuid.UUID, code: str, verifier: str) -> str:
    async with global_session() as s:
        role = (
            await s.execute(
                select(Membership.role).where(Membership.user_id == user_id, Membership.workspace_id == ws)
            )
        ).scalar_one_or_none()
    if role not in ("owner", "editor"):
        return "error"
    try:
        tokens = await google.exchange_code(code, verifier)
        if not tokens.refresh_token or google.SCOPE not in tokens.scope.split():
            return "scope"
        account = await google.profile_email(tokens.access_token)
    except (UpstreamError, google.ReauthRequired):
        return "error"
    async with scoped_session(ws) as s:
        conn = (
            await s.execute(
                select(EmailConnection).where(
                    EmailConnection.workspace_id == ws,
                    EmailConnection.provider == "google",
                    EmailConnection.account_email == account,
                )
            )
        ).scalar_one_or_none()
        if conn is None:
            conn = EmailConnection(
                id=uuid.uuid4(),
                workspace_id=ws,
                user_id=user_id,
                provider="google",
                account_email=account,
                query=DEFAULT_QUERY,
                refresh_token_enc="",
            )
            s.add(conn)
        conn.user_id = user_id
        conn.refresh_token_enc = encrypt(tokens.refresh_token, context=str(conn.id))
        conn.status, conn.last_error = "active", None
        await s.flush()
        enqueue(s, "sync_email", ws, {"connection_id": str(conn.id)})
        conn_id = conn.id
    async with global_session() as s:
        await s.execute(update(Workspace).where(Workspace.id == ws).values(email_sync=True))
        await s.commit()
    await audit(
        "connection.create",
        user_id=user_id,
        workspace_id=ws,
        target=str(conn_id),
        meta={"provider": "google"},
    )
    return "google"


async def _get(access: WorkspaceDep, connection_id: uuid.UUID) -> EmailConnection:
    async with scoped_session(access.workspace_id) as s:
        conn = await s.get(EmailConnection, connection_id)
    if conn is None or conn.workspace_id != access.workspace_id:
        raise NotFound("Connection not found")
    return conn


def _require_manage(access: WorkspaceDep, conn: EmailConnection) -> None:
    access.require_write()
    if conn.user_id != access.user.id and access.role != "owner":
        raise Forbidden("Only the person who connected this account, or the owner, can change it")


@router.patch("/workspaces/{workspace_id}/connections/{connection_id}", response_model=ConnectionOut)
async def update_connection(
    access: WorkspaceDep, connection_id: uuid.UUID, body: ConnectionPatch
) -> ConnectionOut:
    _require_manage(access, await _get(access, connection_id))
    async with scoped_session(access.workspace_id) as s:
        conn = await s.get(EmailConnection, connection_id)
        assert conn is not None
        conn.query = body.query.strip()
        await s.flush()
        return _out(conn, access.user.id)


@router.post("/workspaces/{workspace_id}/connections/{connection_id}/sync", status_code=202)
async def sync_now(access: WorkspaceDep, connection_id: uuid.UUID) -> dict[str, bool]:
    conn = await _get(access, connection_id)
    access.require_write()
    if conn.status != "active":
        raise Conflict("Reconnect this account first", code="reconnect_required")
    sync_limiter.hit(f"sync:{connection_id}")
    async with global_session() as s:
        pending = (
            await s.execute(
                select(Job.id)
                .where(
                    Job.kind == "sync_email",
                    Job.status.in_(["queued", "running"]),
                    Job.payload["connection_id"].astext == str(connection_id),
                )
                .limit(1)
            )
        ).first()
        if pending is None:
            enqueue(s, "sync_email", access.workspace_id, {"connection_id": str(connection_id)})
            await s.commit()
    return {"queued": True}


@router.delete("/workspaces/{workspace_id}/connections/{connection_id}", status_code=204)
async def disconnect(access: WorkspaceDep, connection_id: uuid.UUID) -> None:
    """Revokes PaperTrail's access at Google and forgets the token. Imported documents stay."""
    _require_manage(access, await _get(access, connection_id))
    await revoke_and_delete(access.workspace_id, connection_id=connection_id)
    await audit(
        "connection.delete",
        user_id=access.user.id,
        workspace_id=access.workspace_id,
        target=str(connection_id),
    )
