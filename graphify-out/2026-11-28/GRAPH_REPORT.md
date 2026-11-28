# Graph Report - PaperTrail  (2026-11-27)

## Corpus Check
- 165 files · ~60,694 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 1288 nodes · 2925 edges · 105 communities (77 shown, 28 thin omitted)
- Extraction: 93% EXTRACTED · 7% INFERRED · 0% AMBIGUOUS · INFERRED: 195 edges (avg confidence: 0.93)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `e4d00e5f`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- Message
- TEST
- engine_py/__init__.py
- VectorIndex
- bm25.cpp
- extraction/service.py
- TEST
- Analysis
- session.py
- retrieval/service.py
- errors.py
- LlmGateway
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
- Settings
- workspaces.py
- find_dates
- parser.py
- tools.py
- scoped_session
- models.py
- run_one
- test_temporal_properties.py
- auth.py
- Bm25Index
- to_day
- gateway.py
- EvidenceIndex
- get_settings
- offline_policy.py
- demo/__init__.py
- ToolSpec
- critic.py
- sentences
- devDependencies
- LocalBlobStore
- UpstreamError
- Global Leaders Scholarship 2027 — Application Guide
- mcp_server.py
- dependencies
- CPSC 310 — Introduction to Software Engineering (Winter Term 2)
- BlobStore
- rules.py
- package.json
- parsers.py
- run_agent
- test_end_to_end.py
- tokenize
- test_trust.py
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
- `run()` --uses--> `Document`  [INFERRED]
  evals/run.py → services/api/papertrail/db/models.py
- `run()` --uses--> `Obligation`  [INFERRED]
  evals/run.py → services/api/papertrail/db/models.py
- `run()` --calls--> `dispose()`  [INFERRED]
  evals/run.py → services/api/papertrail/db/session.py

## Import Cycles
- None detected.

## Communities (105 total, 28 thin omitted)

### Community 0 - "Message"
Cohesion: 0.19
Nodes (16): AnthropicProvider, Any, Purpose, T, Claude provider (official Anthropic SDK). Notes for the current models (see…, Message, Any, BaseModel (+8 more)

### Community 1 - "TEST"
Cohesion: 0.12
Nodes (22): Bm25, CosineTopKAndTies, DocId, Scored, string_view, uint64_t, vector, fnv1a64() (+14 more)

### Community 2 - "engine_py/__init__.py"
Cohesion: 0.09
Nodes (22): array, NodeSpec, analyze(), Any, Obligation dependency analysis matching engine/src/graph.cpp., _tarjan(), Pure-Python reference implementation of the ptcore C++ engine. Same signatures…, Bm25Index (+14 more)

### Community 3 - "VectorIndex"
Cohesion: 0.10
Nodes (27): DocId, size_t, unordered_map, vector, VectorIndex, add, data_, dot_row (+19 more)

### Community 4 - "bm25.cpp"
Cohesion: 0.29
Nodes (9): Bm25Index::add(), Bm25Index::remove(), Bm25Index::search(), DocId, Scored, size_t, string_view, vector (+1 more)

### Community 5 - "extraction/service.py"
Cohesion: 0.21
Nodes (17): Entity, EntityMention, ObligationEdge, ExtractionStats, persist_extraction(), AsyncSession, date, UUID (+9 more)

### Community 6 - "TEST"
Cohesion: 0.10
Nodes (21): BackwardPassFloatAndCriticalPath, DetectsCyclesAndSelfLoops, PYBIND11_MODULE(), analyze(), int64_t, NodeId, Obligation, pair (+13 more)

### Community 7 - "Analysis"
Cohesion: 0.12
Nodes (21): Analysis, conflicts, critical_path, cycles, latest_start, order, slack, Conflict (+13 more)

### Community 8 - "session.py"
Cohesion: 0.19
Nodes (14): async_sessionmaker, AsyncEngine, Connection, _main(), Alembic environment (async). URL comes from PAPERTRAIL_DATABASE_URL., _run(), dispose(), get_engine() (+6 more)

### Community 9 - "retrieval/service.py"
Cohesion: 0.10
Nodes (26): composite, DrawFn, main(), Any, Benchmark: ptcore (C++) vs the pure-Python reference vs NumPy, on synthetic…, timeit(), PaperTrail: turn paperwork into a verified, connected plan., ChunkMeta (+18 more)

### Community 10 - "errors.py"
Cohesion: 0.18
Nodes (10): Exception, AppError, BudgetExceeded, PayloadTooLarge, RateLimited, Typed application errors mapped to HTTP responses with stable error codes., UnsupportedMedia, RateLimiter (+2 more)

### Community 11 - "LlmGateway"
Cohesion: 0.22
Nodes (8): LlmGateway, Purpose, T, UUID, Returns (completion, degraded). Degraded means the offline policy answered…, Validated structured output, or None when no model is available (caller uses…, Embeds with the configured embedder. Never silently mixes vector spaces: if a…, Vectors from different embedders are not comparable; stored with each chunk set.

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

### Community 21 - "Progress log"
Cohesion: 0.50
Nodes (3): 2026-11-27 — Kickoff, 2026-11-28 — Night 1: working product end to end, Progress log

### Community 29 - "compilerOptions"
Cohesion: 0.08
Nodes (24): compilerOptions, isolatedModules, jsx, lib, module, moduleResolution, noEmit, noFallthroughCasesInSwitch (+16 more)

### Community 34 - "conftest.py"
Cohesion: 0.38
Nodes (6): fixture, _admin_url(), client(), database_url(), Test configuration. Integration tests need PostgreSQL + pgvector. CI provides…, TempPathFactory

### Community 37 - "Settings"
Cohesion: 0.16
Nodes (6): BaseSettings, model_validator, Settings, AzureBlobStore, Blob storage for original uploads: local filesystem in dev/test, Azure Blob…, Uses DefaultAzureCredential (managed identity in Container Apps); no connection…

### Community 39 - "workspaces.py"
Cohesion: 0.06
Nodes (92): Approval, DocumentDetail, patch, _approval_out(), ask(), decide(), _execute(), list_approvals() (+84 more)

### Community 40 - "find_dates"
Cohesion: 0.09
Nodes (42): find_dates(), Find all date expressions in *text* relative to *anchor*. Patterns are matched…, Unit tests for papertrail.temporal. Covers every concrete example from…, test_1_march_2027(), test_5_business_days(), test_bare_year_not_matched(), test_case_insensitive(), test_december_4_time_suffix() (+34 more)

### Community 41 - "parser.py"
Cohesion: 0.16
Nodes (37): Match, _add_business_days(), _add_months(), _apply_offset(), DateMention, _next_weekday(), _parse_month(), _parse_number() (+29 more)

### Community 42 - "tools.py"
Cohesion: 0.15
Nodes (32): UUID, The agent loop: plan → call tools → observe → answer → verify. Streams events…, _clip(), _conflicts(), _facts(), _fmt_item(), _list(), next_week() (+24 more)

### Community 43 - "scoped_session"
Cohesion: 0.18
Nodes (15): ModuleType, Session bound to one workspace: sets app.workspace_id for row-level security in…, scoped_session(), _load(), Engine facade: the compiled C++ core when available, else the pure-Python…, ingest_document(), is_near_duplicate(), _mark_failed() (+7 more)

### Community 44 - "models.py"
Cohesion: 0.24
Nodes (8): DeclarativeBase, AgentRun, AuditEvent, Base, Chunk, LlmUsage, SQLAlchemy models. Every tenant table carries workspace_id and is protected by…, TimestampMixin

### Community 45 - "run_one"
Cohesion: 0.24
Nodes (13): Job, Postgres-backed work queue (claimed with FOR UPDATE SKIP LOCKED)., claim(), complete(), enqueue(), fail(), Any, AsyncSession (+5 more)

### Community 46 - "test_temporal_properties.py"
Cohesion: 0.17
Nodes (20): date, given, settings, Hypothesis property tests for papertrail.temporal. Properties from requirements…, %B %d, %Y format: found with the right value and span., %Y-%m-%d format: found with the right value and span., %d %B %Y format: found with the right value and span., Every returned mention satisfies text[m.start:m.end] == m.text. (+12 more)

### Community 47 - "auth.py"
Cohesion: 0.09
Nodes (51): Cookie, Depends, Header, Request, client_ip(), create_user_with_workspace(), demo(), _issue() (+43 more)

### Community 48 - "Bm25Index"
Cohesion: 0.11
Nodes (17): Bm25Index, add, b_, doc_len_, doc_terms_, k1_, postings_, remove (+9 more)

### Community 49 - "to_day"
Cohesion: 0.19
Nodes (12): Temporal engine public API. Re-exports :class:`DateMention`,…, from_day(), Return the number of days since 1970-01-01 (epoch day). Args: d: Any…, Inverse of :func:`to_day`. Args: n: Integer day offset from 1970-01-01.…, to_day(), to_day(from_day(n)) == n for every integer., test_roundtrip_from_day(), test_from_day_epoch() (+4 more)

### Community 50 - "gateway.py"
Cohesion: 0.17
Nodes (11): build_gateway(), The only entry point for model calls: budget gate, circuit breaker, timeout,…, set_gateway(), cost_usd(), USD per 1M tokens (input, output). Used for the cost gate; unknown models count…, _bucket(), hash_embed(), OfflineProvider (+3 more)

### Community 51 - "EvidenceIndex"
Cohesion: 0.27
Nodes (6): EvidenceIndex, normalize(), _normalize_with_map(), Evidence contract: an extracted claim is kept only if its quote occurs in the…, Normalizes a document once; then locates many quotes in it., TestEvidence

### Community 52 - "get_settings"
Cohesion: 0.14
Nodes (19): FastAPI, JSONResponse, LogRecord, get_settings(), Runtime configuration. Everything comes from environment variables prefixed…, get_gateway(), create_app(), _error() (+11 more)

### Community 53 - "offline_policy.py"
Cohesion: 0.29
Nodes (10): _bulletize(), compose(), decide(), draft_email(), _first_sentence_with(), _last_user(), _pretty_date(), Rule-based policy used by the offline provider. Same tools, same loop as a real… (+2 more)

### Community 54 - "demo/__init__.py"
Cohesion: 0.18
Nodes (15): main(), _match(), Any, PaperTrail eval harness: runs the real pipeline on the golden semester and…, run(), get_store(), date, UUID (+7 more)

### Community 55 - "ToolSpec"
Cohesion: 0.25
Nodes (7): AzureOpenAIProvider, Any, Purpose, T, Azure OpenAI provider (openai SDK). Supports API keys or keyless Entra ID auth…, Completion, ToolSpec

### Community 56 - "critic.py"
Cohesion: 0.31
Nodes (5): check(), _norm_money(), Answer verification. Cheap deterministic checks first; a model rewrite only…, Verdict, TestCritic

### Community 57 - "sentences"
Cohesion: 0.29
Nodes (5): _emit(), Sentence spans with exact offsets. Does not split inside numbers ($8,420.50),…, Sentence, sentences(), TestRules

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

### Community 66 - "rules.py"
Cohesion: 0.15
Nodes (20): parametrize, _duration(), extract(), _kind(), date, Deterministic extractor: the offline path and the fallback when no model is…, Short action title: start at the action verb, drop the date phrase (shown…, _title() (+12 more)

### Community 67 - "package.json"
Cohesion: 0.17
Nodes (11): name, private, scripts, build, dev, lint, preview, test (+3 more)

### Community 75 - "parsers.py"
Cohesion: 0.56
Nodes (9): clean(), _docx(), _email(), _html(), parse(), ParsedDocument, ParseError, _pdf() (+1 more)

### Community 76 - "run_agent"
Cohesion: 0.67
Nodes (4): _event(), Any, date, run_agent()

### Community 77 - "test_end_to_end.py"
Cohesion: 0.42
Nodes (10): _drain_jobs(), Any, End-to-end through the HTTP API with the offline provider: upload → worker →…, _register(), _sse(), test_approval_requires_user_decision(), test_auth_hardening(), test_full_flow() (+2 more)

### Community 78 - "tokenize"
Cohesion: 0.33
Nodes (9): append_utf8(), size_t, string, string_view, vector, decode(), is_cjk(), is_separator() (+1 more)

### Community 79 - "test_trust.py"
Cohesion: 0.21
Nodes (8): chunk_pages(), ChunkSpan, Page-aware chunking with character offsets into the full document text (for…, Greedy sentence packing per page; chunks never cross pages so citations name…, given, Unit tests for the trust layer: evidence contract, critic, chunk offsets,…, test_strict_schema_is_closed_and_fully_required(), TestChunker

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
- **184 isolated node(s):** `uv`, `papertrail-mcp`, `PAPERTRAIL_URL`, `name`, `private` (+179 more)
  These have ≤1 connection - possible missing edges or undocumented components.
- **28 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `find_dates()` connect `find_dates` to `rules.py`, `extraction/service.py`, `test_timezone_suffix_does_not_eat_words`, `parser.py`, `test_temporal_properties.py`, `to_day`, `critic.py`?**
  _High betweenness centrality (0.056) - this node is a cross-community bridge._
- **Why does `PYBIND11_MODULE()` connect `TEST` to `TEST`?**
  _High betweenness centrality (0.054) - this node is a cross-community bridge._
- **Why does `ptcore` connect `TEST` to `retrieval/service.py`?**
  _High betweenness centrality (0.053) - this node is a cross-community bridge._
- **Are the 2 inferred relationships involving `scoped_session()` (e.g. with `run()` and `.text()`) actually correct?**
  _`scoped_session()` has 2 INFERRED edges - model-reasoned connections that need verification._
- **Are the 8 inferred relationships involving `Message` (e.g. with `compose()` and `decide()`) actually correct?**
  _`Message` has 8 INFERRED edges - model-reasoned connections that need verification._
- **Are the 17 inferred relationships involving `Obligation` (e.g. with `run()` and `_valid_ids()`) actually correct?**
  _`Obligation` has 17 INFERRED edges - model-reasoned connections that need verification._
- **What connects `uv`, `papertrail-mcp`, `PAPERTRAIL_URL` to the rest of the system?**
  _184 weakly-connected nodes found - possible documentation gaps or missing edges._