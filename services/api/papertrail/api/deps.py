"""Request dependencies: authenticated user and authorized workspace (decided server-side only)."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from typing import Annotated

from fastapi import Cookie, Depends, Header, Path
from sqlalchemy import select

from papertrail.core.errors import Forbidden, NotFound, Unauthorized
from papertrail.core.security import decode_access_token
from papertrail.db.models import Membership, User, Workspace
from papertrail.db.session import global_session

ACCESS_COOKIE = "pt_access"
REFRESH_COOKIE = "pt_refresh"


@dataclass(frozen=True)
class CurrentUser:
    id: uuid.UUID
    email: str
    display_name: str
    is_demo: bool
    language: str = "en"


async def current_user(
    pt_access: Annotated[str | None, Cookie()] = None,
    authorization: Annotated[str | None, Header()] = None,
) -> CurrentUser:
    token = pt_access
    if not token and authorization and authorization.lower().startswith("bearer "):
        token = authorization[7:]
    if not token:
        raise Unauthorized("Sign in required")
    user_id = decode_access_token(token)
    async with global_session() as s:
        user = await s.get(User, user_id)
    if user is None:
        raise Unauthorized("Account no longer exists")
    return CurrentUser(user.id, user.email, user.display_name, user.is_demo, user.language)


@dataclass(frozen=True)
class WorkspaceAccess:
    user: CurrentUser
    workspace_id: uuid.UUID
    role: str
    pack: str
    timezone: str

    def require_write(self) -> None:
        if self.role not in ("owner", "editor"):
            raise Forbidden("Read-only access to this workspace")


async def workspace_access(
    workspace_id: Annotated[uuid.UUID, Path()],
    user: Annotated[CurrentUser, Depends(current_user)],
) -> WorkspaceAccess:
    async with global_session() as s:
        row = (
            await s.execute(
                select(Membership.role, Workspace.pack, Workspace.timezone)
                .join(Workspace, Workspace.id == Membership.workspace_id)
                .where(Membership.user_id == user.id, Membership.workspace_id == workspace_id)
            )
        ).first()
    if row is None:
        raise NotFound("Workspace not found")  # same answer whether it exists or not
    return WorkspaceAccess(user, workspace_id, row.role, row.pack, row.timezone)


UserDep = Annotated[CurrentUser, Depends(current_user)]
WorkspaceDep = Annotated[WorkspaceAccess, Depends(workspace_access)]
