"""Demo workspace: synthetic student documents with dates relative to the day the demo is created,
so a judge always sees upcoming deadlines, a dependency conflict, an overloaded week and a duplicate."""

from __future__ import annotations

import hashlib
import re
import uuid
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

from papertrail.core.storage import get_store
from papertrail.db.models import Document, MemoryFact
from papertrail.db.session import scoped_session
from papertrail.ingestion.pipeline import ingest_document
from papertrail.ingestion.sniff import sniff
from papertrail.jobs.queue import enqueue

FIXTURES = Path(__file__).parent / "fixtures"
_TOKEN = re.compile(r"\{\{D([+-]\d+)\|(long|short|email)\}\}")
ORDER = [
    "scholarship_guide.md",
    "prof_chen_reference.eml",
    "coop_offer_letter.txt",
    "study_permit_notice.txt",
    "tuition_statement.html",
    "cpsc310_syllabus.md",
    "tuition_statement_forwarded.txt",
]


def render(template: str, today: date) -> str:
    def sub(m: re.Match[str]) -> str:
        d = today + timedelta(days=int(m.group(1)))
        if m.group(2) == "long":
            return f"{d.strftime('%A, %B')} {d.day}, {d.year}"
        if m.group(2) == "short":
            return f"{d.strftime('%B')} {d.day}"
        return d.strftime("%a, %d %b %Y 09:14:00 -0800")

    return _TOKEN.sub(sub, template)


def rendered_fixtures(today: date) -> list[tuple[str, bytes]]:
    return [(name, render((FIXTURES / name).read_text(encoding="utf-8"), today).encode()) for name in ORDER]


async def seed_demo_workspace(
    workspace_id: uuid.UUID, user_id: uuid.UUID, today: date | None = None, inline: bool = False
) -> None:
    """inline=True ingests now (tests, evals); otherwise jobs are queued and the UI shows live progress."""
    today = today or datetime.now(UTC).date()
    ids: list[uuid.UUID] = []
    async with scoped_session(workspace_id) as s:
        s.add(
            MemoryFact(
                workspace_id=workspace_id,
                source="user",
                text="I'm an international Computer Science student in my third year.",
            )
        )
        for name, data in rendered_fixtures(today):
            doc_id = uuid.uuid4()
            key = f"{workspace_id}/{doc_id}"
            mime = sniff(data, name)
            await get_store().put(key, data, mime)
            s.add(
                Document(
                    id=doc_id,
                    workspace_id=workspace_id,
                    uploaded_by=user_id,
                    filename=name,
                    mime=mime,
                    size_bytes=len(data),
                    sha256=hashlib.sha256(data).hexdigest(),
                    blob_key=key,
                )
            )
            ids.append(doc_id)
            if not inline:
                await s.flush()
                enqueue(s, "ingest_document", workspace_id, {"document_id": str(doc_id)})
    if not inline:
        return
    for doc_id in ids:  # in order, so the forwarded copy is detected as a duplicate of the original
        await ingest_document(workspace_id, doc_id)
