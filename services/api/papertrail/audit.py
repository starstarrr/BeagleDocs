"""Append-only audit trail for security-relevant events. Never stores document text or secrets."""

from __future__ import annotations

import logging
import uuid
from typing import Any

from papertrail.db.models import AuditEvent
from papertrail.db.session import global_session

log = logging.getLogger(__name__)


async def audit(
    action: str,
    *,
    user_id: uuid.UUID | None = None,
    workspace_id: uuid.UUID | None = None,
    target: str = "",
    meta: dict[str, Any] | None = None,
) -> None:
    try:
        async with global_session() as db:
            db.add(
                AuditEvent(
                    action=action,
                    user_id=user_id,
                    workspace_id=workspace_id,
                    target=target[:120],
                    meta=meta or {},
                )
            )
            await db.commit()
    except Exception:  # auditing must not take the request down; it is still logged
        log.warning("audit_write_failed", extra={"action": action}, exc_info=True)
