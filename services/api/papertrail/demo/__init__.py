"""Demo workspaces: synthetic documents with dates relative to the day the demo is created, so a visitor always
sees upcoming deadlines. Student (the main demo): a dependency conflict, an overloaded week and a duplicate.
Personal: bills, an auto-renewal and a lease notice period. Business: contracts with notice periods, a filing
deadline and a client chain that cannot make its date."""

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
PACK_FILES: dict[str, list[str]] = {
    "student": ORDER,
    "personal": [
        "personal/apartment_lease.txt",
        "personal/streaming_renewal.eml",
        "personal/car_insurance.txt",
        "personal/hydro_bill.txt",
        "personal/passport_letter.txt",
    ],
    "business": [
        "business/saas_agreement.txt",
        "business/office_lease.md",
        "business/vendor_invoice.txt",
        "business/gst_reminder.txt",
        "business/client_email.eml",
        "business/statement_of_work.md",
    ],
}
PACK_WORKSPACE = {
    "student": "Demo: Alex's semester",
    "personal": "Demo: Alex's household",
    "business": "Demo: Northwind Studio",
}
PACK_FACT = {
    "student": "I'm an international Computer Science student in my third year.",
    "personal": "I rent an apartment and pay my own bills and insurance.",
    "business": "I run Northwind Studio, a five-person design and software studio.",
}


def render(template: str, today: date) -> str:
    def sub(m: re.Match[str]) -> str:
        d = today + timedelta(days=int(m.group(1)))
        if m.group(2) == "long":
            return f"{d.strftime('%A, %B')} {d.day}, {d.year}"
        if m.group(2) == "short":
            return f"{d.strftime('%B')} {d.day}"
        return d.strftime("%a, %d %b %Y 09:14:00 -0800")

    return _TOKEN.sub(sub, template)


def rendered_fixtures(today: date, pack: str = "student") -> list[tuple[str, bytes]]:
    return [
        (Path(name).name, render((FIXTURES / name).read_text(encoding="utf-8"), today).encode())
        for name in PACK_FILES[pack]
    ]


async def seed_demo_workspace(
    workspace_id: uuid.UUID,
    user_id: uuid.UUID,
    today: date | None = None,
    inline: bool = False,
    pack: str = "student",
) -> None:
    """inline=True ingests now (tests, evals); otherwise jobs are queued and the UI shows live progress."""
    today = today or datetime.now(UTC).date()
    ids: list[uuid.UUID] = []
    async with scoped_session(workspace_id) as s:
        s.add(
            MemoryFact(
                workspace_id=workspace_id,
                source="user",
                text=PACK_FACT[pack],
            )
        )
        for name, data in rendered_fixtures(today, pack):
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
