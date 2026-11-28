# Graph Report - PaperTrail  (2026-11-27)

## Corpus Check
- 165 files · ~60,479 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 1287 nodes · 2924 edges · 104 communities (77 shown, 27 thin omitted)
- Extraction: 93% EXTRACTED · 7% INFERRED · 0% AMBIGUOUS · INFERRED: 195 edges (avg confidence: 0.93)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `e4d00e5f`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- test_trust.py
- TEST
- engine_py/__init__.py
- VectorIndex
- bm25.cpp
- models.py
- TEST
- Analysis
- session.py
- test_engine_parity.py
- errors.py
- gateway.py
- Requirements: ptcore engine
- PaperTrail
- Requirements: temporal engine
- Career skill map: what PaperTrail adds to the resume
- Design: ptcore engine
- Provider
- types.ts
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
- conftest.py
- workspaces.py
- obligations.py
- find_dates
- parser.py
- tools.py
- pipeline.py
- agent.py
- run_one
- to_day
- auth.py
- Bm25Index
- global_session
- Completion
- deps.py
- get_settings
- Message
- demo/__init__.py
- Settings
- AnthropicProvider
- analyze
- devDependencies
- LocalBlobStore
- UpstreamError
- Global Leaders Scholarship 2027 — Application Guide
- mcp_server.py
- dependencies
- CPSC 310 — Introduction to Software Engineering (Winter Term 2)
- api/schemas.py
- rules.py
- package.json
- parsers.py
- build_plan
- test_end_to_end.py
- tokenize
- chunk_pages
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

## God Nodes (most connected - your core abstractions)
1. `find_dates()` - 60 edges
2. `scoped_session()` - 39 edges
3. `Message` - 30 edges
4. `global_session()` - 29 edges
5. `Obligation` - 28 edges
6. `get_settings()` - 26 edges
7. `LlmGateway` - 26 edges
8. `Document` - 25 edges
9. `ingest_document()` - 24 edges
10. `Settings` - 23 edges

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

## Communities (104 total, 27 thin omitted)

### Community 0 - "test_trust.py"
Cohesion: 0.19
Nodes (13): Claude provider (official Anthropic SDK). Notes for the current models (see…, Azure OpenAI provider (openai SDK). Supports API keys or keyless Entra ID auth…, Any, BaseModel, Provider-neutral LLM types shared by the gateway, the providers and the agent…, JSON schema accepted by strict structured-output modes (OpenAI and Claude):…, strict_schema(), ToolCall (+5 more)

### Community 1 - "TEST"
Cohesion: 0.12
Nodes (22): Bm25, CosineTopKAndTies, DocId, Scored, string_view, uint64_t, vector, fnv1a64() (+14 more)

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
Cohesion: 0.07
Nodes (40): DeclarativeBase, _event(), Any, date, UUID, The agent loop: plan → call tools → observe → answer → verify. Streams events…, run_agent(), AgentRun (+32 more)

### Community 6 - "TEST"
Cohesion: 0.20
Nodes (10): BackwardPassFloatAndCriticalPath, DetectsCyclesAndSelfLoops, TEST(), Graph, InfeasibleWhenPrerequisiteWorkDoesNotFit, LongChainDoesNotOverflowStack, OrderConflict, OverloadWindowsAreNotRepeatedForSubsets (+2 more)

### Community 7 - "Analysis"
Cohesion: 0.12
Nodes (21): Analysis, conflicts, critical_path, cycles, latest_start, order, slack, Conflict (+13 more)

### Community 8 - "session.py"
Cohesion: 0.19
Nodes (14): async_sessionmaker, AsyncEngine, Connection, _main(), Alembic environment (async). URL comes from PAPERTRAIL_DATABASE_URL., _run(), dispose(), get_engine() (+6 more)

### Community 9 - "test_engine_parity.py"
Cohesion: 0.15
Nodes (19): composite, DrawFn, main(), Any, Benchmark: ptcore (C++) vs the pure-Python reference vs NumPy, on synthetic…, timeit(), ptcore, PaperTrail: turn paperwork into a verified, connected plan. (+11 more)

### Community 10 - "errors.py"
Cohesion: 0.18
Nodes (11): Exception, AppError, Conflict, NotFound, PayloadTooLarge, RateLimited, Typed application errors mapped to HTTP responses with stable error codes., UnsupportedMedia (+3 more)

### Community 11 - "gateway.py"
Cohesion: 0.17
Nodes (13): BudgetExceeded, build_gateway(), LlmGateway, Purpose, T, UUID, The only entry point for model calls: budget gate, circuit breaker, timeout,…, Returns (completion, degraded). Degraded means the offline policy answered… (+5 more)

### Community 12 - "Requirements: ptcore engine"
Cohesion: 0.22
Nodes (8): Introduction, Requirement 1: Lexical index (BM25), Requirement 2: Vector index, Requirement 3: Fusion and diversity, Requirement 4: Near-duplicate detection, Requirement 5: Obligation dependency graph, Requirement 6: Bindings and parity, Requirements: ptcore engine

### Community 13 - "PaperTrail"
Cohesion: 0.05
Nodes (32): Agent design, Core engine modules (domain-agnostic), Data model (PostgreSQL), Deployment, PaperTrail architecture, Product decisions, System overview, Engine benchmarks (+24 more)

### Community 14 - "Requirements: temporal engine"
Cohesion: 0.29
Nodes (6): Introduction, Non-functional, Requirement 1: Find date expressions, Requirement 2: Deadline phrasing, Requirement 3: Day numbers for the planner, Requirements: temporal engine

### Community 15 - "Career skill map: what PaperTrail adds to the resume"
Cohesion: 0.33
Nodes (5): Career skill map: what PaperTrail adds to the resume, Course outline cross-check (friend's bootcamp syllabus, reference only), Deliberately not chosen (and why), Gaps PaperTrail closes, and how, What postings ask for (research, Nov 2026)

### Community 16 - "Design: ptcore engine"
Cohesion: 0.33
Nodes (5): Components, Design: ptcore engine, Error handling, Layout, Testing strategy

### Community 17 - "Provider"
Cohesion: 0.15
Nodes (7): CircuitBreaker, Opens after `threshold` consecutive failures; half-opens after `cooldown`…, Provider, Protocol, Purpose, T, test_circuit_breaker_half_opens_after_cooldown()

### Community 18 - "types.ts"
Cohesion: 0.05
Nodes (85): App(), Home(), RequireAuth(), AgentPanel(), ask(), ApprovalCard(), TOOL_LABEL, Turn (+77 more)

### Community 19 - "pull_request_template.md"
Cohesion: 0.50
Nodes (3): How it was tested, Risk, What and why

### Community 20 - "Tech steering"
Cohesion: 0.50
Nodes (3): Rules, Stack, Tech steering

### Community 29 - "compilerOptions"
Cohesion: 0.08
Nodes (24): compilerOptions, isolatedModules, jsx, lib, module, moduleResolution, noEmit, noFallthroughCasesInSwitch (+16 more)

### Community 34 - "conftest.py"
Cohesion: 0.38
Nodes (6): fixture, _admin_url(), client(), database_url(), Test configuration. Integration tests need PostgreSQL + pgvector. CI provides…, TempPathFactory

### Community 37 - "workspaces.py"
Cohesion: 0.23
Nodes (24): DocumentDetail, DocumentDetail, DocumentOut, FactOut, add_fact(), delete_document(), delete_fact(), _doc_out() (+16 more)

### Community 39 - "obligations.py"
Cohesion: 0.16
Nodes (28): patch, add_edge(), _bump(), calendar(), create_obligation(), get_graph(), get_plan(), ics_calendar() (+20 more)

### Community 40 - "find_dates"
Cohesion: 0.06
Nodes (52): check(), _norm_money(), Answer verification. Cheap deterministic checks first; a model rewrite only…, Verdict, find_dates(), Find all date expressions in *text* relative to *anchor*. Patterns are matched…, Unit tests for papertrail.temporal. Covers every concrete example from…, Regression (found in review): the case-insensitive timezone suffix consumed… (+44 more)

### Community 41 - "parser.py"
Cohesion: 0.16
Nodes (37): Match, _add_business_days(), _add_months(), _apply_offset(), DateMention, _next_weekday(), _parse_month(), _parse_number() (+29 more)

### Community 42 - "tools.py"
Cohesion: 0.14
Nodes (31): _clip(), _conflicts(), _facts(), _fmt_item(), _list(), next_week(), _obj(), _plan() (+23 more)

### Community 43 - "pipeline.py"
Cohesion: 0.12
Nodes (16): AzureBlobStore, BlobStore, get_store(), Protocol, Blob storage for original uploads: local filesystem in dev/test, Azure Blob…, Uses DefaultAzureCredential (managed identity in Container Apps); no connection…, ingest_document(), is_near_duplicate() (+8 more)

### Community 44 - "agent.py"
Cohesion: 0.21
Nodes (18): Approval, _approval_out(), ask(), decide(), _execute(), list_approvals(), AsyncSession, get (+10 more)

### Community 45 - "run_one"
Cohesion: 0.24
Nodes (13): Job, Postgres-backed work queue (claimed with FOR UPDATE SKIP LOCKED)., claim(), complete(), enqueue(), fail(), Any, AsyncSession (+5 more)

### Community 46 - "to_day"
Cohesion: 0.12
Nodes (29): Temporal engine public API. Re-exports :class:`DateMention`,…, from_day(), Return the number of days since 1970-01-01 (epoch day). Args: d: Any…, Inverse of :func:`to_day`. Args: n: Integer day offset from 1970-01-01.…, to_day(), date, given, settings (+21 more)

### Community 47 - "auth.py"
Cohesion: 0.18
Nodes (25): Request, client_ip(), demo(), _issue(), login(), logout(), me(), get (+17 more)

### Community 48 - "Bm25Index"
Cohesion: 0.11
Nodes (17): Bm25Index, add, b_, doc_len_, doc_terms_, k1_, postings_, remove (+9 more)

### Community 49 - "global_session"
Cohesion: 0.27
Nodes (11): create_user_with_workspace(), create_workspace(), list_workspaces(), UserDep, hash_password(), Membership, Workspace, global_session() (+3 more)

### Community 50 - "Completion"
Cohesion: 0.22
Nodes (8): Embeds with the configured embedder. Never silently mixes vector spaces: if a…, _bucket(), hash_embed(), OfflineProvider, Purpose, T, Deterministic provider: no network, no keys. Powers CI, evals, the zero-config…, Completion

### Community 51 - "deps.py"
Cohesion: 0.16
Nodes (17): Cookie, Depends, Header, current_user(), CurrentUser, Path, UUID, Request dependencies: authenticated user and authorized workspace (decided… (+9 more)

### Community 52 - "get_settings"
Cohesion: 0.14
Nodes (20): FastAPI, JSONResponse, LogRecord, get_settings(), Runtime configuration. Everything comes from environment variables prefixed…, User, get_gateway(), create_app() (+12 more)

### Community 53 - "Message"
Cohesion: 0.32
Nodes (11): _bulletize(), compose(), decide(), draft_email(), _first_sentence_with(), _last_user(), _pretty_date(), Rule-based policy used by the offline provider. Same tools, same loop as a real… (+3 more)

### Community 54 - "demo/__init__.py"
Cohesion: 0.18
Nodes (14): main(), _match(), Any, PaperTrail eval harness: runs the real pipeline on the golden semester and…, run(), date, UUID, Demo workspace: synthetic student documents with dates relative to the day the… (+6 more)

### Community 55 - "Settings"
Cohesion: 0.19
Nodes (8): BaseSettings, model_validator, Settings, AzureOpenAIProvider, Any, Purpose, T, test_openai_mapping_uses_tool_role_and_json_arguments()

### Community 56 - "AnthropicProvider"
Cohesion: 0.36
Nodes (5): AnthropicProvider, Any, Purpose, T, test_anthropic_mapping_merges_tool_results_and_replays_raw()

### Community 57 - "analyze"
Cohesion: 0.22
Nodes (10): PYBIND11_MODULE(), analyze(), int64_t, NodeId, Obligation, pair, size_t, vector (+2 more)

### Community 58 - "devDependencies"
Cohesion: 0.12
Nodes (17): devDependencies, eslint, @eslint/js, jsdom, @tailwindcss/vite, @types/d3-force, @types/react-dom, typescript-eslint (+9 more)

### Community 60 - "UpstreamError"
Cohesion: 0.25
Nodes (12): UpstreamError, Answer, FakeProvider, gateway(), Any, BaseModel, Gateway behaviour with fake providers: fallback, circuit breaker, structured…, test_breaker_opens_after_repeated_failures_then_skips_provider() (+4 more)

### Community 61 - "Global Leaders Scholarship 2027 — Application Guide"
Cohesion: 0.40
Nodes (4): After you apply, Eligibility, Global Leaders Scholarship 2027 — Application Guide, How to apply

### Community 62 - "mcp_server.py"
Cohesion: 0.15
Nodes (12): ask_agent(), Client, conflicts(), Any, PaperTrail MCP server: lets Kiro, Claude Desktop or any MCP client query your…, Obligations to work on in the next `days` days, in priority order (uses the…, Deadlines that cannot all be met: impossible dependency chains, wrong ordering,…, Hybrid keyword + semantic search over the user's documents; returns cited… (+4 more)

### Community 63 - "dependencies"
Cohesion: 0.13
Nodes (15): dependencies, clsx, d3-force, lucide-react, react, react-dom, react-router-dom, @tanstack/react-query (+7 more)

### Community 65 - "api/schemas.py"
Cohesion: 0.25
Nodes (13): AskIn, ConflictOut, EdgeIn, FactIn, LoginIn, ObligationCreate, ObligationPatch, PlanOut (+5 more)

### Community 66 - "rules.py"
Cohesion: 0.11
Nodes (25): parametrize, _duration(), _emit(), extract(), _kind(), date, Deterministic extractor: the offline path and the fallback when no model is…, Short action title: start at the action verb, drop the date phrase (shown… (+17 more)

### Community 67 - "package.json"
Cohesion: 0.17
Nodes (11): name, private, scripts, build, dev, lint, preview, test (+3 more)

### Community 75 - "parsers.py"
Cohesion: 0.47
Nodes (9): clean(), _docx(), _email(), _html(), parse(), ParsedDocument, ParseError, _pdf() (+1 more)

### Community 76 - "build_plan"
Cohesion: 0.29
Nodes (10): build_plan(), ConflictView, Plan, AsyncSession, date, UUID, Obligation planning on top of ptcore.analyze: order, float, critical path,…, What to work on now: anything overdue, due soon, or whose latest start falls… (+2 more)

### Community 77 - "test_end_to_end.py"
Cohesion: 0.42
Nodes (10): _drain_jobs(), Any, End-to-end through the HTTP API with the offline provider: upload → worker →…, _register(), _sse(), test_approval_requires_user_decision(), test_auth_hardening(), test_full_flow() (+2 more)

### Community 78 - "tokenize"
Cohesion: 0.33
Nodes (9): append_utf8(), size_t, string, string_view, vector, decode(), is_cjk(), is_separator() (+1 more)

### Community 79 - "chunk_pages"
Cohesion: 0.28
Nodes (6): chunk_pages(), ChunkSpan, Page-aware chunking with character offsets into the full document text (for…, Greedy sentence packing per page; chunks never cross pages so citations name…, given, TestChunker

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

## Knowledge Gaps
- **183 isolated node(s):** `uv`, `papertrail-mcp`, `PAPERTRAIL_URL`, `name`, `private` (+178 more)
  These have ≤1 connection - possible missing edges or undocumented components.
- **27 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `PYBIND11_MODULE()` connect `analyze` to `TEST`, `test_engine_parity.py`?**
  _High betweenness centrality (0.057) - this node is a cross-community bridge._
- **Why does `ptcore` connect `test_engine_parity.py` to `analyze`?**
  _High betweenness centrality (0.056) - this node is a cross-community bridge._
- **Why does `find_dates()` connect `find_dates` to `parser.py`, `rules.py`, `models.py`, `to_day`?**
  _High betweenness centrality (0.056) - this node is a cross-community bridge._
- **Are the 2 inferred relationships involving `scoped_session()` (e.g. with `run()` and `.text()`) actually correct?**
  _`scoped_session()` has 2 INFERRED edges - model-reasoned connections that need verification._
- **Are the 8 inferred relationships involving `Message` (e.g. with `compose()` and `decide()`) actually correct?**
  _`Message` has 8 INFERRED edges - model-reasoned connections that need verification._
- **Are the 17 inferred relationships involving `Obligation` (e.g. with `run()` and `_valid_ids()`) actually correct?**
  _`Obligation` has 17 INFERRED edges - model-reasoned connections that need verification._
- **What connects `uv`, `papertrail-mcp`, `PAPERTRAIL_URL` to the rest of the system?**
  _183 weakly-connected nodes found - possible documentation gaps or missing edges._