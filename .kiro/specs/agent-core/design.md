# Design: agent core

- `papertrail/agent/tools.py` — `Tool(spec, effect, handler)`; strict JSON schemas (`additionalProperties: false`).
- `papertrail/agent/loop.py` — async generator yielding `start → tool_call/tool_result* → verify → answer → done`;
  one `scoped_session` per step so every tool runs under row-level security.
- `papertrail/agent/critic.py` — deterministic checks (citation labels, absolute dates, money amounts) against the
  concatenated tool outputs; escalates to one model rewrite only on failure ("verify cheaply, escalate rarely").
- `papertrail/agent/offline_policy.py` — intent routing + composition from tool results; deterministic, so evals
  are stable.
- `papertrail/api/agent.py` — SSE endpoint and approvals; executing an approval produces a mailto link, an .ics
  file or a status change. Nothing is sent to a third party by the server.

Evaluation: `evals/dataset.json` → `agent` cases (tool choice, answer content, citations, injection).
