"""Server-side wording in the user's language for templated text (conflicts, digests, reminder emails).

The planner and agent tools work in English; these functions translate the fixed templates at the edge (API
responses, emails). No model is involved, so this works offline. Titles and quotes from documents are never
translated here: they stay as written (the web app can show a machine translation next to them).
"""

from __future__ import annotations

import re
from datetime import date

ZH_DIGEST = {
    "Overdue": "已逾期",
    "Start today": "今天开始",
    "Due this week": "本周截止",
    "Conflicts": "冲突",
    "due": "截止",
    "no due date": "无截止日期",
}

_CHAIN = re.compile(
    r"^This chain can't make its deadline: (?P<chain>.+)\. It is (?P<n>\d+) day\(s\) short\.$"
)
_SINGLE = re.compile(
    r"^(?P<title>“.+”) can't be finished in time: it needed to start (?P<n>\d+) day\(s\) ago, "
    r"counting the work that must happen first\.$"
)
_ORDER = re.compile(r"^(?P<a>“.+”) is due (?P<n>\d+) day\(s\) after (?P<b>“.+”), but has to be done first\.$")
_OVERLOAD = re.compile(
    r"^(?P<k>\d+) obligations need (?P<v>\d+) days of work in the week starting (?P<day>[A-Z][a-z]{2} \d{2}); "
    r"that is more than (?P<cap>\d+) focused days\.$"
)
_MONTHS = {
    m: i
    for i, m in enumerate(
        ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"], 1
    )
}


def zh_date(d: date | None) -> str:
    return "无截止日期" if d is None else f"{d.month}月{d.day}日"


def conflict_message(message: str, lang: str) -> str:
    if lang != "zh":
        return message
    if m := _CHAIN.match(message):
        return f"这条链来不及完成：{m['chain']}。还差 {m['n']} 天。"
    if m := _SINGLE.match(message):
        return f"{m['title']} 来不及完成：算上需要先完成的工作，{m['n']} 天前就该开始了。"
    if m := _ORDER.match(message):
        return f"{m['a']} 的截止日期比 {m['b']} 晚 {m['n']} 天，但它需要先完成。"
    if m := _OVERLOAD.match(message):
        mon, day = m["day"].split()
        return (
            f"从 {_MONTHS[mon]}月{int(day)}日 开始的那一周，{m['k']} 个事项需要 {m['v']} 天的工作量，"
            f"超过了 {m['cap']} 个专注工作日。"
        )
    return message


def digest_headline(headline: str, lang: str) -> str:
    if lang != "zh":
        return headline
    if headline == "Nothing urgent today.":
        return "今天没有紧急事项。"
    parts = []
    if m := re.search(r"(\d+) overdue", headline):
        parts.append(f"{m[1]} 项已逾期")
    if m := re.search(r"(\d+) to start today", headline):
        parts.append(f"{m[1]} 项今天要开始")
    return "，".join(parts) + "。" if parts else headline


REMINDER = {
    "en": {
        "subject": "Your PaperTrail deadlines for today",
        "greeting": "Hi {name}, here is what needs your attention today.",
        "open": "Open PaperTrail",
        "stop": "Stop these emails",
    },
    "zh": {
        "subject": "PaperTrail：你今天的截止事项",
        "greeting": "{name}，你好！以下是今天需要你关注的事项。",
        "open": "打开 PaperTrail",
        "stop": "不再接收这类邮件",
    },
}
