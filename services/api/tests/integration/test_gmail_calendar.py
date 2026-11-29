"""Gmail import (OAuth + PKCE, sync, dedupe, attachments, reconnect, revoke) and the calendar subscription feed.

Google is replaced by an httpx.MockTransport; no network.
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import uuid
from collections.abc import Iterator
from email.message import EmailMessage
from typing import Any
from urllib.parse import parse_qs, urlparse

import httpx
import pytest

from papertrail.connectors import google

pytestmark = pytest.mark.integration
PW = "correct horse battery"


def tiny_pdf(text: str) -> bytes:
    """A minimal valid one-page PDF containing `text`."""
    stream = f"BT /F1 12 Tf 72 720 Td ({text}) Tj ET".encode()
    objs = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R "
        b"/Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for i, body in enumerate(objs, 1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n".encode() + body + b"\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode()
    out += b"".join(f"{o:010d} 00000 n \n".encode() for o in offsets)
    out += f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    return bytes(out)


def gmail_raw(subject: str, body: str, pdf: bytes | None = None) -> bytes:
    msg = EmailMessage()
    msg["Delivered-To"] = "student@example.com"
    for i in range(12):  # Gmail puts long transport headers first
        msg[f"X-Transport-{i}"] = "x" * 60
    msg["From"] = "Awards Office <awards@university.example>"
    msg["To"] = "student@example.com"
    msg["Date"] = "Mon, 23 Nov 2026 09:00:00 -0800"
    msg["Subject"] = subject
    msg.set_content(body)
    if pdf is not None:
        msg.add_attachment(pdf, maintype="application", subtype="pdf", filename="offer.pdf")
    return msg.as_bytes()


class FakeGoogle:
    def __init__(self) -> None:
        self.messages: dict[str, bytes] = {}
        self.challenge = ""
        self.revoked: list[str] = []
        self.refresh_fails = False
        self.list_queries: list[str] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        url = request.url
        if url.host == "oauth2.googleapis.com" and url.path == "/token":
            form = parse_qs(request.content.decode())
            if form["grant_type"] == ["authorization_code"]:
                verifier = form["code_verifier"][0]
                digest = (
                    base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
                )
                if digest != self.challenge or form["code"] != ["good-code"]:
                    return httpx.Response(400, json={"error": "invalid_grant"})
                return httpx.Response(
                    200,
                    json={
                        "access_token": "at-1",
                        "refresh_token": "rt-secret",
                        "scope": google.SCOPE,
                        "expires_in": 3599,
                    },
                )
            if self.refresh_fails or form["refresh_token"] != ["rt-secret"]:
                return httpx.Response(400, json={"error": "invalid_grant"})
            return httpx.Response(200, json={"access_token": "at-2", "expires_in": 3599})
        if url.host == "oauth2.googleapis.com" and url.path == "/revoke":
            self.revoked.append(url.params["token"])
            return httpx.Response(200)
        assert request.headers["authorization"] in ("Bearer at-1", "Bearer at-2")
        path = url.path.removeprefix("/gmail/v1/users/me")
        if path == "/profile":
            return httpx.Response(200, json={"emailAddress": "student@gmail.com"})
        if path == "/messages":
            self.list_queries.append(url.params["q"])
            return httpx.Response(200, json={"messages": [{"id": k} for k in self.messages]})
        mid = path.removeprefix("/messages/")
        raw = base64.urlsafe_b64encode(self.messages[mid]).rstrip(b"=").decode()
        return httpx.Response(200, json={"id": mid, "raw": raw})


@pytest.fixture
def fake_google(database_url: str) -> Iterator[FakeGoogle]:
    from papertrail.api import calendar_feed, connections
    from papertrail.core.config import get_settings

    os.environ["PAPERTRAIL_GOOGLE_CLIENT_ID"] = "test-client.apps.googleusercontent.com"
    os.environ["PAPERTRAIL_GOOGLE_CLIENT_SECRET"] = "test-only-client-secret"
    get_settings.cache_clear()
    connections.sync_limiter._hits.clear()
    calendar_feed.feed_limiter._hits.clear()
    fake = FakeGoogle()
    google.set_transport(httpx.MockTransport(fake))
    yield fake
    google.set_transport(None)
    os.environ.pop("PAPERTRAIL_GOOGLE_CLIENT_ID", None)
    os.environ.pop("PAPERTRAIL_GOOGLE_CLIENT_SECRET", None)
    get_settings.cache_clear()


async def _register(client: Any, tag: str) -> str:
    email = f"{tag}-{uuid.uuid4().hex[:6]}@example.com"
    r = await client.post("/api/auth/register", json={"email": email, "password": PW, "display_name": tag})
    assert r.status_code == 201, r.text
    return str((await client.get("/api/workspaces")).json()[0]["id"])


async def _drain() -> None:
    from papertrail.worker import run_one

    while await run_one():
        pass


async def _connect(client: Any, ws: str, fake: FakeGoogle) -> dict[str, Any]:
    r = await client.get(f"/api/workspaces/{ws}/connections/google/start")
    assert r.status_code == 302, r.text
    target = urlparse(r.headers["location"])
    q = parse_qs(target.query)
    assert target.netloc == "accounts.google.com"
    assert (
        q["scope"] == [google.SCOPE]
        and q["code_challenge_method"] == ["S256"]
        and q["access_type"] == ["offline"]
    )
    assert "pt_oauth" in r.headers["set-cookie"] and "HttpOnly" in r.headers["set-cookie"]
    fake.challenge = q["code_challenge"][0]
    r = await client.get(
        "/api/connections/google/callback", params={"state": q["state"][0], "code": "good-code"}
    )
    assert r.status_code == 302 and r.headers["location"] == f"/w/{ws}/settings?connected=google#email", (
        r.headers
    )
    conns = (await client.get(f"/api/workspaces/{ws}/connections")).json()
    assert len(conns) == 1
    return dict(conns[0])


async def test_gmail_connect_sync_dedupe_and_disconnect(client: Any, fake_google: FakeGoogle) -> None:
    assert (await client.get("/api/meta")).json()["gmail_available"] is True
    ws = await _register(client, "mailer")
    fake_google.messages = {
        "m1": gmail_raw(
            "Scholarship decision",
            "Accept the Global Leaders Scholarship by December 15, 2026.",
            pdf=tiny_pdf("Offer letter: sign and return by December 10, 2026"),
        ),
        "m2": gmail_raw("Tuition reminder", "Your tuition payment of $1,200 is due January 5, 2027."),
    }
    conn = await _connect(client, ws, fake_google)
    assert conn["account_email"] == "student@gmail.com" and conn["status"] == "active" and conn["mine"]
    assert "rt-secret" not in json.dumps(conn)

    await _drain()  # runs sync_email, then ingests what it imported
    docs = (await client.get(f"/api/workspaces/{ws}/documents")).json()
    names = sorted(d["filename"] for d in docs)
    assert names == ["Scholarship decision.eml", "Tuition reminder.eml", "offer.pdf"], names
    emails = [d for d in docs if d["filename"].endswith(".eml")]
    assert all(d["mime"] == "message/rfc822" and d["status"] == "ready" for d in emails), emails
    conn = (await client.get(f"/api/workspaces/{ws}/connections")).json()[0]
    assert conn["imported_count"] == 3 and conn["last_sync_at"]
    assert fake_google.list_queries and "newer_than:60d" in fake_google.list_queries[0]

    # the refresh token is stored encrypted, never as plaintext
    from sqlalchemy import select

    from papertrail.db.models import EmailConnection
    from papertrail.db.session import scoped_session

    async with scoped_session(uuid.UUID(ws)) as s:
        row = (await s.execute(select(EmailConnection))).scalar_one()
    assert row.refresh_token_enc.startswith("v1:") and "rt-secret" not in row.refresh_token_enc

    # second sync imports nothing new
    r = await client.post(f"/api/workspaces/{ws}/connections/{conn['id']}/sync")
    assert r.status_code == 202
    await _drain()
    assert len((await client.get(f"/api/workspaces/{ws}/documents")).json()) == 3

    # custom filter
    r = await client.patch(f"/api/workspaces/{ws}/connections/{conn['id']}", json={"query": "label:school"})
    assert r.status_code == 200 and r.json()["query"] == "label:school"

    # disconnect revokes at Google and forgets the token; documents stay
    assert (await client.delete(f"/api/workspaces/{ws}/connections/{conn['id']}")).status_code == 204
    assert fake_google.revoked == ["rt-secret"]
    assert (await client.get(f"/api/workspaces/{ws}/connections")).json() == []
    assert len((await client.get(f"/api/workspaces/{ws}/documents")).json()) == 3


async def test_gmail_revoked_access_asks_to_reconnect(client: Any, fake_google: FakeGoogle) -> None:
    ws = await _register(client, "revoker")
    conn = await _connect(client, ws, fake_google)
    fake_google.refresh_fails = True
    await _drain()
    conn = (await client.get(f"/api/workspaces/{ws}/connections")).json()[0]
    assert conn["status"] == "error" and "Reconnect" in conn["last_error"]
    r = await client.post(f"/api/workspaces/{ws}/connections/{conn['id']}/sync")
    assert r.status_code == 409 and r.json()["error"]["code"] == "reconnect_required"
    # reconnecting the same account reactivates the same connection
    fake_google.refresh_fails = False
    again = await _connect(client, ws, fake_google)
    assert again["id"] == conn["id"] and again["status"] == "active"


async def test_oauth_callback_rejects_forged_state_and_other_users(
    client: Any, fake_google: FakeGoogle
) -> None:
    ws = await _register(client, "victim")
    r = await client.get(f"/api/workspaces/{ws}/connections/google/start")
    q = parse_qs(urlparse(r.headers["location"]).query)
    fake_google.challenge = q["code_challenge"][0]
    # wrong state
    r = await client.get("/api/connections/google/callback", params={"state": "forged", "code": "good-code"})
    assert r.headers["location"].endswith("connected=error#email")
    # flow cookie is single-use: it was cleared, so even the right state now fails
    r = await client.get(
        "/api/connections/google/callback", params={"state": q["state"][0], "code": "good-code"}
    )
    assert "connected=error" in r.headers["location"] or r.headers["location"] == "/"
    # user cancelled on Google's screen
    r = await client.get(f"/api/workspaces/{ws}/connections/google/start")
    q = parse_qs(urlparse(r.headers["location"]).query)
    r = await client.get(
        "/api/connections/google/callback", params={"state": q["state"][0], "error": "access_denied"}
    )
    assert r.headers["location"].endswith("connected=cancelled#email")
    # a different signed-in user cannot finish someone else's flow
    r = await client.get(f"/api/workspaces/{ws}/connections/google/start")
    q = parse_qs(urlparse(r.headers["location"]).query)
    flow_cookie = client.cookies.get("pt_oauth", path="/api/connections/google")
    client.cookies.clear()
    await _register(client, "attacker")
    client.cookies.set("pt_oauth", flow_cookie, path="/api/connections/google")
    r = await client.get(
        "/api/connections/google/callback", params={"state": q["state"][0], "code": "good-code"}
    )
    assert "connected=error" in r.headers["location"]
    assert (await client.get(f"/api/workspaces/{ws}/connections")).status_code == 404


async def test_gmail_start_when_not_configured(client: Any, database_url: str) -> None:
    ws = await _register(client, "noconfig")
    assert (await client.get("/api/meta")).json()["gmail_available"] is False
    r = await client.get(f"/api/workspaces/{ws}/connections/google/start")
    assert r.status_code == 409 and r.json()["error"]["code"] == "gmail_not_configured"


async def test_calendar_subscription_feed(client: Any, fake_google: FakeGoogle) -> None:
    from papertrail.demo import rendered_fixtures

    ws = await _register(client, "planner")
    assert (await client.get(f"/api/workspaces/{ws}/calendar-feed")).json() == {"url": None}
    from datetime import UTC, datetime

    for name, data in rendered_fixtures(datetime.now(UTC).date())[:3]:
        await client.post(f"/api/workspaces/{ws}/documents", files={"file": (name, data)})
    await _drain()

    url = (await client.post(f"/api/workspaces/{ws}/calendar-feed")).json()["url"]
    path = urlparse(url).path
    assert path.startswith("/api/calendar/") and path.endswith(".ics")
    anonymous = httpx.AsyncClient(transport=client._transport, base_url="http://test")
    async with anonymous:
        r = await anonymous.get(path)
        assert r.status_code == 200 and r.headers["content-type"].startswith("text/calendar")
        assert "private" in r.headers["cache-control"]
        body = r.text
        assert "X-WR-CALNAME:BeagleDocs" in body and body.count("BEGIN:VEVENT") >= 1
        assert (await anonymous.get("/api/calendar/" + "x" * 43 + ".ics")).status_code == 404

        new_url = (await client.post(f"/api/workspaces/{ws}/calendar-feed")).json()["url"]
        assert new_url != url
        assert (await anonymous.get(path)).status_code == 404  # rotated: old link is dead
        assert (await client.delete(f"/api/workspaces/{ws}/calendar-feed")).status_code == 204
        assert (await anonymous.get(urlparse(new_url).path)).status_code == 404


async def test_account_deletion_revokes_gmail(client: Any, fake_google: FakeGoogle) -> None:
    ws = await _register(client, "leaver")
    await _connect(client, ws, fake_google)
    assert (await client.request("DELETE", "/api/account", json={"password": PW})).status_code == 204
    assert fake_google.revoked == ["rt-secret"]


async def test_oauth_callback_survives_expired_session(client: Any, fake_google: FakeGoogle) -> None:
    ws = await _register(client, "slowconsent")
    r = await client.get(f"/api/workspaces/{ws}/connections/google/start")
    q = parse_qs(urlparse(r.headers["location"]).query)
    fake_google.challenge = q["code_challenge"][0]
    flow_cookie = client.cookies.get("pt_oauth", path="/api/connections/google")
    session = client.cookies.get("pt_access")
    client.cookies.clear()  # access cookie expired while on Google's screen
    client.cookies.set("pt_oauth", flow_cookie, path="/api/connections/google")
    r = await client.get(
        "/api/connections/google/callback", params={"state": q["state"][0], "code": "good-code"}
    )
    assert r.headers["location"] == f"/w/{ws}/settings?connected=google#email"
    client.cookies.set("pt_access", session)
    assert len((await client.get(f"/api/workspaces/{ws}/connections")).json()) == 1


async def test_oauth_callback_handles_odd_state(client: Any, fake_google: FakeGoogle) -> None:
    ws = await _register(client, "oddstate")
    await client.get(f"/api/workspaces/{ws}/connections/google/start")
    r = await client.get("/api/connections/google/callback", params={"state": "é☃", "code": "x"})
    assert r.status_code == 302 and "connected=error" in r.headers["location"]
