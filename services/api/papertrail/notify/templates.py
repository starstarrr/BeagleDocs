"""Plain, short emails. Text first; the HTML part escapes every user-supplied string."""

from __future__ import annotations

import html

from papertrail.notify.email import Email


def password_reset(to: str, name: str, link: str) -> Email:
    text = (
        f"Hi {name},\n\n"
        "Someone asked to reset the password for your PaperTrail account. Open this link within 30 minutes to "
        f"choose a new password:\n\n{link}\n\n"
        "If you did not ask for this, ignore this email; your password stays the same.\n\nPaperTrail"
    )
    body = (
        f"<p>Hi {html.escape(name)},</p>"
        "<p>Someone asked to reset the password for your PaperTrail account. Open this link within 30 minutes "
        "to choose a new password:</p>"
        f'<p><a href="{html.escape(link)}">Choose a new password</a></p>'
        "<p>If you did not ask for this, ignore this email; your password stays the same.</p>"
    )
    return Email(to=to, subject="Reset your PaperTrail password", text=text, html=body, kind="password_reset")


def reminder(
    to: str, name: str, sections: list[tuple[str, str, str]], app_url: str, unsubscribe: str
) -> Email:
    """sections: (workspace name, digest text, digest html fragment)."""
    parts_text = [f"Hi {name}, here is what needs your attention today.\n"]
    parts_html = [f"<p>Hi {html.escape(name)}, here is what needs your attention today.</p>"]
    for ws_name, text, frag in sections:
        parts_text.append(f"== {ws_name} ==\n{text}\n")
        parts_html.append(f'<h2 style="font-size:18px">{html.escape(ws_name)}</h2>{frag}')
    parts_text.append(f"Open PaperTrail: {app_url}\nStop these emails: {unsubscribe}")
    parts_html.append(
        f'<p><a href="{html.escape(app_url)}">Open PaperTrail</a> · '
        f'<a href="{html.escape(unsubscribe)}">Stop these emails</a></p>'
    )
    return Email(
        to=to,
        subject="Your PaperTrail deadlines for today",
        text="\n".join(parts_text),
        html="".join(parts_html),
        kind="reminder",
        headers={
            "List-Unsubscribe": f"<{unsubscribe}>",
            "List-Unsubscribe-Post": "List-Unsubscribe=One-Click",
        },
    )
