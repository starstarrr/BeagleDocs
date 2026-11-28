# Graph Report - PaperTrail  (2026-11-28)

## Corpus Check
- 179 files · ~68,926 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 1499 nodes · 3539 edges · 117 communities (88 shown, 29 thin omitted)
- Extraction: 94% EXTRACTED · 6% INFERRED · 0% AMBIGUOUS · INFERRED: 230 edges (avg confidence: 0.93)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `acd39497`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- Message
- TEST
- engine_py/__init__.py
- VectorIndex
- bm25.cpp
- models.py
- TEST
- Analysis
- build_digest
- test_engine_parity.py
- errors.py
- LlmGateway
- Requirements: ptcore engine
- PaperTrail architecture
- Requirements: temporal engine
- Career skill map: what PaperTrail adds to the resume
- Design: ptcore engine
- CircuitBreaker
- Today.tsx
- pull_request_template.md
- Tech steering
- Progress log
- ptcore/__init__.py
- ptcore-engine/tasks.md
- temporal-engine/design.md
- temporal-engine/tasks.md
- product.md
- security.md
- structure.md
- compilerOptions
- papertrail
- papertrail-workspace
- account.py
- get_store
- obligations.py
- find_dates
- parser.py
- tools.py
- parsers.py
- App.tsx
- worker.py
- test_temporal_properties.py
- global_session
- Bm25Index
- to_day
- gateway.py
- test_trust.py
- get_settings
- offline_policy.py
- demo/__init__.py
- ToolSpec
- critic.py
- types.ts
- devDependencies
- LocalBlobStore
- UpstreamError
- Global Leaders Scholarship 2027 — Application Guide
- mcp_server.py
- dependencies
- CPSC 310 — Introduction to Software Engineering (Winter Term 2)
- api
- rules.py
- package.json
- post
- loop.py
- module.cpp
- tokenize
- useWorkspaceId
- TEST
- Requirements: agent core
- Requirements: daily digest
- Owner TODO (things only you can do)
- papertrail
- eslint-plugin-react-hooks
- globals
- tailwindcss
- @testing-library/jest-dom
- @testing-library/react
- @types/react
- typescript
- vite
- @vitejs/plugin-react
- DEMO_SCRIPT.md
- latest.md
- agent-core/design.md
- agent-core/tasks.md
- daily-digest/design.md
- daily-digest/tasks.md
- test_timezone_suffix_does_not_eat_words
- Requirements: OCR intake (scanned PDFs and photos)
- Resume bullets (draft, truthful as of 2026-11-28)
- ocr-intake/design.md
- ocr-intake/tasks.md
- pipeline.py
- members.py
- extraction/service.py
- session.py
- deps.py
- AppError
- run

## God Nodes (most connected - your core abstractions)
1. `find_dates()` - 60 edges
2. `scoped_session()` - 43 edges
3. `global_session()` - 42 edges
4. `build_digest()` - 38 edges
5. `_plan()` - 31 edges
6. `Obligation` - 30 edges
7. `Message` - 30 edges
8. `get_settings()` - 29 edges
9. `UpstreamError` - 29 edges
10. `LlmGateway` - 29 edges

## Surprising Connections (you probably didn't know these)
- `run()` --calls--> `run_agent()`  [INFERRED]
  evals/run.py → services/api/papertrail/agent/loop.py
- `run()` --calls--> `create_user_with_workspace()`  [INFERRED]
  evals/run.py → services/api/papertrail/api/auth.py
- `run()` --calls--> `get_store()`  [INFERRED]
  evals/run.py → services/api/papertrail/core/storage.py
- `run()` --uses--> `Document`  [INFERRED]
  evals/run.py → services/api/papertrail/db/models.py
- `run()` --uses--> `Obligation`  [INFERRED]
  evals/run.py → services/api/papertrail/db/models.py

## Import Cycles
- None detected.

## Communities (117 total, 29 thin omitted)

### Community 0 - "Message"
Cohesion: 0.19
Nodes (16): AnthropicProvider, Any, Purpose, T, Claude provider (official Anthropic SDK). Notes for the current models (see…, Message, Any, BaseModel (+8 more)

### Community 1 - "TEST"
Cohesion: 0.12
Nodes (21): CosineTopKAndTies, DocId, Scored, string_view, uint64_t, vector, fnv1a64(), hamming() (+13 more)

### Community 2 - "engine_py/__init__.py"
Cohesion: 0.08
Nodes (25): array, ModuleType, NodeSpec, _load(), analyze(), Any, Obligation dependency analysis matching engine/src/graph.cpp., _tarjan() (+17 more)

### Community 3 - "VectorIndex"
Cohesion: 0.10
Nodes (27): DocId, size_t, unordered_map, vector, VectorIndex, add, data_, dot_row (+19 more)

### Community 4 - "bm25.cpp"
Cohesion: 0.29
Nodes (9): Bm25Index::add(), Bm25Index::remove(), Bm25Index::search(), DocId, Scored, size_t, string_view, vector (+1 more)

### Community 5 - "models.py"
Cohesion: 0.19
Nodes (19): DeclarativeBase, AgentRun, AuditEvent, Base, Chunk, Entity, EntityMention, LlmUsage (+11 more)

### Community 6 - "TEST"
Cohesion: 0.12
Nodes (18): BackwardPassFloatAndCriticalPath, DetectsCyclesAndSelfLoops, analyze(), int64_t, NodeId, Obligation, pair, size_t (+10 more)

### Community 7 - "Analysis"
Cohesion: 0.12
Nodes (21): Analysis, conflicts, critical_path, cycles, latest_start, order, slack, Conflict (+13 more)

### Community 8 - "build_digest"
Cohesion: 0.06
Nodes (61): Plan, SearchStrategy, Daily digest: summarise a Plan into overdue / start-today / due-this-week /…, build_digest(), _bullet(), Digest, DigestItem, _fmt_date() (+53 more)

### Community 9 - "test_engine_parity.py"
Cohesion: 0.27
Nodes (13): composite, DrawFn, graphs(), given, SETTINGS, Property tests: the C++ engine (ptcore) must agree with the Python reference on…, test_bm25_parity(), test_graph_invariants() (+5 more)

### Community 10 - "errors.py"
Cohesion: 0.14
Nodes (13): FastAPI, JSONResponse, RateLimited, Typed application errors mapped to HTTP responses with stable error codes., RateLimiter, In-process sliding-window rate limiter (per key). Single-instance by design;…, constant_time_equals(), _error() (+5 more)

### Community 11 - "LlmGateway"
Cohesion: 0.19
Nodes (11): R, BudgetExceeded, LlmGateway, Purpose, T, UUID, Budget-check and record a non-chat AI cost (e.g. OCR pages). Raises…, Provider call with timeout, a tracing span and a latency histogram. (+3 more)

### Community 12 - "Requirements: ptcore engine"
Cohesion: 0.22
Nodes (8): Introduction, Requirement 1: Lexical index (BM25), Requirement 2: Vector index, Requirement 3: Fusion and diversity, Requirement 4: Near-duplicate detection, Requirement 5: Obligation dependency graph, Requirement 6: Bindings and parity, Requirements: ptcore engine

### Community 13 - "PaperTrail architecture"
Cohesion: 0.05
Nodes (34): Agent design, Core engine modules (domain-agnostic), Data model (PostgreSQL), Deployment, Observability, PaperTrail architecture, Product decisions, System overview (+26 more)

### Community 14 - "Requirements: temporal engine"
Cohesion: 0.29
Nodes (6): Introduction, Non-functional, Requirement 1: Find date expressions, Requirement 2: Deadline phrasing, Requirement 3: Day numbers for the planner, Requirements: temporal engine

### Community 15 - "Career skill map: what PaperTrail adds to the resume"
Cohesion: 0.33
Nodes (5): Career skill map: what PaperTrail adds to the resume, Course outline cross-check (friend's bootcamp syllabus, reference only), Deliberately not chosen (and why), Gaps PaperTrail closes, and how, What postings ask for (research, Nov 2026)

### Community 16 - "Design: ptcore engine"
Cohesion: 0.33
Nodes (5): Components, Design: ptcore engine, Error handling, Layout, Testing strategy

### Community 17 - "CircuitBreaker"
Cohesion: 0.33
Nodes (3): CircuitBreaker, Opens after `threshold` consecutive failures; half-opens after `cooldown`…, test_circuit_breaker_half_opens_after_cooldown()

### Community 18 - "Today.tsx"
Cohesion: 0.17
Nodes (20): Empty(), KIND_LABEL, KindTag(), RiskBadge(), daysBetween(), fmtDate(), relative(), RISK_LABEL (+12 more)

### Community 19 - "pull_request_template.md"
Cohesion: 0.50
Nodes (3): How it was tested, Risk, What and why

### Community 20 - "Tech steering"
Cohesion: 0.50
Nodes (3): Rules, Stack, Tech steering

### Community 21 - "Progress log"
Cohesion: 0.33
Nodes (5): 2026-11-27 — Kickoff, 2026-11-28 — Day 1: OCR, sharing, account controls, observability, 2026-11-28 — Night 1, later: Kiro digest, UX polish, CI pre-flight, 2026-11-28 — Night 1: working product end to end, Progress log

### Community 29 - "compilerOptions"
Cohesion: 0.08
Nodes (24): compilerOptions, isolatedModules, jsx, lib, module, moduleResolution, noEmit, noFallthroughCasesInSwitch (+16 more)

### Community 34 - "account.py"
Cohesion: 0.14
Nodes (22): delete_account(), delete_workspace(), _delete_workspace_data(), DeleteAccountIn, export_account(), _owned_workspaces(), BaseModel, delete (+14 more)

### Community 37 - "get_store"
Cohesion: 0.16
Nodes (6): AzureBlobStore, BlobStore, get_store(), Protocol, Blob storage for original uploads: local filesystem in dev/test, Azure Blob…, Uses DefaultAzureCredential (managed identity in Container Apps); no connection…

### Community 39 - "obligations.py"
Cohesion: 0.06
Nodes (96): Approval, DocumentDetail, _approval_out(), ask(), decide(), _execute(), list_approvals(), AsyncSession (+88 more)

### Community 40 - "find_dates"
Cohesion: 0.08
Nodes (44): parametrize, find_dates(), Find all date expressions in *text* relative to *anchor*. Patterns are matched…, Unit tests for papertrail.temporal. Covers every concrete example from…, test_1_march_2027(), test_5_business_days(), test_bare_year_not_matched(), test_case_insensitive() (+36 more)

### Community 41 - "parser.py"
Cohesion: 0.16
Nodes (37): Match, _add_business_days(), _add_months(), _apply_offset(), DateMention, _next_weekday(), _parse_month(), _parse_number() (+29 more)

### Community 42 - "tools.py"
Cohesion: 0.14
Nodes (31): _clip(), _conflicts(), _facts(), _fmt_item(), _list(), next_week(), _obj(), _plan() (+23 more)

### Community 43 - "parsers.py"
Cohesion: 0.55
Nodes (10): clean(), _docx(), _email(), from_ocr_pages(), _html(), parse(), ParsedDocument, ParseError (+2 more)

### Community 44 - "App.tsx"
Cohesion: 0.15
Nodes (20): App(), Home(), RequireAuth(), Layout(), NAV, ThemeToggle(), AuthProvider(), AuthState (+12 more)

### Community 45 - "worker.py"
Cohesion: 0.06
Nodes (50): LogRecord, Job, Postgres-backed work queue (claimed with FOR UPDATE SKIP LOCKED)., set_ocr(), claim(), complete(), enqueue(), fail() (+42 more)

### Community 46 - "test_temporal_properties.py"
Cohesion: 0.17
Nodes (20): date, given, settings, Hypothesis property tests for papertrail.temporal. Properties from requirements…, %B %d, %Y format: found with the right value and span., %Y-%m-%d format: found with the right value and span., %d %B %Y format: found with the right value and span., Every returned mention satisfies text[m.start:m.end] == m.text. (+12 more)

### Community 47 - "global_session"
Cohesion: 0.15
Nodes (31): client_ip(), create_user_with_workspace(), demo(), _issue(), login(), logout(), me(), get (+23 more)

### Community 48 - "Bm25Index"
Cohesion: 0.11
Nodes (18): Bm25, Bm25Index, add, b_, doc_len_, doc_terms_, k1_, postings_ (+10 more)

### Community 49 - "to_day"
Cohesion: 0.19
Nodes (12): Temporal engine public API. Re-exports :class:`DateMention`,…, from_day(), Return the number of days since 1970-01-01 (epoch day). Args: d: Any…, Inverse of :func:`to_day`. Args: n: Integer day offset from 1970-01-01.…, to_day(), to_day(from_day(n)) == n for every integer., test_roundtrip_from_day(), test_from_day_epoch() (+4 more)

### Community 50 - "gateway.py"
Cohesion: 0.09
Nodes (18): BaseSettings, model_validator, Runtime configuration. Everything comes from environment variables prefixed…, Settings, build_gateway(), The only entry point for model calls: budget gate, circuit breaker, timeout,…, cost_usd(), USD per 1M tokens (input, output). Used for the cost gate; unknown models count… (+10 more)

### Community 51 - "test_trust.py"
Cohesion: 0.16
Nodes (10): EvidenceIndex, normalize(), _normalize_with_map(), Evidence contract: an extracted claim is kept only if its quote occurs in the…, Normalizes a document once; then locates many quotes in it., given, Unit tests for the trust layer: evidence contract, critic, chunk offsets,…, test_strict_schema_is_closed_and_fully_required() (+2 more)

### Community 52 - "get_settings"
Cohesion: 0.26
Nodes (11): fixture, get_settings(), get_gateway(), set_gateway(), create_app(), lifespan(), _admin_url(), client() (+3 more)

### Community 53 - "offline_policy.py"
Cohesion: 0.31
Nodes (10): _bulletize(), compose(), decide(), draft_email(), _first_sentence_with(), _last_user(), _pretty_date(), Rule-based policy used by the offline provider. Same tools, same loop as a real… (+2 more)

### Community 54 - "demo/__init__.py"
Cohesion: 0.23
Nodes (11): UnsupportedMedia, date, UUID, Demo workspace: synthetic student documents with dates relative to the day the…, inline=True ingests now (tests, evals); otherwise jobs are queued and the UI…, render(), rendered_fixtures(), seed_demo_workspace() (+3 more)

### Community 55 - "ToolSpec"
Cohesion: 0.25
Nodes (7): AzureOpenAIProvider, Any, Purpose, T, Azure OpenAI provider (openai SDK). Supports API keys or keyless Entra ID auth…, Completion, ToolSpec

### Community 56 - "critic.py"
Cohesion: 0.31
Nodes (5): check(), _norm_money(), Answer verification. Cheap deterministic checks first; a model rewrite only…, Verdict, TestCritic

### Community 57 - "types.ts"
Cohesion: 0.12
Nodes (23): AgentPanel(), ask(), TOOL_LABEL, Turn, inline(), Markdown(), ApiError, JSON_HEADERS (+15 more)

### Community 58 - "devDependencies"
Cohesion: 0.12
Nodes (17): devDependencies, eslint, @eslint/js, jsdom, @tailwindcss/vite, @types/d3-force, @types/react-dom, typescript-eslint (+9 more)

### Community 60 - "UpstreamError"
Cohesion: 0.21
Nodes (13): UpstreamError, Embeds with the configured embedder. Never silently mixes vector spaces: if a…, Answer, FakeProvider, gateway(), Any, BaseModel, Gateway behaviour with fake providers: fallback, circuit breaker, structured… (+5 more)

### Community 61 - "Global Leaders Scholarship 2027 — Application Guide"
Cohesion: 0.40
Nodes (4): After you apply, Eligibility, Global Leaders Scholarship 2027 — Application Guide, How to apply

### Community 62 - "mcp_server.py"
Cohesion: 0.15
Nodes (12): ask_agent(), Client, conflicts(), Any, PaperTrail MCP server: lets Kiro, Claude Desktop or any MCP client query your…, Obligations to work on in the next `days` days, in priority order (uses the…, Deadlines that cannot all be met: impossible dependency chains, wrong ordering,…, Hybrid keyword + semantic search over the user's documents; returns cited… (+4 more)

### Community 63 - "dependencies"
Cohesion: 0.13
Nodes (15): dependencies, clsx, d3-force, lucide-react, react, react-dom, react-router-dom, @tanstack/react-query (+7 more)

### Community 65 - "api"
Cohesion: 0.17
Nodes (16): Spinner(), api(), del(), patch(), refresh(), upload(), bytes(), DocCard() (+8 more)

### Community 66 - "rules.py"
Cohesion: 0.19
Nodes (14): _duration(), _emit(), extract(), _kind(), date, Deterministic extractor: the offline path and the fallback when no model is…, Short action title: start at the action verb, drop the date phrase (shown…, Sentence spans with exact offsets. Does not split inside numbers ($8,420.50),… (+6 more)

### Community 67 - "package.json"
Cohesion: 0.17
Nodes (11): name, private, scripts, build, dev, lint, preview, test (+3 more)

### Community 75 - "post"
Cohesion: 0.27
Nodes (8): post(), Workspace, AuthPage(), submit(), FEATURES, Landing(), tryDemo(), add()

### Community 76 - "loop.py"
Cohesion: 0.19
Nodes (11): _event(), Any, date, UUID, The agent loop: plan → call tools → observe → answer → verify. Streams events…, read_only=True (workspace viewers) exposes only `read` tools: no approvals, no…, run_agent(), PaperTrail: turn paperwork into a verified, connected plan. (+3 more)

### Community 77 - "module.cpp"
Cohesion: 0.25
Nodes (7): PYBIND11_MODULE(), main(), Any, Benchmark: ptcore (C++) vs the pure-Python reference vs NumPy, on synthetic…, timeit(), m, ptcore

### Community 78 - "tokenize"
Cohesion: 0.33
Nodes (9): append_utf8(), size_t, string, string_view, vector, decode(), is_cjk(), is_separator() (+1 more)

### Community 79 - "useWorkspaceId"
Cohesion: 0.17
Nodes (11): ApprovalCard(), PageHeader(), useFacts(), useWorkspaceId(), GraphEdge, GraphNode, COLOR, GraphPage() (+3 more)

### Community 80 - "TEST"
Cohesion: 0.29
Nodes (7): CjkIsOneTokenPerCodePoint, EmptyInput, TEST(), InvalidUtf8IsSeparator, KeepsAccentedLetters, LowercasesAsciiAndSplitsPunctuation, Tokenize

### Community 81 - "Requirements: agent core"
Cohesion: 0.25
Nodes (7): Introduction, Requirement 1: Tool-using loop, Requirement 2: Grounding, Requirement 3: Human in the loop, Requirement 4: Prompt-injection resistance, Requirement 5: Provider parity and degradation, Requirements: agent core

### Community 82 - "Requirements: daily digest"
Cohesion: 0.29
Nodes (6): Introduction, Non-functional, Requirement 1: Digest content, Requirement 2: Rendering, Requirement 3: API, Requirements: daily digest

### Community 83 - "Owner TODO (things only you can do)"
Cohesion: 0.33
Nodes (5): 1. Today / tomorrow (blocking), 2. Accounts and keys (for the hosted demo URL), 3. Submission materials, 4. Decisions I made for you (change any of them), Owner TODO (things only you can do)

### Community 84 - "papertrail"
Cohesion: 0.40
Nodes (4): PAPERTRAIL_URL, papertrail, uv, papertrail-mcp

### Community 105 - "Requirements: OCR intake (scanned PDFs and photos)"
Cohesion: 0.29
Nodes (6): Introduction, Requirement 1: Accept images and scanned PDFs, Requirement 2: OCR adapter, Requirement 3: Limits and cost, Requirement 4: Tests, Requirements: OCR intake (scanned PDFs and photos)

### Community 106 - "Resume bullets (draft, truthful as of 2026-11-28)"
Cohesion: 0.40
Nodes (4): Interview talking points (true stories), Project entry, Resume bullets (draft, truthful as of 2026-11-28), Skills line additions

### Community 109 - "pipeline.py"
Cohesion: 0.14
Nodes (20): chunk_pages(), ChunkSpan, Page-aware chunking with character offsets into the full document text (for…, Greedy sentence packing per page; chunks never cross pages so citations name…, ingest_document(), is_near_duplicate(), _mark_failed(), _ocr() (+12 more)

### Community 110 - "members.py"
Cohesion: 0.22
Nodes (20): add_member(), change_role(), list_members(), MemberIn, MemberOut, BaseModel, delete, get (+12 more)

### Community 111 - "extraction/service.py"
Cohesion: 0.18
Nodes (15): ExtractedEntity, ExtractedItem, Extraction, BaseModel, Structured-output contract for obligation extraction (shared by LLM and rule…, date, UUID, Extraction pipeline step: model (if available) or rules → evidence check →… (+7 more)

### Community 112 - "session.py"
Cohesion: 0.21
Nodes (13): async_sessionmaker, AsyncEngine, Connection, _main(), Alembic environment (async). URL comes from PAPERTRAIL_DATABASE_URL., _run(), dispose(), get_engine() (+5 more)

### Community 113 - "deps.py"
Cohesion: 0.23
Nodes (13): Cookie, Depends, Header, current_user(), CurrentUser, Path, UUID, Request dependencies: authenticated user and authorized workspace (decided… (+5 more)

### Community 114 - "AppError"
Cohesion: 0.18
Nodes (9): Exception, AppError, AzureDocumentIntelligence, get_ocr(), OcrClient, OcrError, Protocol, OCR for scanned PDFs and photos via Azure AI Document Intelligence (prebuilt-… (+1 more)

### Community 115 - "run"
Cohesion: 0.47
Nodes (5): main(), _match(), Any, PaperTrail eval harness: runs the real pipeline on the golden semester and…, run()

## Knowledge Gaps
- **202 isolated node(s):** `uv`, `papertrail-mcp`, `PAPERTRAIL_URL`, `name`, `private` (+197 more)
  These have ≤1 connection - possible missing edges or undocumented components.
- **29 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `find_dates()` connect `find_dates` to `rules.py`, `test_timezone_suffix_does_not_eat_words`, `parser.py`, `test_temporal_properties.py`, `extraction/service.py`, `to_day`, `critic.py`?**
  _High betweenness centrality (0.063) - this node is a cross-community bridge._
- **Why does `PYBIND11_MODULE()` connect `module.cpp` to `TEST`?**
  _High betweenness centrality (0.053) - this node is a cross-community bridge._
- **Are the 2 inferred relationships involving `scoped_session()` (e.g. with `run()` and `.text()`) actually correct?**
  _`scoped_session()` has 2 INFERRED edges - model-reasoned connections that need verification._
- **What connects `uv`, `papertrail-mcp`, `PAPERTRAIL_URL` to the rest of the system?**
  _202 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `TEST` be split into smaller, more focused modules?**
  _Cohesion score 0.1225296442687747 - nodes in this community are weakly interconnected._
- **Should `engine_py/__init__.py` be split into smaller, more focused modules?**
  _Cohesion score 0.07676767676767676 - nodes in this community are weakly interconnected._
- **Should `VectorIndex` be split into smaller, more focused modules?**
  _Cohesion score 0.10114942528735632 - nodes in this community are weakly interconnected._