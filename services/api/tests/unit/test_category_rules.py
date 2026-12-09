"""Keyword rules that sort items when no model is available."""

from __future__ import annotations

from papertrail.categories.service import rule_category
from papertrail.packs import PACKS

STUDENT = list(PACKS["student"].default_categories)


def pick(title: str, names: list[str] = STUDENT, **kw: object) -> str | None:
    args: dict[str, object] = {"kind": "deadline", "quote": "", "filename": "", "amount": None, **kw}
    return rule_category(names, title=title, **args)  # type: ignore[arg-type]


def test_payments_go_to_billing_even_for_school() -> None:
    assert pick("Pay spring term tuition", kind="payment", amount=8420.5) == "Billing"
    assert pick("缴纳春季学期学费", kind="payment") == "Billing"


def test_subject_words_and_file_names() -> None:
    assert pick("Allow three weeks to write a strong letter", filename="prof_chen_reference.eml") == "Study"
    assert pick("Apply to extend your study permit") == "Immigration"
    assert pick("提交奖学金申请") == "Study"
    assert pick("Complete the workplace safety training", filename="coop_offer_letter.txt") == "Work"


def test_nothing_matches_goes_to_other_or_nowhere() -> None:
    assert pick("Water the plants") == "Other"
    assert pick("Water the plants", names=["Study", "Billing"]) is None


def test_user_named_categories_match_their_own_words() -> None:
    names = [*STUDENT, "Volunteering", "健身"]
    assert pick("Sign up for the volunteering fair shift") == "Other"  # not in the default list
    assert pick("Sign up for the volunteering fair shift", names=names) == "Volunteering"
    assert pick("续费健身房会员", names=names) == "健身"
