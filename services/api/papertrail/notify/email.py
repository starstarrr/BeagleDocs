"""Outbound email. One interface, two backends:

- `log` (dev/test default): nothing leaves the machine; the message is kept in memory for tests and only
  its metadata is logged (never the body: it can hold a reset link or document titles).
- `smtp`: any provider that speaks SMTP with STARTTLS (Azure Communication Services, Resend, Mailgun, a Gmail
  app password). Credentials come from the environment only.
"""

from __future__ import annotations

import asyncio
import logging
import smtplib
import ssl
from dataclasses import dataclass, field
from email.message import EmailMessage
from typing import Protocol

from papertrail.core.config import Settings, get_settings
from papertrail.core.errors import UpstreamError

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class Email:
    to: str
    subject: str
    text: str
    html: str | None = None
    kind: str = "generic"
    headers: dict[str, str] = field(default_factory=dict)


class EmailSender(Protocol):
    name: str

    async def send(self, email: Email) -> None: ...


class LogSender:
    name = "log"

    def __init__(self) -> None:
        self.sent: list[Email] = []

    async def send(self, email: Email) -> None:
        self.sent.append(email)
        log.info("email_logged", extra={"kind": email.kind, "chars": len(email.text)})


class SmtpSender:
    name = "smtp"

    def __init__(self, settings: Settings) -> None:
        self.host = settings.smtp_host
        self.port = settings.smtp_port
        self.username = settings.smtp_username
        self.password = settings.smtp_password.get_secret_value()
        self.sender = settings.email_from

    def _send_sync(self, msg: EmailMessage) -> None:
        context = ssl.create_default_context()
        with smtplib.SMTP(self.host, self.port, timeout=20) as smtp:
            smtp.starttls(context=context)
            if self.username:
                smtp.login(self.username, self.password)
            smtp.send_message(msg)

    async def send(self, email: Email) -> None:
        msg = EmailMessage()
        msg["From"] = self.sender
        msg["To"] = email.to
        msg["Subject"] = email.subject
        for k, v in email.headers.items():
            msg[k] = v
        msg.set_content(email.text)
        if email.html:
            msg.add_alternative(email.html, subtype="html")
        try:
            await asyncio.to_thread(self._send_sync, msg)
        except (smtplib.SMTPException, OSError) as e:
            log.warning("email_send_failed", extra={"kind": email.kind, "error": type(e).__name__})
            raise UpstreamError("Email could not be sent", code="email_failed") from e
        log.info("email_sent", extra={"kind": email.kind})


_sender: EmailSender | None = None


def get_sender() -> EmailSender:
    global _sender
    if _sender is None:
        s = get_settings()
        _sender = SmtpSender(s) if s.email_backend == "smtp" and s.smtp_host else LogSender()
    return _sender


def set_sender(sender: EmailSender | None) -> None:
    """Test hook."""
    global _sender
    _sender = sender
