"""Password reset and reminder emails, using the in-memory email backend."""

from __future__ import annotations

import re
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from sqlalchemy import select, update

from papertrail.db.models import PasswordResetToken, User
from papertrail.db.session import global_session
from papertrail.notify import email as email_mod
from papertrail.notify.email import LogSender

pytestmark = pytest.mark.integration
PW = "correct horse battery"


@pytest.fixture
def outbox() -> Any:
    sender = LogSender()
    email_mod.set_sender(sender)
    yield sender.sent
    email_mod.set_sender(None)


async def _register(client: Any, tag: str) -> str:
    email = f"{tag}-{uuid.uuid4().hex[:6]}@example.com"
    r = await client.post("/api/auth/register", json={"email": email, "password": PW, "display_name": tag})
    assert r.status_code == 201, r.text
    return email


async def test_password_reset_flow(client: Any, outbox: list[Any]) -> None:
    email = await _register(client, "forgetful")
    other_device = dict(client.cookies)
    client.cookies.clear()

    r = await client.post("/api/auth/password/forgot", json={"email": email})
    same = await client.post("/api/auth/password/forgot", json={"email": "nobody-here@example.com"})
    assert r.status_code == same.status_code == 202 and r.json() == same.json()  # no account enumeration
    assert len(outbox) == 1 and outbox[0].to == email and outbox[0].kind == "password_reset"
    token = re.search(r"token=([\w-]+)", outbox[0].text).group(1)  # type: ignore[union-attr]

    assert (
        await client.post("/api/auth/password/reset", json={"token": token, "password": "short"})
    ).status_code == 422
    assert (
        await client.post(
            "/api/auth/password/reset", json={"token": token, "password": "a brand new passphrase"}
        )
    ).status_code == 204
    # single use
    r = await client.post(
        "/api/auth/password/reset", json={"token": token, "password": "another new passphrase"}
    )
    assert r.status_code == 401 and r.json()["error"]["code"] == "reset_invalid"
    # old password no longer works, new one does
    assert (await client.post("/api/auth/login", json={"email": email, "password": PW})).status_code == 401
    assert (
        await client.post("/api/auth/login", json={"email": email, "password": "a brand new passphrase"})
    ).status_code == 200
    # the session from before the reset was signed out
    client.cookies.clear()
    for k, v in other_device.items():
        client.cookies.set(k, v, path="/api/auth" if k == "pt_refresh" else "/")
    assert (await client.post("/api/auth/refresh")).status_code == 401


async def test_expired_reset_token_is_refused(client: Any, outbox: list[Any]) -> None:
    email = await _register(client, "late")
    client.cookies.clear()
    await client.post("/api/auth/password/forgot", json={"email": email})
    token = re.search(r"token=([\w-]+)", outbox[-1].text).group(1)  # type: ignore[union-attr]
    async with global_session() as s:
        await s.execute(
            update(PasswordResetToken).values(expires_at=datetime.now(UTC) - timedelta(minutes=1))
        )
        await s.commit()
    r = await client.post(
        "/api/auth/password/reset", json={"token": token, "password": "a brand new passphrase"}
    )
    assert r.status_code == 401


async def test_reminders_once_a_day_and_unsubscribe(client: Any, outbox: list[Any]) -> None:
    email = await _register(client, "remind")
    ws = (await client.get("/api/workspaces")).json()[0]["id"]
    soon = (datetime.now(UTC).date() + timedelta(days=2)).isoformat()
    await client.post(
        f"/api/workspaces/{ws}/obligations", json={"title": "Pay rent", "kind": "payment", "due_date": soon}
    )
    await client.put("/api/notifications", json={"reminders_enabled": True, "reminder_hour": 0})

    from papertrail.notify.reminders import send_due_reminders

    outbox.clear()
    await send_due_reminders()
    mine = [m for m in outbox if m.to == email]
    assert len(mine) == 1 and mine[0].kind == "reminder" and "Pay rent" in mine[0].text
    assert "List-Unsubscribe" in mine[0].headers
    await send_due_reminders()
    assert len([m for m in outbox if m.to == email]) == 1  # once per local day

    link = re.search(r"Stop these emails: (\S+)", mine[0].text).group(1)  # type: ignore[union-attr]
    path = link.split("://", 1)[-1].split("/", 1)[1]
    forged = re.sub(r"t=\w+", "t=" + "0" * 32, path)
    assert (await client.get("/" + forged)).status_code == 400
    assert (await client.get("/" + path)).status_code == 200
    async with global_session() as s:
        user = (await s.execute(select(User).where(User.email == email))).scalar_one()
        assert user.reminders_enabled is False
    assert (await client.get("/api/notifications")).json()["reminders_enabled"] is False


async def test_no_email_when_nothing_is_due(client: Any, outbox: list[Any]) -> None:
    email = await _register(client, "calm")
    await client.put("/api/notifications", json={"reminders_enabled": True, "reminder_hour": 0})
    r = await client.post("/api/notifications/test")
    assert r.json()["sent"] is False
    assert not [m for m in outbox if m.to == email]
