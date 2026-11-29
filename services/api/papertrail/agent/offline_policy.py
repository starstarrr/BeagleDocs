"""Rule-based policy used by the offline provider. Same tools, same loop as a real model.

Turn 1 (only the user's question so far): pick tools by intent. Turn 2 (tool results present): compose an
answer from the results, citing the [S#] labels they contain. Deterministic, so evals and CI are stable.
"""

from __future__ import annotations

import re
from datetime import date

from papertrail.llm.types import Message, ToolCall, ToolSpec

_EMAIL_INTENT = re.compile(
    r"\be-?mail\b|\bwrite (?:to|a note to)\b|\bdraft (?:an?|the|my)? ?(?:e-?mail|message|note|reply)\b|邮件|写信",
    re.I,
)
_INTENTS: list[tuple[re.Pattern[str], list[tuple[str, dict[str, object]]]]] = [
    (re.compile(r"conflict|clash|overlap|impossible|冲突|撞", re.I), [("analyze_conflicts", {})]),
    (
        re.compile(r"email|e-mail|draft|write to|message (my|the)|邮件|写信", re.I),
        [("plan_next_steps", {"days": 30})],
    ),
    (
        re.compile(
            r"no owner|unassigned|not assigned|nobody owns|who owns|without an? owner|没人负责|负责人", re.I
        ),
        [("list_obligations", {"kind": "any", "assignee": "unassigned"})],
    ),
    (
        re.compile(r"assigned to me|my tasks|i own|我负责", re.I),
        [("list_obligations", {"kind": "any", "assignee": "me"})],
    ),
    (
        re.compile(r"renew|auto-?renew|notice|cancel|terminat|lease|subscription|续约|续订|退租", re.I),
        [("list_obligations", {"kind": "any", "assignee": "any"})],
    ),
    (
        re.compile(r"missing|still need|require|documents? (do )?i need|材料|还缺", re.I),
        [("list_obligations", {"kind": "requirement", "assignee": "any"})],
    ),
    (
        re.compile(
            r"week|next|todo|to-do|should i|plan|upcoming|soon|priorit|due|deadline|本周|接下来|计划|截止",
            re.I,
        ),
        [("plan_next_steps", {"days": 14}), ("analyze_conflicts", {})],
    ),
    (re.compile(r"\b(i am|i'm|my program|remember)\b|我是|记住", re.I), [("remember_fact", {})]),
]


_EMAIL = re.compile(
    r"\be-?mail\b|\bwrite (?:to|a note to)\b|\bdraft (?:an?|the|my)? ?(?:e-?mail|message|note|reply)\b|邮件|写信",
    re.I,
)
_NAME = re.compile(r"\b(?:Dr|Prof|Professor|Mr|Ms|Mrs)\.?\s+([A-Z][a-z]+)")


def draft_email(question: str, turn: list[Message]) -> dict[str, object]:
    """Template draft grounded in the plan the tools returned (offline mode has no model to write prose)."""
    name = _NAME.search(question)
    greeting = f"Dear {('Dr. ' + name.group(1)) if name else '[Name]'},"
    plan = next((m.content for m in turn if m.role == "tool" and "Priority order" in m.content), "")
    due_phrase = ""
    for line in plan.splitlines():
        due = re.search(r"due (\d{4}-\d{2}-\d{2})", line)
        if due and re.search(r"applica|submi", line, re.I):
            due_phrase = f" due on {_pretty_date(due.group(1))}"
            break
    wants_reference = re.search(r"reference|recommend", question, re.I)
    if wants_reference:
        middle = (
            f"I'm preparing an application{due_phrase}, and I would be very grateful if you could write a reference "
            "letter for me. I can send my CV and a draft of my personal statement today, and I'm happy to share "
            "anything else that would help."
        )
    else:
        middle = f"I'm working on an upcoming deadline{due_phrase} and would appreciate your help with it."
    body = f"{greeting}\n\nI hope you are well. {middle}\n\nThank you for your time,\n[Your name]"
    return {
        "to": "",
        "subject": "Reference letter request" if wants_reference else "Request about a deadline",
        "body": body,
    }


def _last_user(messages: list[Message]) -> tuple[int, str]:
    for i in range(len(messages) - 1, -1, -1):
        if messages[i].role == "user":
            return i, messages[i].content
    return -1, ""


def decide(messages: list[Message], tools: list[ToolSpec]) -> tuple[str, list[ToolCall]]:
    idx, question = _last_user(messages)
    results = [m for m in messages[idx + 1 :] if m.role == "tool"]
    available = {t.name for t in tools}
    if not results:
        for pattern, plan in _INTENTS:
            if pattern.search(question):
                calls = []
                for n, (name, args) in enumerate(plan):
                    if name not in available:
                        continue
                    if name == "remember_fact":
                        args = {"fact": question.strip()[:300]}
                    calls.append(ToolCall(f"offline_{n}", name, dict(args)))
                calls.append(ToolCall("offline_s", "search_documents", {"query": question[:300], "k": 4}))
                return "", calls
        return "", [ToolCall("offline_0", "search_documents", {"query": question[:300], "k": 5})]
    turn = messages[idx + 1 :]
    called = {c.name for m in turn if m.role == "assistant" for c in m.tool_calls}
    if _EMAIL.search(question) and "propose_email" in available and "propose_email" not in called:
        return "", [ToolCall("offline_email", "propose_email", draft_email(question, turn))]
    return compose(question, turn), []


def _first_sentence_with(text: str, words: set[str]) -> str:
    best, best_score = "", 0
    for sent in re.split(r"(?<=[.!?])\s+|\n+", text):
        score = sum(1 for w in words if w in sent.lower())
        if score > best_score and 20 <= len(sent) <= 400:
            best, best_score = sent.strip(), score
    return best


_CJK = re.compile(r"[\u4e00-\u9fff]")
# Offline answers are templates; for a question asked in Chinese the template words switch to Chinese. Titles and
# quotes come from the documents and stay in their original language.
_ZH_PHRASES: list[tuple[str, str]] = [
    (
        "I prepared an email draft for you to review in the approval card above. Nothing is sent until you "
        "approve it, and then it opens in your own mail app. ",
        "我在上方的确认卡片里准备了一封邮件草稿。你确认之前不会发送，确认后会在你自己的邮箱应用里打开。",
    ),
    (
        "_Offline mode writes a template; connect a model for a tailored draft._",
        "_离线模式只能生成模板；接入模型后可以写出针对你情况的草稿。_",
    ),
    ("Got it, I'll remember:", "记住了："),
    ("**What to focus on**", "**重点事项**"),
    ("**Requirements found in your documents**", "**文档中的要求**"),
    ("**Open obligations without an owner**", "**还没有负责人的事项**"),
    ("**Open obligations assigned to you**", "**分配给你的事项**"),
    ("**Open obligations**", "**未完成的事项**"),
    ("**Conflicts to fix**", "**需要解决的冲突**"),
    ("**Ways to fix**", "**解决办法**"),
    (": none right now.", "：目前没有。"),
    ("Related passages: ", "相关段落："),
    ("Sources: ", "来源："),
    ("No conflicts: every obligation can be met in order.", "没有冲突：所有事项都能按顺序完成。"),
    (
        "I couldn't find anything about that in this workspace's documents. Try uploading the relevant "
        "letter or policy, or rephrase the question.",
        "在这个工作区的文档里没有找到相关内容。可以上传相关的信件或政策文件，或者换个问法。",
    ),
    (" — due ", " — 截止 "),
    (" — no fixed date", " — 无固定日期"),
    (" · start by ", " · 最晚开始 "),
    (" · overdue", " · 已逾期"),
    (" · at risk", " · 有风险"),
    (" · tight", " · 时间紧"),
    (" · on track", " · 进度正常"),
    (" · plenty of time", " · 时间充裕"),
]


def _localize(answer: str, question: str) -> str:
    if not _CJK.search(question):
        return answer
    for en, zh in _ZH_PHRASES:
        answer = answer.replace(en, zh)
    return answer


def compose(question: str, turn: list[Message]) -> str:
    return _localize(_compose(question, turn), question)


def _compose(question: str, turn: list[Message]) -> str:
    calls = {c.id: c.name for m in turn if m.role == "assistant" for c in m.tool_calls}
    by_tool = {calls.get(m.tool_call_id or "", ""): m.content for m in turn if m.role == "tool"}
    parts: list[str] = []
    words = {w for w in re.findall(r"[a-z0-9]{4,}", question.lower())}

    if "propose_email" in by_tool:  # the draft lives in the approval card; keep the answer short
        return (
            "I prepared an email draft for you to review in the approval card above. Nothing is sent until you "
            "approve it, and then it opens in your own mail app. "
            "_Offline mode writes a template; connect a model for a tailored draft._"
        )
    if "remember_fact" in by_tool:
        parts.append(by_tool["remember_fact"].replace("Saved:", "Got it, I'll remember:"))
    if "plan_next_steps" in by_tool:
        parts.append("**What to focus on**\n" + _bulletize(by_tool["plan_next_steps"]))
    if "list_obligations" in by_tool:
        listed = by_tool["list_obligations"]
        head, _, rest = listed.partition("\n")
        if head.endswith(":"):
            parts.append(f"**{head[:-1]}**\n" + _bulletize(rest))
        elif head.endswith("none."):
            parts.append(head.replace(": none.", ": none right now."))
        else:
            parts.append("**Requirements found in your documents**\n" + _bulletize(listed))
    if "analyze_conflicts" in by_tool and not by_tool["analyze_conflicts"].startswith("No conflicts"):
        parts.append("**Conflicts to fix**\n" + by_tool["analyze_conflicts"])
    elif "analyze_conflicts" in by_tool and "plan_next_steps" not in by_tool:
        parts.append(by_tool["analyze_conflicts"])
    conflicts_text = by_tool.get("analyze_conflicts", "")
    if (
        re.search(r"\b(fix|resolve|solve|what can i do|how can i|options)\b|怎么办|解决", question, re.I)
        and conflicts_text
        and not conflicts_text.startswith("No conflicts")
    ):
        fixes = []
        if "chain can't make its deadline" in conflicts_text or "can't be finished in time" in conflicts_text:
            fixes += [
                "- Start the first step of the chain today; every day of delay is a day short at the end.",
                "- If someone else's lead time is the bottleneck (e.g. a referee), ask them now whether a shorter turnaround is possible, or line up a second person in parallel.",
                "- Ask the organizer whether a late component (like a reference letter) can arrive after the main deadline.",
            ]
        if "focused days" in conflicts_text:
            fixes.append(
                "- For the overloaded week, pull the tasks with the most slack earlier, or split long tasks across the week before."
            )
        if "has to be done first" in conflicts_text:
            fixes.append(
                "- A prerequisite is due after the thing that needs it: confirm the real dates with the issuer of each document."
            )
        if fixes:
            parts.append("**Ways to fix**\n" + "\n".join(fixes))
    search = by_tool.get("search_documents", "")
    if search and not search.startswith("No matching"):
        snippets = re.findall(r"\[(S\d+)\] ([^\n]+):\n<source>\n(.*?)\n</source>", search, re.S)
        if snippets and not parts:
            label, where, text = snippets[0]
            sentence = _first_sentence_with(text, words) or text[:300]
            parts.append(f"From {where}: “{sentence}” [{label}]")
            more = [f"[{lbl}] {w}" for lbl, w, _ in snippets[1:3]]
            if more:
                parts.append("Related passages: " + "; ".join(more))
        elif snippets:
            parts.append("Sources: " + ", ".join(f"[{lbl}] {w}" for lbl, w, _ in snippets[:3]))
    if not parts:
        return (
            "I couldn't find anything about that in this workspace's documents. Try uploading the relevant "
            "letter or policy, or rephrase the question."
        )
    return "\n\n".join(parts)


_RISK_WORDS = {
    "overdue": "overdue",
    "high": "at risk",
    "medium": "tight",
    "low": "on track",
    "none": "plenty of time",
}


def _pretty_date(iso: str) -> str:
    try:
        d = date.fromisoformat(iso)
    except ValueError:
        return iso
    return f"{d.strftime('%b')} {d.day}"


def _bulletize(text: str) -> str:
    """Turns tool rows `id | title | kind | due … , start by … | work | risk … [S1]` into readable bullets."""
    out = []
    for line in text.splitlines():
        if not line.startswith("- "):
            continue
        cols = [c.strip() for c in line[2:].split("|")]
        if len(cols) < 6:
            out.append(line)
            continue
        title, when, risk_col = cols[1], cols[3], cols[5]
        cite = re.search(r"\[S\d+\]", line)  # last column: risk, or owner when owners are listed
        risk = re.sub(r"\[S\d+\]", "", risk_col).replace("risk", "").strip()
        due = re.search(r"due (\d{4}-\d{2}-\d{2})", when)
        start = re.search(r"start by (\d{4}-\d{2}-\d{2})", when)
        parts = [f"due {_pretty_date(due.group(1))}" if due else "no fixed date"]
        if start:
            parts.append(f"start by {_pretty_date(start.group(1))}")
        parts.append(_RISK_WORDS.get(risk, risk))
        out.append(f"- {title} — {' · '.join(parts)}" + (f" {cite.group(0)}" if cite else ""))
    return "\n".join(out) if out else text
