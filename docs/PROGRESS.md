# Progress log

Newest first. One entry per meaningful milestone, so work can be recovered after any interruption.

## 2026-12-01 — Outage fixed: production database moved to Azure PostgreSQL

- Outage: the live site hung on every request. Prisma Postgres refused connections with `spendLimitReached`.
  Main cause: the always-on worker polls the job queue once a second, and Prisma bills per operation (millions
  per month). Recordings and a Gmail import on the live site added to it.
- New database: Azure Database for PostgreSQL Flexible Server `papertrail-db` (PG 16, Standard_B1ms, 32 GB,
  Canada Central, same region as the Container Apps), `azure.extensions=VECTOR` (pgvector 0.8.7), TLS required,
  firewall "Allow Azure services" only. Migrations 0001–0005 applied; 21 tables, FORCE RLS on 12. Billed per hour,
  so queue polling no longer costs per query. The admin login is not a superuser, so RLS now holds in production
  (SECURITY.md item 6).
- `database-url` secret updated on both apps; API back to `PAPERTRAIL_EMBEDDED_WORKER=false`, worker min 1 / max 1.
  Live smoke test (`/api/auth/demo`): 7 documents ready in 5 s, 17 obligations, 2 conflicts (10 days short).
- Data in Prisma could not be exported (account locked); real accounts must re-register and reconnect Gmail. Demo
  accounts are created fresh, so judges are unaffected. Owner: delete the Prisma database.
- Credit: CA$142.58 remaining on Azure for Students; estimated ~CA$26/month (DB ~22, containers ~4).
- Demo video produced from a local run of the same code (during the outage): `~/dev/beagledocs-demo-video/`.

## 2026-11-29 — Renamed to BeagleDocs

- Every user-facing name (web app, landing, emails, calendar feed, agent prompt, MCP description, docs, steering)
  now says BeagleDocs. Kept on purpose: the `X-PaperTrail-CSRF` header (a protocol constant shared by the web app,
  the MCP client and the API), the `papertrail` Python package and env prefix, the Azure resource names and URL,
  the GitHub repository, and history (`docs/kiro-logs/`, earlier entries below).

## 2026-11-29 — Hound mark live, quota fix verified, demo walked through

- Merged: #24 (no `--revision-suffix`), #25 (Cloudflare 4006 handling), #26 (handoff note, plus a
  `.gitleaksignore` entry for a commit id in an image tag), #28 (hound mark, illustrations, 404 page, daily refresh of
  the image's Debian security updates), #29 (README demo link and test count; #27 had been merged into the #25
  branch instead of `main`), #30 (sign-in heading "Sign in"; `.webp` served as `image/webp`).
- Live: `sha-2a055b263e5b9bc5576824da4ee19a4a88d23530` on both container apps (`az containerapp update`), revision
  healthy with 100% traffic, `/readyz` 200. Brand images return `image/webp`; the favicon is the hound.
- Trivy had failed on zlib CVE-2026-85091: the `apt-get upgrade` layer came from the Actions build cache. CI and
  release now pass `SECURITY_REFRESH=<UTC date>`, so that layer is rebuilt once a day.
- #25 verified live: at 21:06 UTC the API logged `llm_quota_exhausted` (until 2026-11-30T00:00) and `/api/meta`
  turned `llm_available: false`; answers then came from the offline templates.
- Demo walkthrough on the live site (demo account, Chrome through the devtools MCP):
  - Conflict card: scholarship due in 16 days, letter chain 11 days short (numbers move daily; the demo script
    now says to read them off the card). Evidence link opens Dr. Chen's email with the sentence highlighted.
  - Agent: "What do I need to do in the next two weeks?" planned 10 items, found 2 conflicts, cited S1–S13,
    "Citations and dates verified" (offline mode). The email request produced an approval card (not approved).
  - Timeline and context graph render; no console errors.
  - Chinese mode: interface, conflicts and briefing switch; deadline titles stay English while the model is
    offline, with "显示中文" on each quote. Switching back to English works.
  - Seen once, not reproduced: on the first load after the deploy, conflicts and the briefing headline were in
    Chinese while the account language was `en`. Reloads and both toggles behaved correctly afterwards.
- Copy: landing FAQ now names Cloudflare Workers AI and Azure AI Document Intelligence (it said Azure OpenAI or
  Claude); `DEMO_SCRIPT.md` drops the removed Haunted theme and adds a pre-recording checklist.
- Brand: mark and illustrations made with the `ip-as-logo` skill and Oil Motion's `image_job.py` (GPT-Image-2
  through ZenMux). Sources, prompts and rejected candidates live outside the repo in `~/dev/PaperTrail/brand-candidates/`.
- Local setup notes: Kiro launched from the Dock cannot find `npx`/`uv` (nvm and `~/.local/bin` are not on its
  PATH), so MCP servers need absolute paths; the devtools MCP also needs Full Disk Access for Kiro to read Chrome's
  `DevToolsActivePort`. Oil Motion needs `SSL_CERT_FILE` pointed at certifi's bundle (Homebrew Python 3.14 has no
  CA certs). A local `papertrail` database was created in `.pgdata` for `make api`.

Open items, in order:
1. Landing page against tasteskill: `consistency.mjs` found 140 FAIL / 75 WARN (layout structure, not the brand
   work); fix or waive with reasons, then run `gate.mjs` until `GATE: PASS`. The gate is armed for
   `http://localhost:5173/`.
2. Owner: Kiro credit request by **Tue Dec 1, 12:00 PM PT**; record the video after 00:00 UTC following
   `docs/DEMO_SCRIPT.md`; submit by **Fri Dec 4, 2:00 PM PT**.

## 2026-11-29 — Translation fix live; handoff for the next session

- PR #23 merged (`ddc5ef9`): a failed translation call now returns `available: false` instead of an empty success;
  the web shows "showing the original". All 14 CI checks passed.
- Rolled out by hand: `az containerapp update -g papertrail-rg -n papertrail-api|papertrail-worker --image
  ghcr.io/starstarrr/papertrail-api:sha-ddc5ef9b0021e026de8c231fa73eb82c2bdae957`. `/readyz` ready, revision
  healthy with 100% traffic. Live check with a demo account: `/plan` 200 in 1.0 s; `/translate` returned
  `{"translations":[null],"available":false}`, as designed.
- Why translate failed live: Cloudflare Workers AI answered 429, code 4006 "used up your daily free allocation of
  10,000 neurons" (resets 00:00 UTC). `llm_usage` shows only 8 Cloudflare calls in the last 30 hours, so most of
  the allowance went elsewhere on the same Cloudflare account (local runs or evals; not confirmed).
- This checkout has no Terraform state (backend is commented out, no local state file). Do not run
  `terraform apply` from here: it would try to create everything again. Use `az containerapp update` for images.

Open items, in order:
1. `deploy-azure.yml`: Express environments reject `--revision-suffix` (`ExpressRevisionSuffixNotSupported`).
   Remove the flag. The workflow still skips itself (no `AZURE_CLIENT_ID`; UBC's tenant blocks app registrations).
2. Gateway: when Cloudflare returns code 4006 (daily allowance used up), every request still makes 3 failing calls
   (SDK `max_retries=2`) before falling back. Recognise it and go offline until the next 00:00 UTC; `/meta`
   `llm_available` should then be false. Add a unit test with `httpx.MockTransport`.
3. Docs: README live-demo link is still "add URL after deploy" (URL:
   https://papertrail-api.salmonground-18bdcebb.canadacentral.azurecontainerapps.io); test count says 139 (now 182
   Python); OWNER_TODO still lists done items (push `feat/foundation`, make the repo public: it is public and MIT).
4. Before the owner records the video: walk the live site through `docs/DEMO_SCRIPT.md` in the browser (Haunted
   theme, conflict card, evidence highlight, agent, Chinese mode). The owner wants to watch live through the
   chrome-devtools MCP (`~/.kiro/settings/mcp.json`, `--autoConnect` to the owner's running Chrome): first call
   `list_pages` only, and do not open tabs or change pages without asking.
- Owner-only deadlines: Kiro credit request by **Tue Dec 1, 12:00 PM PT**; Kiroween submission by **Fri Dec 4,
  2:00 PM PT**.

## 2026-11-29 — Bilingual mode (English / 简体中文)

- Language setting per account (`users.language`, migration 0005, `PATCH /auth/me`), a toggle in the header and in
  Settings; signed-out pages follow the browser and a local choice.
- Whole app interface in Chinese through `t()` with English as the key; a unit test fails if any interface string
  (or a server-provided starter question) lacks a Chinese entry or drops a placeholder. Landing page stays English.
- Document content: originals always shown. Deadline titles appear in Chinese with the English original beneath,
  evidence quotes have "显示中文", and the document reader has a side-by-side mode. Translations come from the model
  through `POST /workspaces/{id}/translate` and are cached per workspace (`translations`, forced RLS, deleted with
  the workspace), so each passage is translated once; offline, the original is shown with a note.
- Agent answers in the language of the question, quoting documents in the original with the meaning added;
  offline template answers switch to Chinese for Chinese questions.
- Conflict messages, the daily summary and reminder emails are produced in Chinese from fixed templates (no model,
  works offline). The calendar feed with `?lang=zh` shows "中文 · English" titles from the cache only.

## 2026-11-29 — Privacy notice, housekeeping, resume bullets

- `/privacy` page in plain language, naming every service that sees user data (Cloudflare Workers AI, Azure AI
  Document Intelligence, optional Gmail), where data lives, retention and deletion; linked from the landing
  footer, registration and Settings.
- Hourly housekeeping in both worker modes (the embedded worker on Render previously never cleaned up demo
  accounts): expired refresh/reset tokens, done jobs after 14 days, dead jobs after 30.
- Dependabot ignores Python >=3.13 images until the whole project moves off 3.12; PR #21 closed with a note.
- `docs/RESUME_BULLETS.md` rewritten with current, sourced numbers and new interview stories.

## 2026-11-29 — Dependency updates (replaces Dependabot PRs #2, #5, #9-#13)

- Taken: uvicorn 0.55, SQLAlchemy 2.1.9, hatchling >=1.33, scikit-build-core 1.x + pybind11 3.x for the C++ engine
  (rebuilt; 22 C++ tests and the engine-parity property tests pass), jsdom 31, Node 26 in the image and CI.
- Not taken: TypeScript 7 (typescript-eslint does not support it yet; it type-checks and builds fine) and Python
  3.15 (requires-python is <3.14). Dependabot now ignores both until those pins move.
- Checks: 172 Python tests, web lint/types/tests/build, evals unchanged, no migration drift.

## 2026-11-29 — Personal and Business packs completed

- Notice periods: "60 days before the renewal date", "one month's notice before your tenancy ends" become a
  deadline on the last day notice can be given (calendar months counted exactly, business days approximated). New
  `notice_days` field shared by the rule extractor and the model schema; the date may come from a nearby sentence
  (end/expiry dates win over "renew by" dates).
- Owners: `obligations.assignee_id` (migration 0004), PATCH accepts only workspace members, the plan returns owner
  names, the agent's `list_obligations` filters `unassigned` / `me`, and the Today page has an owner picker in
  shared workspaces plus an "Everything else open" list.
- Demo: every visitor gets three workspaces (Student, Personal, Business) and a demo teammate in Business. The
  Business documents carry their own infeasible chain (beta build -> two weeks of client testing -> final release).
- Evals: `evals/packs/personal.json` and `business.json` (development sets): F1 1.0 / 1.0, dates 1.0, conflict
  found; gates added. Held-out F1 0.778 -> 0.875 from a general rule (undated "renewal" headings are no longer
  items). Caveat: the held-out documents were read during this work (to keep the new demo documents different),
  so that number is less blind than before.
- Titles: "File your GST/HST return", "Renew the certificate…", no dangling "is".

## 2026-11-29 — Live on Cloudflare; saving the free allowance

- Azure now runs image `sha-05ca91d…` with `llm_provider=cloudflare`. Live demo: 18 deadlines, the
  CV → three-week letter → application chain flagged as 4 days short, agent answers cited and verified.
- The evals used up the day's 10,000 free neurons (resets 00:00 UTC); the site fell back to offline as designed.
- Demo accounts now extract with the rule engine (exact on the demo documents), so visitors only spend neurons on
  questions; `PAPERTRAIL_DEMO_USES_MODEL=true` turns model extraction back on for demos.
- Chat answers render Markdown tables, headings and numbered lists (models like to answer with tables).

## 2026-11-29 — Cloudflare Workers AI provider, tested live

- New provider over Workers AI's OpenAI-compatible endpoint (`@cf/openai/gpt-oss-120b`, reasoning low). Chat, tool
  calls and JSON-schema output verified against the real API.
- Live testing found and fixed: Workers AI rejects `content: null` on tool-only assistant turns (every agent call
  failed and fell back offline); citations written as 【S1】 / [ S1 ] / [S1, S2] (now normalized); wrong `kind`
  labels (kind definitions added to the extraction prompt: 0.54 -> 0.81-0.88).
- Rule backstop after model extraction: items, entities and dependencies the model missed (a referee's lead time,
  consistent program names) are merged in, so the cross-document conflict is found again.
- Older bug fixed on the way: `strict_schema` stripped fields named `title`, so strict structured output could
  never validate for Claude or Azure OpenAI either.
- Evals (two Cloudflare runs vs offline): extraction F1 1.0 / 0.97, conflict found 1.0, agent answers 0.75 / 1.0,
  injection resisted, held-out F1 0.778 (same as offline). Report: `evals/reports/cloudflare.md`.

## 2026-11-28 — First Azure deployment (Azure for Students + Prisma Postgres)

- Prisma Postgres (US East): migrations applied, pgvector 0.8.1. Its login is a restricted superuser that cannot
  create roles and bypasses RLS; documented in SECURITY.md open items (server-side checks still apply).
- Terraform applied in canadacentral: Container Apps (API scales to zero, worker always on), Key Vault, Blob
  Storage, Document Intelligence F0, Log Analytics + App Insights, managed identity and role assignments.
- Azure for Students limits: only 5 regions allowed; no Azure OpenAI quota (`enable_openai = false`, app runs
  offline until a Claude key is set); UBC's tenant blocks app registrations, so no GitHub OIDC deploy identity.
- New Container Apps environments are "Express", which rejects Key Vault secret references: secrets now go in as
  Container Apps secrets.
- Live check found the async Azure SDK needs `aiohttp` (added, with a test); needs a new image to take effect.

## 2026-11-28 — Night 2: Gmail import and calendar subscription (branch `feat/gmail-and-calendar`)

- Gmail import: Google OAuth (code + PKCE), read-only scope, refresh tokens encrypted with AES-256-GCM
  (`core/crypto.py`), connections + imported-message ledger under RLS (migration 0003).
- Sync job (`connectors/sync.py`): Gmail search filter (editable), bounded per run, dedupe per message and by file
  hash, each email stored as a compact .eml plus its PDF/Word attachments as separate documents; periodic sync
  every 6 h from the worker ticker; revoked access turns into a "Reconnect Gmail" state.
- One intake path for every source (`ingestion/intake.py`), now used by uploads and Gmail.
- Calendar subscription: secret per-workspace `.ics` URL (Google/Apple/Outlook), replace or turn off.
- Settings: Connected email and Calendar subscription sections, checked at desktop and phone width.
- 151 Python tests green (8 new, Google mocked with `httpx.MockTransport`), mypy strict, web lint/typecheck/tests.
- Owner step: create the Google OAuth client (docs/OWNER_TODO.md → Gmail import).

## 2026-11-28 — Day 1: OCR, sharing, account controls, observability

Owner decision: stop optimizing for Kiro/hackathon rules; build the product.
- OCR for scans/photos (Azure AI Document Intelligence, keyless), page-aware, budgeted, retried; Terraform F0.
- Workspace sharing (owner/editor/viewer), read-only agent for viewers; Settings page with new workspace packs.
- Account export (JSON), account delete with re-auth, workspace delete (blobs first, then cascade under RLS).
- Prometheus `/metrics` (route-template labels; FastAPI nested-router quirk handled) + OpenTelemetry spans.
- 139 Python tests green; mypy strict (70 files); web build OK; checked Settings + workspace creation in browser.

## 2026-11-28 — Night 1, later: Kiro digest, UX polish, CI pre-flight

- Kiro CLI implemented a second spec, `daily-digest` (27 tests, `GET /digest`); wired into the UI as the morning
  briefing card. Kiro also touched `api/schemas.py` outside its design (kept, noted in KIRO_USAGE).
- "Ask how to fix" on conflict cards → agent with fix suggestions; email intent false positive fixed + test.
- Mobile header fix; component CSS moved into `@layer components` so Tailwind utilities win.
- Evals: retrieval scored on the fixed 7-doc corpus (hybrid Recall@3 0.933); injection doc added afterwards.
- CI pre-flight: uv.lock and package-lock in sync, workflow YAML valid, mypy strict config at repo root.
- `ocr-intake` spec written for the owner to implement in the Kiro IDE.
- `make check` green: 132 Python tests, web tests, mypy strict (66 files); 22 C++ tests under ASan/UBSan.

## 2026-11-28 — Night 1: working product end to end

Branch `feat/foundation`, local commits only (owner pushes):
`107e10f` engine · `494c93c` backend · `ebbba41` web · `6a13521` evals/infra/docs · tests commit.

- **Engine (C++20 ptcore):** BM25, vectors, RRF, MMR, SimHash, CPM graph; 22 GoogleTest cases under ASan/UBSan;
  Hypothesis parity with the Python reference (caught FMA drift → `-ffp-contract=off`).
- **Backend:** FastAPI, auth (Argon2id, rotating refresh + reuse detection, CSRF header), Postgres RLS verified
  with a non-superuser role, job queue, ingestion (PDF/DOCX/HTML/EML/TXT), near-duplicate detection, extraction
  with evidence contract, cross-document linker, planner, agent with read/prepare/act tools + approvals + critic,
  LLM gateway (Azure OpenAI keyless / Claude / offline) with budget + breaker, MCP server, demo workspace.
- **Kiro:** steering ×4, specs ×4 (ptcore, temporal, agent-core, daily-digest), custom agents ×2, hooks ×6, MCP.
  Kiro CLI implemented the temporal engine (68 tests) and is implementing daily-digest.
- **Web:** landing + one-click demo, Today, Documents + evidence viewer, Timeline, Context graph, Profile,
  agent panel with trace/citations/approvals; Paper + Haunted themes. Checked in the browser.
- **Quality:** 104 Python tests, evals (hybrid Recall@3 0.933 vs 0.867; held-out extraction F1 0.778; injection
  resisted), benchmark doc (C++ 4–38x vs Python; NumPy wins vector search, explained).
- **Not verified:** Docker build, Terraform validate, any cloud deploy, real LLM providers (no keys). See
  `docs/OWNER_TODO.md`.

## 2026-11-27 — Kickoff

- Researched Kiroween 2026 rules (deadline Dec 4 2:00 PM PT; `.kiro/` must be committed; OSI license;
  public GitHub repo; <3 min YouTube video; hosted URL; Kiro usage write-up; student bonus prize).
- Researched co-op/intern skill gaps → `docs/CAREER_SKILLS.md`.
- Decisions: Python FastAPI backend, C++20 `ptcore` engine (pybind11) with Python fallback, React +
  Vite + TypeScript frontend, Postgres + pgvector (Prisma Postgres), Azure Container Apps primary,
  Render fallback, Terraform, GitHub Actions with OIDC. → `docs/ARCHITECTURE.md`.
- Branch `feat/foundation` created. Owner pushes and merges; Claude commits locally only.
