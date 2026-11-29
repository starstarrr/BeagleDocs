# How Kiro is used in BeagleDocs

> Working notes for the Devpost "How we used Kiro" write-up. Keep this factual: judges read the repo.
> Sections marked **(owner)** are for things only the repo owner can do or confirm in the Kiro IDE.

## The setup committed in `.kiro/`

| Kiro feature | What is in the repo | Why it matters here |
| --- | --- | --- |
| **Steering** | `steering/product.md`, `tech.md`, `structure.md`, `security.md` (all `inclusion: always`) | Every Kiro session knows the evidence contract ("no claim without a quote"), tenant-isolation rules, the stack and where code goes. The security steering is a condensed copy of `docs/SECURITY.md`. |
| **Spec-driven development** | `specs/ptcore-engine`, `specs/temporal-engine`, `specs/agent-core`, `specs/daily-digest`, each with `requirements.md` (EARS: WHEN … THEN the system SHALL …), `design.md`, `tasks.md` | Requirements are precise enough to test. The temporal spec lists the exact date formats and Hypothesis properties, which is what let an agent implement it unattended. |
| **Custom agents** | `agents/spec-implementer.json`, `agents/security-reviewer.json` | `spec-implementer` may write only under `services/api/papertrail/**`, `services/api/tests/**` and `.kiro/specs/**`, and its shell is limited to `uv run pytest/mypy/ruff`. `security-reviewer` is read-only. |
| **Agent hooks** | `hooks/cpp-parity` (C++ edit → rebuild pybind11 module + parity tests), `hooks/python-quality` (ruff + mypy strict on save), `hooks/spec-sync` (keep tasks.md honest), `hooks/security-review` (review on auth/upload/agent edits), `hooks/eval-gate` (on demand), `hooks/agent-stop-tests` (tests after each agent turn) | Turns "remember to run the tests" into automation, including the cross-language C++ ↔ Python check. Hook format checked against the Kiro IDE's bundled schema (`when.patterns`, `then.command`). |
| **MCP** | `settings/mcp.json` registers BeagleDocs's own MCP server (`papertrail-mcp --demo`) | While building, Kiro can call `whats_next`, `conflicts`, `search_documents` and `ask_agent` on a live demo workspace: the product is a tool for its own development loop. |
| **Property-based testing** | Hypothesis suites requested in the specs | Caught two real bugs (below). |

## What Kiro built: the temporal engine (Kiro CLI, custom agent)

1. Wrote `specs/temporal-engine/requirements.md` with every supported date form, relative expressions,
   business days, invalid dates, and non-date traps (money, versions, bare years).
2. Ran Kiro CLI non-interactively with the custom agent:
   `kiro-cli chat --agent spec-implementer --no-interactive "Implement the spec in .kiro/specs/temporal-engine/ …"`
   Logs: `docs/kiro-logs/temporal-engine.log`, `temporal-engine-2.log`.
3. First run: Kiro planned the whole module but could not write files because the agent's `allowedTools` did not
   include `write`. We scoped write access with `toolsSettings.write.allowedPaths` and resumed the session
   (`--resume`).
4. Result: `papertrail/temporal/parser.py` (12 patterns, overlap resolution, business days, number words), 53
   unit tests, 7 Hypothesis properties: **68 tests passing, mypy --strict clean**. Kiro's own tests caught a bug
   it then fixed: "on or before" was classified as a strong deadline cue because the inner `before` matched.
5. Human review found one more bug: the timezone suffix regex ran case-insensitively, so "Pacific" was cut to
   "Paci". Fixed with a scoped `(?-i:…)` group and a regression test.

## What Kiro built: the daily digest (Kiro CLI, second spec)

1. `specs/daily-digest/requirements.md`: sections (overdue / start today / due this week / conflicts), the
   "each item in at most one section" rule, HTML escaping, and a `GET /digest` route; no model calls.
2. Same custom agent, one unattended run (log: `docs/kiro-logs/daily-digest.log`).
3. Result: `papertrail/digest/` + route + **27 tests** (two Hypothesis properties: single-section membership and
   no unescaped `<` from user text). mypy strict clean. Kiro also added response models to `api/schemas.py`,
   outside the files the design named; we kept them (reasonable) and noted the drift here.
4. Human follow-up: wired the digest into the UI as the "morning briefing" card on the Today page.

## Property-based testing wins

- **FMA drift (ptcore spec, Req 6):** the Hypothesis test comparing C++ BM25 with the Python reference failed on
  the last bit of a double. Cause: Clang contracts `a*b+c` into fused multiply-add on Apple Silicon. Fixed with
  `-ffp-contract=off` and a new requirement ("results SHALL be bit-identical across platforms").
- **"On or before" (temporal spec, Req 2):** see above.

## Spec-driven vs vibe coding (our experience so far)

- Specs with EARS acceptance criteria + named properties gave an agent enough to work unattended on a
  self-contained module; the review step was about edge cases, not structure.
- Cross-cutting work (API routes, UI) moved faster interactively, then got a spec afterwards (`agent-core`) so
  hooks can check it.

## (owner) To do in the Kiro IDE before submitting

- [ ] Open the repo in Kiro IDE; confirm hooks appear in the Agent Hooks panel and steering is loaded.
- [ ] Use Kiro to implement at least one more spec end to end (suggested: a new spec for OCR intake with Azure
      Document Intelligence, or the reminder digest), and keep its logs/screenshots.
- [ ] Try a Kiro **power** if one fits (e.g. an Azure or Postgres power) and note what it changed.
- [ ] Record which Kiro surfaces you used (IDE, CLI, Web, Crew) and how they differed.
- [ ] Take screenshots of the spec view, hooks firing, and MCP tools being called.
