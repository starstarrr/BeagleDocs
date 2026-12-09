"""Server-provided interface text (starter questions) must have a Chinese entry in the web dictionary."""

from __future__ import annotations

import json
from pathlib import Path

from papertrail.packs import PACKS

ZH_FILE = Path(__file__).resolve().parents[4] / "apps/web/src/lib/zh.ts"


def test_every_starter_question_has_a_chinese_translation() -> None:
    text = ZH_FILE.read_text(encoding="utf-8")
    missing = [
        q
        for pack in PACKS.values()
        for q in pack.starter_questions
        if f"{json.dumps(q, ensure_ascii=False)}:" not in text
    ]
    assert missing == []


def test_every_default_category_has_a_chinese_name() -> None:
    text = ZH_FILE.read_text(encoding="utf-8")
    missing = [
        name
        for pack in PACKS.values()
        for name in pack.default_categories
        if f"{json.dumps(name, ensure_ascii=False)}:" not in text
    ]
    assert missing == []


def test_conflict_and_digest_templates_in_chinese() -> None:
    from papertrail.i18n import conflict_message, digest_headline

    chain = "This chain can't make its deadline: “Send CV” → “Allow three weeks to write the letter”. It is 4 day(s) short."
    assert (
        conflict_message(chain, "zh")
        == "这条链来不及完成：“Send CV” → “Allow three weeks to write the letter”。还差 4 天。"
    )
    assert conflict_message(chain, "en") == chain
    single = "“Pay tuition” can't be finished in time: it needed to start 2 day(s) ago, counting the work that must happen first."
    assert conflict_message(single, "zh").startswith("“Pay tuition” 来不及完成")
    order = "“Letter” is due 3 day(s) after “Application”, but has to be done first."
    assert conflict_message(order, "zh") == "“Letter” 的截止日期比 “Application” 晚 3 天，但它需要先完成。"
    overload = (
        "3 obligations need 7 days of work in the week starting Dec 29; that is more than 5 focused days."
    )
    assert (
        conflict_message(overload, "zh")
        == "从 12月29日 开始的那一周，3 个事项需要 7 天的工作量，超过了 5 个专注工作日。"
    )
    assert digest_headline("2 overdue, 1 to start today.", "zh") == "2 项已逾期，1 项今天要开始。"
    assert digest_headline("Nothing urgent today.", "zh") == "今天没有紧急事项。"


def test_reminder_email_in_chinese_keeps_unsubscribe_headers() -> None:
    from papertrail.notify.templates import reminder

    mail = reminder(
        "a@example.com", "小明", [("学期", "text", "<p>x</p>")], "https://app", "https://app/unsub", lang="zh"
    )
    assert mail.subject == "BeagleDocs：你今天的截止事项"
    assert "小明，你好" in mail.text and "不再接收这类邮件" in mail.html
    assert mail.headers["List-Unsubscribe-Post"] == "List-Unsubscribe=One-Click"
