"""Domain packs: one engine, different vocabularies. A pack only changes prompts, labels and examples;
data, retrieval, planning and security are shared."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Pack:
    key: str
    label: str
    extraction_focus: str
    agent_persona: str
    starter_questions: tuple[str, ...]
    # Categories a new workspace starts with (English keys; the web app shows them in the reader's language).
    default_categories: tuple[str, ...] = ("Other",)


PACKS: dict[str, Pack] = {
    "student": Pack(
        key="student",
        label="Student",
        extraction_focus=(
            "The reader is a university student. Look for application and scholarship deadlines, required "
            "documents (transcripts, reference letters, essays), co-op and internship steps, course and "
            "graduation requirements, tuition payments, study-permit or immigration obligations."
        ),
        agent_persona="a calm academic advisor who knows the student's documents",
        starter_questions=(
            "What do I need to do in the next two weeks?",
            "Which deadlines conflict with each other?",
            "What documents am I still missing for my scholarship application?",
            "Draft an email asking my professor for a reference letter.",
        ),
        default_categories=("Study", "Billing", "Work", "Immigration", "Other"),
    ),
    "personal": Pack(
        key="personal",
        label="Personal",
        extraction_focus=(
            "The reader is managing personal and household paperwork. Look for bill due dates, subscription "
            "renewals and cancellation windows, insurance and lease terms, government letters and the actions "
            "or replies they demand, appointment dates, amounts owed."
        ),
        agent_persona="a careful personal assistant for life admin",
        starter_questions=(
            "What bills or renewals are coming up this month?",
            "When must I give notice to end my lease?",
            "Summarize what this government letter asks me to do.",
        ),
        default_categories=("Billing", "Housing", "Insurance", "Government & ID", "Other"),
    ),
    "business": Pack(
        key="business",
        label="Business",
        extraction_focus=(
            "The reader runs a small team. Look for contract renewal and termination notice periods, payment "
            "terms, compliance and reporting deadlines, policy requirements, deliverables and their owners."
        ),
        agent_persona="an operations analyst focused on contracts and compliance",
        starter_questions=(
            "Which contracts auto-renew in the next 90 days?",
            "What are our reporting deadlines this quarter?",
            "List obligations that have no owner yet.",
        ),
        default_categories=("Billing", "Contracts", "Tax & compliance", "Clients & projects", "Other"),
    ),
}


def get_pack(key: str) -> Pack:
    return PACKS.get(key, PACKS["student"])
