# Devpost submission draft (BeagleDocs)

> Written against the Kiroween 2026 Stage Two criteria (five criteria, 20% each): Potential Impact, Technological
> Implementation (use of Kiro), Design, Innovation/Idea, Presentation. The "How we used Kiro" part answers the
> questions the rules list for the write-up, in the same order.
> Every number comes from `README.md`, `docs/PROGRESS.md`, `docs/KIRO_USAGE.md` or `evals/reports/`.
> Filled in on 2026-12-02; check the personal paragraph under "The problem" and the disclosure before submitting.

**Name:** BeagleDocs
**Tagline:** Don't get haunted by a deadline buried in your paperwork.
**Category:** Frankenstein · Bonus: Best Student Project
**Try it (no login needed):** https://papertrail-api.salmonground-18bdcebb.canadacentral.azurecontainerapps.io →
**Try the live demo** creates a private demo account with Student, Personal and Business workspaces. The first
load can take about 30 s while the app wakes up.
**Code:** https://github.com/starstarrr/PaperTrail (MIT, `.kiro/` at the root)
**Video:** https://www.youtube.com/watch?v=dKqIWxdz27U (2:42)

---

## The problem (Potential Impact)

The deadlines that hurt students are the ones split across documents. A scholarship guide gives a due date two
weeks out. A separate email from the referee says she needs three weeks to write the letter. Each looks fine on
its own. Together they mean you are already late, and nothing tells you.

This is worst for international and first-generation students, who juggle scholarship rules, co-op offers,
study-permit letters, course requirements and bills, often in a second language.
I built BeagleDocs as a student at UBC, for the paperwork my classmates and I deal with every term: scholarship
guides, co-op offers, permit letters and course outlines, each with its own deadlines, some of them in emails.

Calendars only know the dates you type in. "Chat with your PDF" tools answer one document at a time and cannot say
where an answer came from. BeagleDocs reads all of the documents together.

## What it does

1. **Bring the paperwork in.** Upload PDFs, Word files, emails, scans or photos (OCR), or connect Gmail
   (read-only). On its first sync of the author's own inbox it imported 40 emails as 45 documents
   (emails plus their attachments).
2. **Every deadline, with its source.** Each extracted item (deadline, requirement, amount, effort) is stored only
   if its quote matches the document text at known offsets. Click the evidence link and the document opens with
   that sentence highlighted.
3. **Connect documents.** The referee's email and the scholarship guide are linked by the program they name, which
   gives one dependency graph across documents.
4. **Warn before it is too late.** Critical-path analysis finds the latest start date for every task, impossible
   chains and overloaded weeks. In the demo semester: *send CV → three-week letter → submit application* is
   **10 days short**, shown as a conflict card on the Today page.
5. **An agent that prepares and never acts alone.** "What do I need to do in the next two weeks?" gives a cited
   plan; a critic checks every citation, date and amount. Drafting an email or exporting a calendar file becomes
   an approval card. Nothing leaves BeagleDocs without a click.
6. **Out to where you live.** A calendar subscription URL for Google, Apple or Outlook calendars, and morning
   reminder emails.

It works in English and Simplified Chinese, and keeps working with no model at all: an offline mode uses the same
tools and UI. Three packs: Student, Personal (bills, leases, auto-renewals with notice periods), Business (filings,
contracts, shared workspaces with owners).

## Design

- **One coherent flow, not a demo page:** landing → one-click demo → Today (briefing, counts, conflicts to fix
  now) → evidence viewer → Timeline → Context graph → agent panel with approval cards → Settings (Gmail, calendar,
  sharing, export, delete account).
- **Trust is visible.** Every item shows its quote and links to the sentence. When the model is offline or a translation
  fails, the UI says so ("showing the original") instead of guessing.
- **Intentional system:** a written design system (`docs/DESIGN.md`: Geist, putty and teal, light and dark), a
  beagle mascot drawn for the brand, a 404 page, a plain-language privacy page, phone-width layouts. The landing
  page passes the tasteskill design gate (`GATE: PASS`, PR #33).
- **The agent has a face.** The beagle peeks in from the corner of every page and shows what the agent is doing:
  it sniffs while the agent works, smiles when an answer is verified, perks up while you type, raises an alert
  when deadlines can't all be met, and falls asleep when you leave. Click to open the agent, drag it to the other
  corner, double-click to pet it. Answers come from the beagle avatar, and the agent's steps stay folded behind
  one line ("Worked through 3 steps · 2.4 s") until you open them. It respects reduced motion and can be turned
  off in Settings.
- **Bilingual by design:** the whole interface switches; document quotes stay in the original with a "显示中文"
  toggle, because the source sentence is the evidence.

## Innovation

- **Project-management math applied to personal paperwork.** Critical-path analysis is built for construction
  schedules. Applied to a student's documents, it turns "two deadlines" into "this chain is 10 days short today".
- **An evidence contract instead of trust in the model.** No matching quote, no item. The evals measure it:
  evidence validity 1.0.
- **The Frankenstein stitch:** a C++20 engine (BM25, vector search, rank fusion, SimHash, Tarjan SCC,
  critical path) inside a Python service, with a pure-Python twin that must agree bit for bit (Hypothesis);
  Postgres row-level security; a TypeScript UI; Azure; Gmail; calendar feeds; and an MCP server.
- **The product is also a Kiro tool.** BeagleDocs ships an MCP server (`whats_next`, `conflicts`,
  `search_documents`, `ask_agent`), so Kiro can ask it about a live workspace while building it.

## How we built it

| Layer | What |
| --- | --- |
| Engine | C++20 `ptcore` + pybind11; GoogleTest under ASan/UBSan; Python reference with Hypothesis parity tests |
| Backend | Python 3.12, FastAPI, SQLAlchemy 2 async, Alembic, Postgres job queue + worker; OCR with Azure AI Document Intelligence |
| AI | Provider-neutral gateway (Cloudflare Workers AI `gpt-oss-120b` live; Claude, Azure OpenAI, offline), daily budget, circuit breaker, Pydantic-validated JSON output, critic |
| Data | PostgreSQL + pgvector (Azure Database for PostgreSQL), row-level security per workspace |
| Frontend | React 19, TypeScript strict, Vite, Tailwind, TanStack Query, d3-force |
| Cloud | Azure Container Apps (API + worker), Blob Storage, Key Vault, Application Insights, Terraform |
| CI | lint, mypy strict, tests, sanitizers, clang-tidy, CodeQL, gitleaks, Trivy, SBOM |

| Measured (`make eval`, `make bench`) | Result |
| --- | --- |
| Hybrid retrieval Recall@3 | 0.933 (BM25-only 0.867, vector-only 0.867) |
| Stored quotes that match the source | 1.0 |
| Extraction F1, held-out documents | 0.875 |
| Prompt injection hidden in a document | resisted (no action proposed, nothing sent) |
| C++ vs pure Python | 5–9x faster BM25, 4x graph analysis (NumPy still wins vector search) |
| Tests | 188 Python (unit, property, integration with RLS), 22 C++, web unit tests |

---

## How we used Kiro (Technological Implementation)

**Our strategy in one line:** humans write the rules once (steering, specs, permission rules, hooks), Kiro works
inside them, and anything irreversible stays a human click.
**Disclosure.** The project was started for Kiroween (first commit Nov 27, 2026); it contains no code written
before the submission period, only standard open-source frameworks and libraries. I used more than one AI tool:
Kiro, and also Claude Code, which wrote a large share of the backend and frontend. This section names only the
work Kiro did: the steering, the specs and custom agents, the six hooks, the temporal engine and daily digest
(Kiro CLI, from specs), the beagle companion (Kiro IDE, spec-first), and the release and operations work below.
Brand images were generated with an image model; the video narration is AI-generated (Kokoro TTS).

### Which Kiro surfaces, and how they differed

| Surface | What we used it for | Why that surface |
| --- | --- | --- |
| **Kiro CLI** | Unattended spec implementation with a custom agent (`kiro-cli chat --agent spec-implementer --no-interactive`, then `--resume`) | Best for a self-contained module: a tight agent profile, no UI, a log file as the record (`docs/kiro-logs/`). |
| **Kiro IDE** | Spec view, interactive release and operations, MCP calls, screenshots | Best when the work crosses systems (GitHub, Azure, Google) and a human must approve steps as they come. |

### Spec-driven development

- **Structure.** Five specs in `.kiro/specs/` (`ptcore-engine`, `temporal-engine`, `agent-core`, `daily-digest`,
  `ocr-intake`), each `requirements.md` (EARS: *WHEN … THE SYSTEM SHALL …*) → `design.md` → `tasks.md`. Each
  requirement names the Hypothesis property that will check it, so "done" is a passing test, not a judgement.
- **Temporal engine (Kiro CLI, unattended).** The spec lists every date form, relative expressions, business days,
  invalid dates and non-date traps (money, versions, bare years). Kiro built the parser with 53 unit tests and
  7 properties: 68 tests passing, mypy strict clean. Its own tests caught a bug it then fixed: "on or before" was
  read as a strong deadline cue because the inner "before" matched.
- **Daily digest (Kiro CLI, one run).** The module, the route and 27 tests, including properties for "each item in
  at most one section" and "no unescaped `<` from user text".
- **Beagle companion (Kiro IDE, spec view, start to finish).** `specs/beagle-companion`: five requirements
  (collapsed agent trace, beagle avatar, an interactive desk-pet beagle, assets and motion, bilingual copy) →
  design (data flow diagram, state priority, motions) → 11 tasks, all done in one Kiro IDE session. Result: 16
  unit tests for the state logic and pose manifest plus 8 UI tests (a drag is never a click, petting never opens the panel, the
  trace starts collapsed). The spec changed twice from what the browser showed, and the edits are recorded in
  `tasks.md`: a standing conflict kept the beagle in "alert" and hid every other state, so the priority was
  rewritten; and the first conflict bubble held a 250-character sentence, so Req 5.2 ("at most 80 characters")
  now drives a short line. Six poses were made as image edits of the brand mark and cut out by a script in the
  repo, so every state is the same dog.
- **Compared to vibe coding.** Specs won on self-contained modules: the human review was about edge cases, not
  structure. Cross-cutting UI work went faster interactively; we then wrote a spec after the fact (`agent-core`)
  so hooks and tests could hold it in place.

### Custom agents

- `spec-implementer` (Kiro CLI) may write only under the API package, its tests and `.kiro/specs/`, and its shell
  is limited to `uv run pytest / mypy / ruff`.
- `security-reviewer` is read-only.
- **Experiment that taught us something:** the first unattended run planned everything and then could not write a
  file, because the profile did not allow writes. We granted `toolsSettings.write.allowedPaths` for exactly the
  spec's folders and resumed the same session. That is what "least privilege for agents" looks like in practice.

### Agent hooks

Six hooks in `.kiro/hooks/`, each automating something we used to forget:

| Hook | Trigger → action | Why |
| --- | --- | --- |
| `cpp-parity` | C++ engine or binding edited → reinstall the pybind11 module, run the property tests | A C++ change can silently disagree with the Python reference; the parity properties are how we caught floating-point drift (below). |
| `python-quality` | backend Python edited → `ruff check` + `mypy` strict | Keeps strict typing from rotting. |
| `spec-sync` | temporal, engine or agent code edited → Kiro checks the change against the matching spec's requirements | Specs stay true after the code moves. |
| `security-review` | API, agent, ingestion or `core/security.py` edited → Kiro reviews it against `steering/security.md` (tenant scoping, authorization from the session) | The riskiest paths get a second look every time. |
| `eval-gate` | run by hand → `evals.run --gate` | Extraction quality cannot regress quietly. |
| `agent-stop-tests` | agent turn ends → unit + property tests | No turn ends on a red build. |

Two of them (`spec-sync`, `security-review`) ask Kiro itself to review, using the specs and steering as the
checklist. The other four run commands.

Screenshot of a hook definition in the Kiro IDE: `docs/img/kiro/hook-cpp-parity.png`.

### Steering

Four steering files, all always included: `product.md` (the trust rules: no item without a matching quote, never
invent dates or amounts), `tech.md` (stack, typing, "LLM calls only through the gateway"), `structure.md` (where
code goes) and `security.md` (a condensed copy of `docs/SECURITY.md`: fail closed, tenant isolation, documents are
untrusted input).
**What made the biggest difference:** writing every rule so it can be checked. "Every tenant query takes
`workspace_id`" is something a test and a hook can verify; "write secure code" is not.

### MCP

- **Our own server, in Kiro's loop.** `.kiro/settings/mcp.json` registers `papertrail-mcp --demo`. From the IDE,
  Kiro called `conflicts` and got back the same scholarship chain, 10 days short, that the UI shows. The product
  became a tool for its own development: Kiro can check a change against real plan output, not just unit tests.
- **Chrome DevTools MCP.** Kiro used the author's running Chrome to switch to the right tab before each capture
  and to read the hackathon rules this write-up follows.

### Experimentation: Kiro as a release and operations partner

The last stretch ran in one Kiro IDE chat:

- **Permissions as a guardrail.** Capability rules in `permissions.yaml`: shell allowed broadly; `git
  commit/push/merge`, `rm`, `sudo`, `terraform apply/destroy`, `gh pr merge` and `az … delete` denied. Deny
  overrides allow, so Kiro prepares and the human commits, merges and approves.
- **A release with checks.** Kiro noticed PR #33 had been merged into a feature branch instead of `main`, opened
  PR #34, waited for all 14 checks, looked for new migrations and infra changes, then rolled the image out to both
  Container Apps and verified `/readyz`, `/api/meta` and the new assets live.
- **Secrets never entered the chat.** For Gmail OAuth and SMTP, Kiro guided the Google Cloud setup step by step.
  Secrets went from the clipboard into local files with `read -s`; Kiro read them straight into Container Apps
  secrets. It tested the SMTP login (235) before configuring it and confirmed the first Gmail sync in the worker
  logs (40 emails, 45 documents, no failures).
- **What we learned about Kiro's layers:** workspace trust, the autonomy mode (Supervised vs Autopilot) and
  permission rules are separate. Until the workspace was trusted, steering did not load and every shell command
  asked, whatever the rules said.

### Evidence in the repo

`.kiro/` (steering, specs, agents, hooks, MCP) · `docs/kiro-logs/` (CLI runs) · `docs/img/kiro/` (spec view,
task list, hook, MCP config and call, permission rules, release PR) · `docs/KIRO_USAGE.md`.

---

## Challenges we ran into

- **Floating-point drift between C++ and Python.** The parity property failed on the last bit of a double: Clang
  fused `a*b+c` into one instruction on Apple Silicon. Fixed with `-ffp-contract=off` and a new requirement that
  results be bit-identical across platforms.
- **A student cloud account.** Azure for Students allows five regions and gives no Azure OpenAI quota, and the
  university tenant blocks app registrations (so no GitHub OIDC deploy). The live model moved to Cloudflare Workers
  AI; releases roll out with `az containerapp update`.
- **A free model allowance.** When Cloudflare's 10,000 daily neurons run out, the gateway now recognises the error,
  goes offline until 00:00 UTC, and the UI says so.
- **Models invent dates.** The evidence contract plus a rule-based backstop for items the model misses made the
  output checkable.

## Accomplishments that we're proud of

- The cross-document conflict works on real documents and is visible on the first screen.
- Every claim links to its sentence, and the evals measure that.
- Tenant isolation is enforced by Postgres row-level security, tested as a non-superuser role.
- The app stays useful with no model at all.

## What we learned

- Property tests across two languages catch bugs that example tests miss.
- Exact acceptance criteria are what let an agent build a module unattended.
- Budgets, fallbacks and honest UI states matter as much as the model.

## What's next

From `docs/ROADMAP.md`: an Outlook connector and a phone-friendly PWA, real users at UBC, then a proactive agent
that wakes up, re-checks deadlines and prepares the next actions for approval. Publishing the Google app so anyone
can connect Gmail (today only test users can).

## Built with

c++20, pybind11, cmake, googletest, python, fastapi, pydantic, sqlalchemy, alembic, hypothesis, postgresql,
pgvector, azure-database-for-postgresql, react, typescript, vite, tailwindcss, tanstack-query, d3, azure-container-apps,
azure-ai-document-intelligence, azure-blob-storage, azure-key-vault, application-insights, opentelemetry,
prometheus, terraform, github-actions, cloudflare-workers-ai, gmail-api, mcp, kiro

---

## Video plan (Presentation), under 3:00

| Time | Show | Criterion it serves |
| --- | --- | --- |
| 0:00–0:20 | The problem in one sentence over two real-looking documents: "Each deadline looks fine. Together, you're already late." | Impact, Presentation |
| 0:20–1:20 | Live site: Try the live demo → the beagle peeks in with an alert and "I found deadlines that can't all be met" → Today shows the conflict card "10 days short" → click evidence, the sentence highlights → Timeline and graph | Design, Innovation |
| 1:20–1:55 | Click the beagle → agent: "What do I need to do in the next two weeks?" → the beagle sniffs, one folded status line, then a cited plan and a happy beagle → "draft the email" → approval card | Impact, Design |
| 1:55–2:15 | Connect Gmail, documents arrive; calendar subscription; switch to 中文 | Impact |
| 2:15–2:50 | Kiro: the `beagle-companion` spec view (Requirements → Design → Task list, all ticked) → a hook firing → Kiro calling `conflicts` over MCP and getting the same answer | Technological Implementation |
| 2:50–3:00 | Tagline and the URL | Presentation |

Follow `docs/DEMO_SCRIPT.md` for clicks; record after 00:00 UTC so the model allowance is fresh. No copyrighted
music.
