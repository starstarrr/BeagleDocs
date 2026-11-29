"""Authentication: register, login, refresh (rotating, reuse-detecting), logout, demo sign-in."""

from __future__ import annotations

import secrets
import uuid
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, BackgroundTasks, Cookie, Request, Response
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select, update

from papertrail.api.deps import ACCESS_COOKIE, REFRESH_COOKIE, UserDep
from papertrail.api.schemas import LoginIn, RegisterIn, UserOut, UserPatch
from papertrail.audit import audit
from papertrail.core.config import get_settings
from papertrail.core.errors import AppError, Conflict, Forbidden, Unauthorized
from papertrail.core.ratelimit import auth_limiter, demo_limiter
from papertrail.core.security import (
    create_access_token,
    hash_password,
    hash_token,
    new_refresh_token,
    verify_password,
)
from papertrail.db.models import Membership, PasswordResetToken, RefreshToken, User, Workspace
from papertrail.db.session import global_session
from papertrail.notify import templates
from papertrail.notify.email import Email, get_sender

router = APIRouter(prefix="/auth", tags=["auth"])


def client_ip(request: Request) -> str:
    # Behind Cloudflare / Container Apps ingress the first hop is trusted infrastructure.
    fwd = request.headers.get("cf-connecting-ip") or request.headers.get("x-forwarded-for", "")
    return fwd.split(",")[0].strip() or (request.client.host if request.client else "unknown")


async def _issue(response: Response, user_id: uuid.UUID, family: uuid.UUID | None = None) -> None:
    s = get_settings()
    token, digest = new_refresh_token()
    async with global_session() as db:
        db.add(
            RefreshToken(
                user_id=user_id,
                family_id=family or uuid.uuid4(),
                token_hash=digest,
                expires_at=datetime.now(UTC) + timedelta(days=s.refresh_token_days),
            )
        )
        await db.commit()
    response.set_cookie(
        ACCESS_COOKIE,
        create_access_token(user_id),
        max_age=s.access_token_minutes * 60,
        path="/",
        httponly=True,
        secure=s.cookie_secure,
        samesite="lax",
    )
    response.set_cookie(
        REFRESH_COOKIE,
        token,
        max_age=s.refresh_token_days * 86400,
        path="/api/auth",
        httponly=True,
        secure=s.cookie_secure,
        samesite="lax",
    )


async def create_user_with_workspace(
    email: str, password: str, display_name: str, *, is_demo: bool = False
) -> tuple[User, Workspace]:
    async with global_session() as db:
        user = User(
            email=email.lower(),
            password_hash=hash_password(password),
            display_name=display_name,
            is_demo=is_demo,
        )
        db.add(user)
        await db.flush()
        ws = Workspace(
            name="My BeagleDocs" if not is_demo else "Demo: Alex's semester", pack="student", owner_id=user.id
        )
        db.add(ws)
        await db.flush()
        db.add(Membership(user_id=user.id, workspace_id=ws.id, role="owner"))
        await db.commit()
        return user, ws


@router.post("/register", response_model=UserOut, status_code=201)
async def register(body: RegisterIn, request: Request, response: Response) -> UserOut:
    auth_limiter.hit("register:" + client_ip(request))
    async with global_session() as db:
        exists = (await db.execute(select(User.id).where(User.email == body.email.lower()))).first()
    if exists:
        raise Conflict("An account with this email already exists", code="email_taken")
    user, ws = await create_user_with_workspace(body.email, body.password, body.display_name.strip())
    await _issue(response, user.id)
    await audit("auth.register", user_id=user.id, workspace_id=ws.id)
    return UserOut(id=user.id, email=user.email, display_name=user.display_name, is_demo=False)


@router.post("/login", response_model=UserOut)
async def login(body: LoginIn, request: Request, response: Response) -> UserOut:
    ip = client_ip(request)
    auth_limiter.hit("login-ip:" + ip)
    auth_limiter.hit("login-email:" + body.email.lower())
    async with global_session() as db:
        user = (await db.execute(select(User).where(User.email == body.email.lower()))).scalar_one_or_none()
    # Same work and same answer for unknown email and wrong password.
    if not verify_password(body.password, user.password_hash if user else None) or user is None:
        await audit("auth.login_failed", meta={"reason": "credentials"})
        raise Unauthorized("Email or password is incorrect", code="invalid_credentials")
    if user.is_demo:
        raise Forbidden("Demo accounts sign in with the demo button")
    await _issue(response, user.id)
    await audit("auth.login", user_id=user.id)
    return UserOut(
        id=user.id,
        email=user.email,
        display_name=user.display_name,
        is_demo=user.is_demo,
        language=user.language,
    )


@router.post("/refresh", status_code=204)
async def refresh(response: Response, pt_refresh: str | None = Cookie(default=None)) -> None:
    if not pt_refresh:
        raise Unauthorized("No refresh token")
    digest = hash_token(pt_refresh)
    now = datetime.now(UTC)
    async with global_session() as db:
        row = (
            await db.execute(select(RefreshToken).where(RefreshToken.token_hash == digest))
        ).scalar_one_or_none()
        if row is None or row.expires_at < now:
            raise Unauthorized("Session expired")
        if row.revoked_at is not None:
            # Reuse of a rotated token: assume theft, revoke the whole family.
            await db.execute(
                update(RefreshToken).where(RefreshToken.family_id == row.family_id).values(revoked_at=now)
            )
            await db.commit()
            await audit("auth.refresh_reuse_detected", user_id=row.user_id)
            raise Unauthorized("Session revoked, please sign in again")
        row.revoked_at = now
        user_id, family = row.user_id, row.family_id
        await db.commit()
    await _issue(response, user_id, family)


@router.post("/logout", status_code=204)
async def logout(response: Response, pt_refresh: str | None = Cookie(default=None)) -> None:
    if pt_refresh:
        async with global_session() as db:
            row = (
                await db.execute(
                    select(RefreshToken).where(RefreshToken.token_hash == hash_token(pt_refresh))
                )
            ).scalar_one_or_none()
            if row is not None:
                await db.execute(
                    update(RefreshToken)
                    .where(RefreshToken.family_id == row.family_id)
                    .values(revoked_at=datetime.now(UTC))
                )
                await db.commit()
    response.delete_cookie(ACCESS_COOKIE, path="/")
    response.delete_cookie(REFRESH_COOKIE, path="/api/auth")


class ForgotIn(BaseModel):
    email: EmailStr


class ResetIn(BaseModel):
    token: str = Field(min_length=20, max_length=200)
    password: str = Field(min_length=10, max_length=200)


RESET_TTL = timedelta(minutes=30)


@router.post("/password/forgot", status_code=202)
async def forgot_password(body: ForgotIn, request: Request, background: BackgroundTasks) -> dict[str, str]:
    """Same answer whether or not the account exists; the email goes out after the response."""
    auth_limiter.hit("forgot-ip:" + client_ip(request))
    auth_limiter.hit("forgot-email:" + body.email.lower())
    async with global_session() as db:
        user = (
            await db.execute(select(User).where(User.email == body.email.lower(), User.is_demo.is_(False)))
        ).scalar_one_or_none()
        if user is not None:
            token = secrets.token_urlsafe(32)
            db.add(
                PasswordResetToken(
                    user_id=user.id, token_hash=hash_token(token), expires_at=datetime.now(UTC) + RESET_TTL
                )
            )
            await db.commit()
            link = f"{get_settings().public_base_url.rstrip('/')}/reset-password?token={token}"
            background.add_task(_send_quietly, templates.password_reset(user.email, user.display_name, link))
            await audit("auth.password_reset_requested", user_id=user.id)
    return {"status": "If that email has an account, a reset link is on its way."}


async def _send_quietly(email: Email) -> None:
    try:
        await get_sender().send(email)
    except AppError:
        pass  # logged by the sender; the user can ask again


@router.post("/password/reset", status_code=204)
async def reset_password(body: ResetIn, request: Request, response: Response) -> None:
    auth_limiter.hit("reset-ip:" + client_ip(request))
    now = datetime.now(UTC)
    async with global_session() as db:
        row = (
            await db.execute(
                select(PasswordResetToken)
                .where(PasswordResetToken.token_hash == hash_token(body.token))
                .with_for_update()
            )
        ).scalar_one_or_none()
        if row is None or row.used_at is not None or row.expires_at < now:
            raise Unauthorized("This reset link is invalid or has expired", code="reset_invalid")
        user = await db.get(User, row.user_id)
        if user is None:
            raise Unauthorized("This reset link is invalid or has expired", code="reset_invalid")
        row.used_at = now
        user.password_hash = hash_password(body.password)
        # Sign out everywhere: every refresh token of the account is revoked.
        await db.execute(
            update(RefreshToken)
            .where(RefreshToken.user_id == user.id, RefreshToken.revoked_at.is_(None))
            .values(revoked_at=now)
        )
        await db.commit()
        user_id = user.id
    await audit("auth.password_reset", user_id=user_id)
    response.delete_cookie(ACCESS_COOKIE, path="/")
    response.delete_cookie(REFRESH_COOKIE, path="/api/auth")


@router.get("/me", response_model=UserOut)
async def me(user: UserDep) -> UserOut:
    return UserOut(
        id=user.id,
        email=user.email,
        display_name=user.display_name,
        is_demo=user.is_demo,
        language=user.language,
    )


@router.patch("/me", response_model=UserOut)
async def update_me(user: UserDep, body: UserPatch) -> UserOut:
    """Interface language; also used for the agent's answers, reminder emails and translations."""
    async with global_session() as db:
        row = await db.get(User, user.id)
        if row is None:
            raise Unauthorized("Account no longer exists")
        row.language = body.language
        await db.commit()
    return UserOut(
        id=user.id,
        email=user.email,
        display_name=user.display_name,
        is_demo=user.is_demo,
        language=body.language,
    )


async def _seed_other_demo_workspaces(user_id: uuid.UUID, suffix: str) -> None:
    """Personal and Business demo workspaces next to the student one, plus a demo teammate in Business so
    owners can be assigned. Every row belongs to demo users and is deleted with them after 24 hours."""
    from papertrail.demo import PACK_WORKSPACE, seed_demo_workspace

    async with global_session() as db:
        teammate = User(
            email=f"demo-{suffix}-priya@demo.papertrail.invalid",
            password_hash=hash_password(uuid.uuid4().hex),
            display_name="Priya (demo teammate)",
            is_demo=True,
        )
        db.add(teammate)
        made: list[tuple[uuid.UUID, str]] = []
        for pack in ("personal", "business"):
            ws = Workspace(name=PACK_WORKSPACE[pack], pack=pack, owner_id=user_id)
            db.add(ws)
            await db.flush()
            db.add(Membership(user_id=user_id, workspace_id=ws.id, role="owner"))
            if pack == "business":
                db.add(Membership(user_id=teammate.id, workspace_id=ws.id, role="editor"))
            made.append((ws.id, pack))
        await db.commit()
    for ws_id, pack in made:
        await seed_demo_workspace(ws_id, user_id, pack=pack)


@router.post("/demo", response_model=UserOut, status_code=201)
async def demo(request: Request, response: Response) -> UserOut:
    """One-click sandbox for judges and visitors: a fresh account with sample student documents."""
    if not get_settings().demo_enabled:
        raise Forbidden("Demo is disabled")
    demo_limiter.hit("demo:" + client_ip(request))
    from papertrail.demo import seed_demo_workspace

    suffix = uuid.uuid4().hex[:10]
    user, ws = await create_user_with_workspace(
        f"demo-{suffix}@demo.papertrail.invalid", uuid.uuid4().hex, "Alex (demo)", is_demo=True
    )
    await seed_demo_workspace(ws.id, user.id)
    await _seed_other_demo_workspaces(user.id, suffix)
    await _issue(response, user.id)
    await audit("auth.demo", user_id=user.id, workspace_id=ws.id)
    return UserOut(id=user.id, email=user.email, display_name=user.display_name, is_demo=True)
