"""Google OAuth 2.0 (authorization code + PKCE) and the read-only Gmail API, over plain httpx.

Scope: https://www.googleapis.com/auth/gmail.readonly only. PaperTrail never sends, deletes or labels mail.
"""

from __future__ import annotations

import base64
import hashlib
import secrets
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlencode

import httpx

from papertrail.core.config import get_settings
from papertrail.core.errors import AppError, UpstreamError

AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URL = "https://oauth2.googleapis.com/token"  # noqa: S105 - endpoint, not a secret
REVOKE_URL = "https://oauth2.googleapis.com/revoke"
GMAIL = "https://gmail.googleapis.com/gmail/v1/users/me"
SCOPE = "https://www.googleapis.com/auth/gmail.readonly"

_transport: httpx.AsyncBaseTransport | None = None  # tests swap in httpx.MockTransport


def set_transport(transport: httpx.AsyncBaseTransport | None) -> None:
    global _transport
    _transport = transport


def _client() -> httpx.AsyncClient:
    return httpx.AsyncClient(timeout=20, transport=_transport)


class ReauthRequired(AppError):
    """The refresh token was revoked or expired: the user must reconnect."""

    status_code = 409
    code = "reconnect_required"


def configured() -> bool:
    s = get_settings()
    return bool(s.google_client_id and s.google_client_secret.get_secret_value())


def redirect_uri() -> str:
    return get_settings().public_base_url.rstrip("/") + "/api/connections/google/callback"


def new_pkce() -> tuple[str, str]:
    verifier = secrets.token_urlsafe(48)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    return verifier, challenge


def authorization_url(state: str, code_challenge: str, login_hint: str | None = None) -> str:
    params = {
        "client_id": get_settings().google_client_id,
        "redirect_uri": redirect_uri(),
        "response_type": "code",
        "scope": SCOPE,
        "access_type": "offline",
        "prompt": "consent",  # always returns a refresh token
        "include_granted_scopes": "true",
        "state": state,
        "code_challenge": code_challenge,
        "code_challenge_method": "S256",
    }
    if login_hint:
        params["login_hint"] = login_hint
    return f"{AUTH_URL}?{urlencode(params)}"


@dataclass(frozen=True)
class Tokens:
    access_token: str
    refresh_token: str | None
    scope: str


async def _token_request(data: dict[str, str]) -> dict[str, Any]:
    s = get_settings()
    data = {
        **data,
        "client_id": s.google_client_id,
        "client_secret": s.google_client_secret.get_secret_value(),
    }
    async with _client() as c:
        try:
            r = await c.post(TOKEN_URL, data=data)
        except httpx.HTTPError as e:
            raise UpstreamError("Google is unreachable", code="google_unreachable") from e
    body: dict[str, Any] = (
        r.json() if r.headers.get("content-type", "").startswith("application/json") else {}
    )
    if r.status_code == 400 and body.get("error") == "invalid_grant":
        raise ReauthRequired("Gmail access was revoked or expired; reconnect Gmail")
    if r.status_code >= 400:
        raise UpstreamError(f"Google token error {r.status_code}", code="google_token_error")
    return body


async def exchange_code(code: str, verifier: str) -> Tokens:
    body = await _token_request(
        {
            "code": code,
            "code_verifier": verifier,
            "grant_type": "authorization_code",
            "redirect_uri": redirect_uri(),
        }
    )
    return Tokens(str(body["access_token"]), body.get("refresh_token"), str(body.get("scope", "")))


async def refresh(refresh_token: str) -> str:
    body = await _token_request({"refresh_token": refresh_token, "grant_type": "refresh_token"})
    return str(body["access_token"])


async def revoke(token: str) -> None:
    """Best effort: a failure here must not stop the local disconnect."""
    async with _client() as c:
        try:
            await c.post(REVOKE_URL, params={"token": token})
        except httpx.HTTPError:
            pass


async def _get(access_token: str, path: str, params: dict[str, str] | None = None) -> dict[str, Any]:
    async with _client() as c:
        try:
            r = await c.get(
                f"{GMAIL}{path}", params=params, headers={"Authorization": f"Bearer {access_token}"}
            )
        except httpx.HTTPError as e:
            raise UpstreamError("Gmail is unreachable", code="gmail_unreachable") from e
    if r.status_code == 401:
        raise ReauthRequired("Gmail access was revoked; reconnect Gmail")
    if r.status_code >= 400:
        raise UpstreamError(f"Gmail API error {r.status_code}", code="gmail_error")
    data: dict[str, Any] = r.json()
    return data


async def profile_email(access_token: str) -> str:
    return str((await _get(access_token, "/profile"))["emailAddress"])


async def list_message_ids(access_token: str, query: str, limit: int) -> list[str]:
    data = await _get(access_token, "/messages", {"q": query, "maxResults": str(limit)})
    return [str(m["id"]) for m in data.get("messages", [])]


async def get_raw_message(access_token: str, message_id: str) -> bytes:
    data = await _get(access_token, f"/messages/{message_id}", {"format": "raw"})
    raw = str(data["raw"])
    return base64.urlsafe_b64decode(raw + "=" * (-len(raw) % 4))
