"""Workspace sharing: owners add existing accounts as editors or viewers. Roles are enforced server-side
(`WorkspaceAccess.require_write` / `require_owner`); no invitation email is sent by the server."""

from __future__ import annotations

import uuid
from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel, EmailStr
from sqlalchemy import delete, func, select

from papertrail.api.deps import WorkspaceDep
from papertrail.audit import audit
from papertrail.core.errors import Conflict, Forbidden, NotFound
from papertrail.core.ratelimit import auth_limiter
from papertrail.db.models import Membership, User
from papertrail.db.session import global_session

router = APIRouter(prefix="/workspaces/{workspace_id}/members", tags=["members"])
Role = Literal["editor", "viewer"]
MAX_MEMBERS = 25


class MemberOut(BaseModel):
    user_id: uuid.UUID
    display_name: str
    email: str
    role: str
    is_you: bool


class MemberIn(BaseModel):
    email: EmailStr
    role: Role = "viewer"


class RoleIn(BaseModel):
    role: Role


def _require_owner(access: WorkspaceDep) -> None:
    if access.role != "owner":
        raise Forbidden("Only the workspace owner can manage members")


@router.get("", response_model=list[MemberOut])
async def list_members(access: WorkspaceDep) -> list[MemberOut]:
    async with global_session() as s:
        rows = (
            await s.execute(
                select(User.id, User.display_name, User.email, Membership.role)
                .join(Membership, Membership.user_id == User.id)
                .where(Membership.workspace_id == access.workspace_id)
                .order_by(Membership.role, User.display_name)
            )
        ).all()
    # Emails are visible to the owner only; other members see names and roles.
    show_email = access.role == "owner"
    return [
        MemberOut(
            user_id=r.id,
            display_name=r.display_name,
            email=r.email if show_email or r.id == access.user.id else "",
            role=r.role,
            is_you=r.id == access.user.id,
        )
        for r in rows
    ]


@router.post("", response_model=MemberOut, status_code=201)
async def add_member(access: WorkspaceDep, body: MemberIn) -> MemberOut:
    _require_owner(access)
    auth_limiter.hit(f"members:{access.user.id}")  # slows down account enumeration through this endpoint
    async with global_session() as s:
        user = (
            await s.execute(select(User).where(User.email == body.email.lower(), User.is_demo.is_(False)))
        ).scalar_one_or_none()
        if user is None:
            raise NotFound(
                "No PaperTrail account uses that email. Ask them to sign up first.", code="user_not_found"
            )
        exists = await s.get(Membership, (user.id, access.workspace_id))
        if exists is not None:
            raise Conflict("Already a member", code="already_member")
        count = (
            await s.execute(
                select(func.count())
                .select_from(Membership)
                .where(Membership.workspace_id == access.workspace_id)
            )
        ).scalar_one()
        if count >= MAX_MEMBERS:
            raise Conflict("Member limit reached", code="member_limit")
        s.add(Membership(user_id=user.id, workspace_id=access.workspace_id, role=body.role))
        await s.commit()
    await audit(
        "member.add",
        user_id=access.user.id,
        workspace_id=access.workspace_id,
        target=str(user.id),
        meta={"role": body.role},
    )
    return MemberOut(
        user_id=user.id, display_name=user.display_name, email=user.email, role=body.role, is_you=False
    )


@router.patch("/{user_id}", response_model=MemberOut)
async def change_role(access: WorkspaceDep, user_id: uuid.UUID, body: RoleIn) -> MemberOut:
    _require_owner(access)
    async with global_session() as s:
        m = await s.get(Membership, (user_id, access.workspace_id))
        if m is None:
            raise NotFound("Member not found")
        if m.role == "owner":
            raise Conflict("The owner's role cannot be changed")
        m.role = body.role
        user = await s.get(User, user_id)
        await s.commit()
    await audit(
        "member.role",
        user_id=access.user.id,
        workspace_id=access.workspace_id,
        target=str(user_id),
        meta={"role": body.role},
    )
    assert user is not None
    return MemberOut(
        user_id=user_id, display_name=user.display_name, email=user.email, role=body.role, is_you=False
    )


@router.delete("/{user_id}", status_code=204)
async def remove_member(access: WorkspaceDep, user_id: uuid.UUID) -> None:
    """Owners remove anyone but themselves; any member can leave (remove themselves)."""
    if user_id != access.user.id:
        _require_owner(access)
    async with global_session() as s:
        m = await s.get(Membership, (user_id, access.workspace_id))
        if m is None:
            raise NotFound("Member not found")
        if m.role == "owner":
            raise Conflict("The owner cannot leave or be removed; delete the workspace instead")
        await s.execute(
            delete(Membership).where(
                Membership.user_id == user_id, Membership.workspace_id == access.workspace_id
            )
        )
        await s.commit()
    await audit(
        "member.remove", user_id=access.user.id, workspace_id=access.workspace_id, target=str(user_id)
    )
