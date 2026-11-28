# Graph Report - PaperTrail  (2026-11-28)

## Corpus Check
- 172 files · ~64,384 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 1397 nodes · 3204 edges · 109 communities (80 shown, 29 thin omitted)
- Extraction: 94% EXTRACTED · 6% INFERRED · 0% AMBIGUOUS · INFERRED: 199 edges (avg confidence: 0.93)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `aeadd587`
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
- build_digest
- test_engine_parity.py
- errors.py
- LlmGateway
- Requirements: ptcore engine
- PaperTrail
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
- workspaces.py
- Settings
- obligations.py
- find_dates
- parser.py
- tools.py
- pipeline.py
- App.tsx
- models.py
- test_temporal_properties.py
- auth.py
- Bm25Index
- to_day
- gateway.py
- test_trust.py
- get_settings
- offline_policy.py
- demo/__init__.py
- AzureOpenAIProvider
- critic.py
- api.ts
- devDependencies
- LocalBlobStore
- UpstreamError
- Global Leaders Scholarship 2027 — Application Guide
- mcp_server.py
- dependencies
- CPSC 310 — Introduction to Software Engineering (Winter Term 2)
- Documents.tsx
- rules.py
- package.json
- types.ts
- loop.py
- papertrail/__init__.py
- tokenize
- Graph.tsx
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

## God Nodes (most connected - your core abstractions)
1. `find_dates()` - 60 edges
2. `scoped_session()` - 40 edges
3. `build_digest()` - 38 edges
4. `_plan()` - 31 edges
5. `Message` - 30 edges
6. `global_session()` - 29 edges
7. `Obligation` - 28 edges
8. `get_settings()` - 26 edges
9. `LlmGateway` - 26 edges
10. `Document` - 25 edges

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

## Communities (109 total, 29 thin omitted)

### Community 0 - "Message"
Cohesion: 0.17
Nodes (18): AnthropicProvider, Any, Purpose, T, Claude provider (official Anthropic SDK). Notes for the current models (see…, Azure OpenAI provider (openai SDK). Supports API keys or keyless Entra ID auth…, Message, Any (+10 more)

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

### Community 5 - "extraction/service.py"
Cohesion: 0.21
Nodes (17): Entity, EntityMention, ObligationEdge, ExtractionStats, persist_extraction(), AsyncSession, date, UUID (+9 more)

### Community 6 - "TEST"
Cohesion: 0.12
Nodes (18): BackwardPassFloatAndCriticalPath, DetectsCyclesAndSelfLoops, analyze(), int64_t, NodeId, Obligation, pair, size_t (+10 more)

### Community 7 - "Analysis"
Cohesion: 0.12
Nodes (21): Analysis, conflicts, critical_path, cycles, latest_start, order, slack, Conflict (+13 more)

### Community 8 - "build_digest"
Cohesion: 0.06
Nodes (65): Plan, SearchStrategy, Daily digest: summarise a Plan into overdue / start-today / due-this-week /…, build_digest(), _bullet(), Digest, DigestItem, _fmt_date() (+57 more)

### Community 9 - "test_engine_parity.py"
Cohesion: 0.27
Nodes (13): composite, DrawFn, graphs(), given, SETTINGS, Property tests: the C++ engine (ptcore) must agree with the Python reference on…, test_bm25_parity(), test_graph_invariants() (+5 more)

### Community 10 - "errors.py"
Cohesion: 0.20
Nodes (8): Exception, AppError, RateLimited, Typed application errors mapped to HTTP responses with stable error codes., UnsupportedMedia, RateLimiter, In-process sliding-window rate limiter (per key). Single-instance by design;…, Detect file type from content (magic bytes), never from the client-supplied…

### Community 11 - "LlmGateway"
Cohesion: 0.21
Nodes (9): BudgetExceeded, LlmGateway, Purpose, T, UUID, Returns (completion, degraded). Degraded means the offline policy answered…, Validated structured output, or None when no model is available (caller uses…, Embeds with the configured embedder. Never silently mixes vector spaces: if a… (+1 more)

### Community 12 - "Requirements: ptcore engine"
Cohesion: 0.22
Nodes (8): Introduction, Requirement 1: Lexical index (BM25), Requirement 2: Vector index, Requirement 3: Fusion and diversity, Requirement 4: Near-duplicate detection, Requirement 5: Obligation dependency graph, Requirement 6: Bindings and parity, Requirements: ptcore engine

### Community 13 - "PaperTrail"
Cohesion: 0.05
Nodes (33): Agent design, Core engine modules (domain-agnostic), Data model (PostgreSQL), Deployment, PaperTrail architecture, Product decisions, System overview, Engine benchmarks (+25 more)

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
Cohesion: 0.15
Nodes (22): KIND_LABEL, KindTag(), RiskBadge(), Spinner(), patch(), bytes(), daysBetween(), fmtDate() (+14 more)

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

### Community 34 - "workspaces.py"
Cohesion: 0.19
Nodes (26): DocumentDetail, DocumentDetail, DocumentOut, FactOut, WorkspaceOut, add_fact(), create_workspace(), delete_document() (+18 more)

### Community 37 - "Settings"
Cohesion: 0.18
Nodes (5): BaseSettings, model_validator, Settings, AzureBlobStore, Uses DefaultAzureCredential (managed identity in Container Apps); no connection…

### Community 39 - "obligations.py"
Cohesion: 0.07
Nodes (75): Approval, patch, _approval_out(), ask(), decide(), _execute(), list_approvals(), AsyncSession (+67 more)

### Community 40 - "find_dates"
Cohesion: 0.09
Nodes (42): find_dates(), Find all date expressions in *text* relative to *anchor*. Patterns are matched…, Unit tests for papertrail.temporal. Covers every concrete example from…, test_1_march_2027(), test_5_business_days(), test_bare_year_not_matched(), test_case_insensitive(), test_december_4_time_suffix() (+34 more)

### Community 41 - "parser.py"
Cohesion: 0.16
Nodes (37): Match, _add_business_days(), _add_months(), _apply_offset(), DateMention, _next_weekday(), _parse_month(), _parse_number() (+29 more)

### Community 42 - "tools.py"
Cohesion: 0.14
Nodes (31): _clip(), _conflicts(), _facts(), _fmt_item(), _list(), next_week(), _obj(), _plan() (+23 more)

### Community 43 - "pipeline.py"
Cohesion: 0.21
Nodes (20): Chunk, clean(), _docx(), _email(), _html(), parse(), ParsedDocument, ParseError (+12 more)

### Community 44 - "App.tsx"
Cohesion: 0.16
Nodes (19): App(), Home(), RequireAuth(), Layout(), NAV, ThemeToggle(), AuthProvider(), AuthState (+11 more)

### Community 45 - "models.py"
Cohesion: 0.12
Nodes (24): DeclarativeBase, AgentRun, AuditEvent, Base, Job, LlmUsage, Membership, MemoryFact (+16 more)

### Community 46 - "test_temporal_properties.py"
Cohesion: 0.17
Nodes (20): date, given, settings, Hypothesis property tests for papertrail.temporal. Properties from requirements…, %B %d, %Y format: found with the right value and span., %Y-%m-%d format: found with the right value and span., %d %B %Y format: found with the right value and span., Every returned mention satisfies text[m.start:m.end] == m.text. (+12 more)

### Community 47 - "auth.py"
Cohesion: 0.08
Nodes (55): async_sessionmaker, AsyncEngine, Cookie, Depends, Header, Request, client_ip(), create_user_with_workspace() (+47 more)

### Community 48 - "Bm25Index"
Cohesion: 0.11
Nodes (18): Bm25, Bm25Index, add, b_, doc_len_, doc_terms_, k1_, postings_ (+10 more)

### Community 49 - "to_day"
Cohesion: 0.19
Nodes (12): Temporal engine public API. Re-exports :class:`DateMention`,…, from_day(), Return the number of days since 1970-01-01 (epoch day). Args: d: Any…, Inverse of :func:`to_day`. Args: n: Integer day offset from 1970-01-01.…, to_day(), to_day(from_day(n)) == n for every integer., test_roundtrip_from_day(), test_from_day_epoch() (+4 more)

### Community 50 - "gateway.py"
Cohesion: 0.13
Nodes (16): build_gateway(), The only entry point for model calls: budget gate, circuit breaker, timeout,…, cost_usd(), USD per 1M tokens (input, output). Used for the cost gate; unknown models count…, _bucket(), hash_embed(), OfflineProvider, Purpose (+8 more)

### Community 51 - "test_trust.py"
Cohesion: 0.13
Nodes (13): EvidenceIndex, normalize(), _normalize_with_map(), Evidence contract: an extracted claim is kept only if its quote occurs in the…, Normalizes a document once; then locates many quotes in it., chunk_pages(), ChunkSpan, Page-aware chunking with character offsets into the full document text (for… (+5 more)

### Community 52 - "get_settings"
Cohesion: 0.09
Nodes (31): Connection, FastAPI, fixture, JSONResponse, LogRecord, get_settings(), Runtime configuration. Everything comes from environment variables prefixed…, _main() (+23 more)

### Community 53 - "offline_policy.py"
Cohesion: 0.31
Nodes (10): _bulletize(), compose(), decide(), draft_email(), _first_sentence_with(), _last_user(), _pretty_date(), Rule-based policy used by the offline provider. Same tools, same loop as a real… (+2 more)

### Community 54 - "demo/__init__.py"
Cohesion: 0.12
Nodes (18): main(), _match(), Any, PaperTrail eval harness: runs the real pipeline on the golden semester and…, run(), BlobStore, get_store(), Protocol (+10 more)

### Community 55 - "AzureOpenAIProvider"
Cohesion: 0.39
Nodes (4): AzureOpenAIProvider, Any, Purpose, T

### Community 56 - "critic.py"
Cohesion: 0.31
Nodes (5): check(), _norm_money(), Answer verification. Cheap deterministic checks first; a model rewrite only…, Verdict, TestCritic

### Community 57 - "api.ts"
Cohesion: 0.14
Nodes (15): AgentPanel(), ask(), ApprovalCard(), TOOL_LABEL, Turn, inline(), Markdown(), ApiError (+7 more)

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

### Community 65 - "Documents.tsx"
Cohesion: 0.19
Nodes (16): api(), del(), post(), upload(), useFacts(), useMeta(), useWorkspaceId(), DocumentDetail (+8 more)

### Community 66 - "rules.py"
Cohesion: 0.11
Nodes (26): parametrize, _duration(), _emit(), extract(), _kind(), date, Deterministic extractor: the offline path and the fallback when no model is…, Short action title: start at the action verb, drop the date phrase (shown… (+18 more)

### Community 67 - "package.json"
Cohesion: 0.17
Nodes (11): name, private, scripts, build, dev, lint, preview, test (+3 more)

### Community 75 - "types.ts"
Cohesion: 0.23
Nodes (10): Approval, Conflict, DigestItem, Fact, Highlight, Meta, Plan, Workspace (+2 more)

### Community 76 - "loop.py"
Cohesion: 0.24
Nodes (10): _event(), Any, date, UUID, The agent loop: plan → call tools → observe → answer → verify. Streams events…, run_agent(), get_gateway(), get_pack() (+2 more)

### Community 77 - "papertrail/__init__.py"
Cohesion: 0.20
Nodes (8): PYBIND11_MODULE(), main(), Any, Benchmark: ptcore (C++) vs the pure-Python reference vs NumPy, on synthetic…, timeit(), m, ptcore, PaperTrail: turn paperwork into a verified, connected plan.

### Community 78 - "tokenize"
Cohesion: 0.33
Nodes (9): append_utf8(), size_t, string, string_view, vector, decode(), is_cjk(), is_separator() (+1 more)

### Community 79 - "Graph.tsx"
Cohesion: 0.22
Nodes (7): Empty(), PageHeader(), GraphEdge, GraphNode, COLOR, L, N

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

## Knowledge Gaps
- **196 isolated node(s):** `uv`, `papertrail-mcp`, `PAPERTRAIL_URL`, `name`, `private` (+191 more)
  These have ≤1 connection - possible missing edges or undocumented components.
- **29 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `PYBIND11_MODULE()` connect `papertrail/__init__.py` to `TEST`?**
  _High betweenness centrality (0.044) - this node is a cross-community bridge._
- **Why does `find_dates()` connect `find_dates` to `rules.py`, `extraction/service.py`, `test_timezone_suffix_does_not_eat_words`, `parser.py`, `test_temporal_properties.py`, `to_day`, `critic.py`?**
  _High betweenness centrality (0.042) - this node is a cross-community bridge._
- **Are the 2 inferred relationships involving `scoped_session()` (e.g. with `run()` and `.text()`) actually correct?**
  _`scoped_session()` has 2 INFERRED edges - model-reasoned connections that need verification._
- **Are the 8 inferred relationships involving `Message` (e.g. with `compose()` and `decide()`) actually correct?**
  _`Message` has 8 INFERRED edges - model-reasoned connections that need verification._
- **What connects `uv`, `papertrail-mcp`, `PAPERTRAIL_URL` to the rest of the system?**
  _196 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `TEST` be split into smaller, more focused modules?**
  _Cohesion score 0.1225296442687747 - nodes in this community are weakly interconnected._
- **Should `engine_py/__init__.py` be split into smaller, more focused modules?**
  _Cohesion score 0.07676767676767676 - nodes in this community are weakly interconnected._