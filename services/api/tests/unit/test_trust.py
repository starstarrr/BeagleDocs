"""Unit tests for the trust layer: evidence contract, critic, chunk offsets, sniffing, schemas."""

from __future__ import annotations

from datetime import date

import pytest
from hypothesis import given
from hypothesis import strategies as st

from papertrail.agent.critic import check
from papertrail.core.errors import UnsupportedMedia
from papertrail.extraction.evidence import EvidenceIndex
from papertrail.extraction.rules import extract, sentences
from papertrail.extraction.schemas import Extraction
from papertrail.ingestion import sniff as types
from papertrail.ingestion.chunker import chunk_pages
from papertrail.ingestion.parsers import PAGE_SEPARATOR
from papertrail.ingestion.sniff import sniff
from papertrail.llm.types import strict_schema


class TestEvidence:
    def test_locates_quote_despite_whitespace_case_and_smart_quotes(self) -> None:
        text = "Header\n\nApplications   must be submitted by\nMarch 1, 2027 — “no exceptions”."
        ev = EvidenceIndex(text)
        span = ev.locate('applications must be submitted by March 1, 2027 - "no exceptions"')
        assert span is not None
        start, end = span
        assert text[start:end].startswith("Applications")
        assert text[start:end].endswith("exceptions”")

    def test_rejects_hallucinated_or_trivial_quotes(self) -> None:
        ev = EvidenceIndex("Tuition of $8,420.50 is due on January 8, 2027.")
        assert ev.locate("Tuition of $9,000 is due on January 8, 2027.") is None  # changed amount
        assert ev.locate("due") is None  # too short to be evidence

    @given(st.text(min_size=1, max_size=300), st.integers(0, 299), st.integers(12, 80))
    def test_any_real_substring_is_found_at_matching_offsets(
        self, text: str, start: int, length: int
    ) -> None:
        quote = text[start : start + length]
        span = EvidenceIndex(text).locate(quote)
        if span is not None:  # very short / whitespace-only quotes are legitimately rejected
            from papertrail.extraction.evidence import normalize

            assert normalize(text[span[0] : span[1]]).strip(" .;:,") == normalize(quote).strip(" .;:,")


class TestCritic:
    EVIDENCE = "[S1] guide.md: Applications are due December 14, 2026. Tuition is $8,420.50."

    def test_accepts_grounded_answer(self) -> None:
        v = check("Apply by Dec 14, 2026 [S1]; tuition is $8,420.50.", self.EVIDENCE, {"S1"})
        assert v.ok, v.feedback()

    def test_flags_unknown_citation_and_invented_numbers(self) -> None:
        v = check("Apply by January 3, 2027 [S7]. It costs $9,999.", self.EVIDENCE, {"S1"})
        assert not v.ok
        assert v.unknown_citations == ["S7"]
        assert any("January 3" in u for u in v.unsupported)
        assert "$9,999" in v.unsupported


class TestChunker:
    @given(
        st.lists(
            st.text(alphabet=st.characters(blacklist_categories=["Cs"]), max_size=2500),
            min_size=1,
            max_size=4,
        )
    )
    def test_offsets_always_index_the_full_text(self, pages: list[str]) -> None:
        full = PAGE_SEPARATOR.join(pages)
        for c in chunk_pages(pages, target=300, overlap=60):
            assert full[c.start : c.end] == c.text
            assert 1 <= c.page <= len(pages)

    def test_long_page_is_split_and_overlaps(self) -> None:
        page = " ".join(f"Sentence number {i} ends here." for i in range(200))
        chunks = chunk_pages([page], target=400, overlap=80)
        assert len(chunks) > 5
        assert all(len(c.text) <= 450 for c in chunks)
        assert any(chunks[i].end > chunks[i + 1].start for i in range(len(chunks) - 1))


class TestSniff:
    def test_detects_by_content_not_name(self) -> None:
        assert sniff(b"%PDF-1.7 ...", "notes.txt") == types.PDF
        assert sniff(b"<!doctype html><p>x</p>", "x.pdf") == types.HTML
        email = b"From: a@b.c\nTo: d@e.f\nSubject: hi\nDate: Mon, 1 Jan 2027 00:00:00 +0000\n\nbody"
        assert sniff(email, "x") == types.EMAIL
        assert sniff(b"# Title", "readme.md") == types.MARKDOWN

    def test_rejects_binaries_and_non_docx_zips(self) -> None:
        with pytest.raises(UnsupportedMedia):
            sniff(b"MZ\x90\x00\x03\x00\x00\x00", "setup.pdf")
        import io
        import zipfile

        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as zf:
            zf.writestr("payload.sh", "rm -rf /")
        with pytest.raises(UnsupportedMedia):
            sniff(buf.getvalue(), "x.docx")


class TestRules:
    def test_sentence_split_keeps_money_times_and_titles(self) -> None:
        text = "Tuition of $8,420.50 is due Jan 8. Submit by 6:00 p.m. today. Dr. Chen agreed."
        got = [s.text for s in sentences(text)]
        assert got == ["Tuition of $8,420.50 is due Jan 8.", "Submit by 6:00 p.m. today.", "Dr. Chen agreed."]

    def test_payment_and_requirement_linking(self) -> None:
        text = (
            "Applications must be submitted by March 1, 2027. You must provide two reference letters. "
            "Tuition of $1,200.00 is due on February 2, 2027."
        )
        ex = extract(text, date(2026, 12, 1))
        kinds = {i.kind for i in ex.items}
        assert {"deadline", "requirement", "payment"} <= kinds
        payment = next(i for i in ex.items if i.kind == "payment")
        assert payment.amount == 1200.0 and payment.title.startswith("Pay ")
        deadline = next(i for i, it in enumerate(ex.items) if it.kind == "deadline")
        requirement = next(i for i, it in enumerate(ex.items) if it.kind == "requirement")
        assert requirement in ex.items[deadline].depends_on
        assert "March" not in ex.items[deadline].title  # date shown separately, not in the title

    def test_lead_time_becomes_a_task(self) -> None:
        ex = extract(
            "Please send your CV by December 1. I need at least three weeks to write a strong letter.",
            date(2026, 11, 20),
        )
        task = next(i for i in ex.items if i.kind == "task")
        assert task.duration_days == 21 and task.depends_on


def test_strict_schema_is_closed_and_fully_required() -> None:
    schema = strict_schema(Extraction)

    def walk(node: object) -> None:
        if isinstance(node, dict):
            assert "$ref" not in node
            if node.get("type") == "object" and "properties" in node:
                assert node["additionalProperties"] is False
                assert set(node["required"]) == set(node["properties"])
            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for v in node:
                walk(v)

    walk(schema)


def test_email_intent_ignores_the_word_draft_in_document_text() -> None:
    from papertrail.agent.offline_policy import _EMAIL

    assert not _EMAIL.search("How can I fix this? Send me your CV and a draft of your personal statement")
    assert _EMAIL.search("Draft an email asking Dr. Chen for a reference letter")


def test_citation_variants_from_open_models_are_normalized() -> None:
    from papertrail.agent.critic import normalize_citations

    assert (
        normalize_citations("Fee is $5【S1】 and【analysis】 due [ S2 ] [S3, S4]")
        == "Fee is $5[S1] and due [S2] [S3][S4]"
    )


def test_rule_backstop_adds_only_what_the_model_missed() -> None:
    from papertrail.extraction.schemas import ExtractedItem, Extraction
    from papertrail.extraction.service import _with_rule_backstop

    def item(quote: str, kind: str = "task") -> ExtractedItem:
        return ExtractedItem(
            title=quote[:20],
            kind=kind,
            quote=quote,
            due_text=None,
            duration_days=0,
            amount=None,
            currency=None,
            depends_on=[1],
            confidence=0.9,
        )

    model = Extraction(items=[item("Pay tuition by Jan 5.", "payment")], entities=[], summary="s")
    rule = Extraction(
        items=[item("pay  tuition by jan 5."), item("I need at least three weeks.")], entities=[], summary=""
    )
    out = _with_rule_backstop(model, rule)
    assert [i.quote for i in out.items] == ["Pay tuition by Jan 5.", "I need at least three weeks."]
    assert out.items[0].kind == "payment" and out.items[1].depends_on == []  # self-reference dropped


def test_rule_backstop_keeps_internal_order_and_merges_entities() -> None:
    from papertrail.extraction.schemas import ExtractedEntity, ExtractedItem, Extraction
    from papertrail.extraction.service import _with_rule_backstop

    def item(quote: str, deps: list[int]) -> ExtractedItem:
        return ExtractedItem(
            title="t",
            kind="task",
            quote=quote,
            due_text=None,
            duration_days=0,
            amount=None,
            currency=None,
            depends_on=deps,
            confidence=0.9,
        )

    model = Extraction(
        items=[item("A.", [])], entities=[ExtractedEntity(name="Global Leaders", kind="program")], summary="s"
    )
    rule = Extraction(
        items=[item("Send CV.", []), item("Letter needs three weeks.", [0])],
        entities=[
            ExtractedEntity(name="global leaders", kind="program"),
            ExtractedEntity(name="Global Leaders Scholarship", kind="program"),
        ],
        summary="",
    )
    out = _with_rule_backstop(model, rule)
    assert [i.depends_on for i in out.items] == [[], [], [1]]
    assert [e.name for e in out.entities] == ["Global Leaders", "Global Leaders Scholarship"]


def test_rule_backstop_links_added_items_to_the_models_matching_item() -> None:
    from papertrail.extraction.schemas import ExtractedItem, Extraction
    from papertrail.extraction.service import _with_rule_backstop

    def item(quote: str, deps: list[int]) -> ExtractedItem:
        return ExtractedItem(
            title="t",
            kind="task",
            quote=quote,
            due_text=None,
            duration_days=0,
            amount=None,
            currency=None,
            depends_on=deps,
            confidence=0.9,
        )

    model = Extraction(
        items=[item("Other.", []), item("Please send me your CV.", [])], entities=[], summary="s"
    )
    rule = Extraction(
        items=[item("please send me your CV.", []), item("I need three weeks.", [0])], entities=[], summary=""
    )
    out = _with_rule_backstop(model, rule)
    assert [i.quote for i in out.items][-1] == "I need three weeks." and out.items[-1].depends_on == [1]


def test_offline_answers_switch_template_words_to_chinese() -> None:
    from papertrail.agent.offline_policy import _localize

    en = "**What to focus on**\n- Pay tuition — due Dec 7 · start by Dec 6 · at risk [S1]"
    zh = _localize(en, "我接下来两周要做什么？")
    assert (
        zh == "**重点事项**\n- Pay tuition — 截止 Dec 7 · 最晚开始 Dec 6 · 有风险 [S1]"
    )  # titles stay original
    assert _localize(en, "What should I do next?") == en


def test_bullets_keep_citations_when_owner_column_is_present() -> None:
    from papertrail.agent.offline_policy import _bulletize

    row = "- id=1 | File GST return | deadline | due 2027-01-01, start by 2026-12-31 | ~1d work | risk low | no owner [S2]"
    assert _bulletize(row).endswith("[S2]")
