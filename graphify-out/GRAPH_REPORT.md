# Graph Report - PaperTrail  (2026-11-27)

## Corpus Check
- 112 files · ~38,650 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 935 nodes · 2233 edges · 75 communities (59 shown, 16 thin omitted)
- Extraction: 92% EXTRACTED · 8% INFERRED · 0% AMBIGUOUS · INFERRED: 169 edges (avg confidence: 0.94)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `494c93c7`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- UpstreamError
- TEST
- engine_py/__init__.py
- VectorIndex
- tokenize
- models.py
- TEST
- Analysis
- session.py
- test_engine_parity.py
- errors.py
- LlmGateway
- Requirements: ptcore engine
- PaperTrail architecture
- Requirements: temporal engine
- Career skill map: what PaperTrail adds to the resume
- Design: ptcore engine
- Provider
- Roadmap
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
- README.md
- papertrail
- papertrail-workspace
- get_settings
- workspaces.py
- find_dates
- parser.py
- tools.py
- pipeline.py
- loop.py
- test_end_to_end.py
- test_temporal_properties.py
- global_session
- Bm25Index
- auth.py
- gateway.py
- deps.py
- worker.py
- Message
- to_day
- Settings
- AnthropicProvider
- analyze
- vector
- LocalBlobStore
- critic.py
- Global Leaders Scholarship 2027 — Application Guide
- engine.py
- me
- CPSC 310 — Introduction to Software Engineering (Winter Term 2)
- .structured
- test_deadline_strength
- test_timezone_suffix_does_not_eat_words

## God Nodes (most connected - your core abstractions)
1. `find_dates()` - 60 edges
2. `scoped_session()` - 37 edges
3. `global_session()` - 29 edges
4. `Obligation` - 27 edges
5. `get_settings()` - 26 edges
6. `Document` - 24 edges
7. `ingest_document()` - 23 edges
8. `LlmGateway` - 22 edges
9. `Message` - 22 edges
10. `build_plan()` - 21 edges

## Surprising Connections (you probably didn't know these)
- `Tool` --uses--> `ToolSpec`  [INFERRED]
  services/api/papertrail/agent/tools.py → services/api/papertrail/llm/types.py
- `PYBIND11_MODULE()` --calls--> `analyze()`  [INFERRED]
  engine/bindings/module.cpp → engine/src/graph.cpp
- `PYBIND11_MODULE()` --references--> `ptcore`  [EXTRACTED]
  engine/bindings/module.cpp → engine/pyproject.toml
- `TEST()` --calls--> `Bm25Index`  [INFERRED]
  engine/tests/test_retrieval.cpp → engine/include/ptcore/bm25.hpp
- `TEST()` --calls--> `VectorIndex`  [INFERRED]
  engine/tests/test_retrieval.cpp → engine/include/ptcore/vector_index.hpp

## Import Cycles
- None detected.

## Communities (75 total, 16 thin omitted)

### Community 0 - "UpstreamError"
Cohesion: 0.19
Nodes (12): UpstreamError, Claude provider (official Anthropic SDK). Notes for the current models (see…, AzureOpenAIProvider, Any, Purpose, T, Azure OpenAI provider (openai SDK). Supports API keys or keyless Entra ID auth…, Any (+4 more)

### Community 1 - "TEST"
Cohesion: 0.12
Nodes (21): CosineTopKAndTies, DocId, Scored, string_view, uint64_t, vector, fnv1a64(), hamming() (+13 more)

### Community 2 - "engine_py/__init__.py"
Cohesion: 0.09
Nodes (22): array, NodeSpec, analyze(), Any, Obligation dependency analysis matching engine/src/graph.cpp., _tarjan(), Pure-Python reference implementation of the ptcore C++ engine. Same signatures…, Bm25Index (+14 more)

### Community 3 - "VectorIndex"
Cohesion: 0.10
Nodes (27): DocId, size_t, unordered_map, vector, VectorIndex, add, data_, dot_row (+19 more)

### Community 4 - "tokenize"
Cohesion: 0.11
Nodes (25): CjkIsOneTokenPerCodePoint, EmptyInput, Bm25Index::add(), Bm25Index::remove(), Bm25Index::search(), DocId, Scored, size_t (+17 more)

### Community 5 - "models.py"
Cohesion: 0.07
Nodes (52): DeclarativeBase, get_graph(), Context graph: documents, obligations, entities and how they connect., AgentRun, AuditEvent, Base, Chunk, Entity (+44 more)

### Community 6 - "TEST"
Cohesion: 0.14
Nodes (13): BackwardPassFloatAndCriticalPath, DetectsCyclesAndSelfLoops, PYBIND11_MODULE(), TEST(), Graph, InfeasibleWhenPrerequisiteWorkDoesNotFit, LongChainDoesNotOverflowStack, m (+5 more)

### Community 7 - "Analysis"
Cohesion: 0.12
Nodes (21): Analysis, conflicts, critical_path, cycles, latest_start, order, slack, Conflict (+13 more)

### Community 8 - "session.py"
Cohesion: 0.19
Nodes (14): async_sessionmaker, AsyncEngine, Connection, _main(), Alembic environment (async). URL comes from PAPERTRAIL_DATABASE_URL., _run(), dispose(), get_engine() (+6 more)

### Community 9 - "test_engine_parity.py"
Cohesion: 0.23
Nodes (14): composite, DrawFn, PaperTrail: turn paperwork into a verified, connected plan., graphs(), given, SETTINGS, Property tests: the C++ engine (ptcore) must agree with the Python reference on…, test_bm25_parity() (+6 more)

### Community 10 - "errors.py"
Cohesion: 0.22
Nodes (8): Exception, AppError, BudgetExceeded, PayloadTooLarge, RateLimited, Typed application errors mapped to HTTP responses with stable error codes., RateLimiter, In-process sliding-window rate limiter (per key). Single-instance by design;…

### Community 11 - "LlmGateway"
Cohesion: 0.20
Nodes (9): LlmGateway, Purpose, T, UUID, Returns (completion, degraded). Degraded means the offline policy answered…, Validated structured output, or None when no model is available (caller uses…, Embeds with the configured embedder. Never silently mixes vector spaces: if a…, Vectors from different embedders are not comparable; stored with each chunk set. (+1 more)

### Community 12 - "Requirements: ptcore engine"
Cohesion: 0.22
Nodes (8): Introduction, Requirement 1: Lexical index (BM25), Requirement 2: Vector index, Requirement 3: Fusion and diversity, Requirement 4: Near-duplicate detection, Requirement 5: Obligation dependency graph, Requirement 6: Bindings and parity, Requirements: ptcore engine

### Community 13 - "PaperTrail architecture"
Cohesion: 0.25
Nodes (7): Agent design, Core engine modules (domain-agnostic), Data model (PostgreSQL), Deployment, PaperTrail architecture, Product decisions, System overview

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
Cohesion: 0.17
Nodes (6): CircuitBreaker, Opens after `threshold` consecutive failures; half-opens after `cooldown`…, Provider, Protocol, Purpose, T

### Community 18 - "Roadmap"
Cohesion: 0.50
Nodes (3): After the hackathon, Hackathon window (Kiroween 2026, closes **Fri Dec 4, 2:00 PM PT**), Roadmap

### Community 19 - "pull_request_template.md"
Cohesion: 0.50
Nodes (3): How it was tested, Risk, What and why

### Community 20 - "Tech steering"
Cohesion: 0.50
Nodes (3): Rules, Stack, Tech steering

### Community 34 - "get_settings"
Cohesion: 0.18
Nodes (15): FastAPI, fixture, JSONResponse, get_settings(), create_app(), _error(), lifespan(), FastAPI application: API under /api, the built web app served from / (same… (+7 more)

### Community 39 - "workspaces.py"
Cohesion: 0.05
Nodes (96): patch, _approval_out(), ask(), decide(), _execute(), list_approvals(), AsyncSession, get (+88 more)

### Community 40 - "find_dates"
Cohesion: 0.09
Nodes (42): find_dates(), Find all date expressions in *text* relative to *anchor*. Patterns are matched…, Unit tests for papertrail.temporal. Covers every concrete example from…, test_1_march_2027(), test_5_business_days(), test_bare_year_not_matched(), test_case_insensitive(), test_december_4_time_suffix() (+34 more)

### Community 41 - "parser.py"
Cohesion: 0.16
Nodes (37): Match, _add_business_days(), _add_months(), _apply_offset(), DateMention, _next_weekday(), _parse_month(), _parse_number() (+29 more)

### Community 42 - "tools.py"
Cohesion: 0.15
Nodes (33): _clip(), _conflicts(), _facts(), _fmt_item(), _list(), next_week(), _obj(), _plan() (+25 more)

### Community 43 - "pipeline.py"
Cohesion: 0.15
Nodes (23): chunk_pages(), ChunkSpan, Page-aware chunking with character offsets into the full document text (for…, Greedy sentence packing per page; chunks never cross pages so citations name…, clean(), _docx(), _email(), _html() (+15 more)

### Community 44 - "loop.py"
Cohesion: 0.13
Nodes (18): _event(), Any, date, UUID, The agent loop: plan → call tools → observe → answer → verify. Streams events…, run_agent(), get_gateway(), get_pack() (+10 more)

### Community 45 - "test_end_to_end.py"
Cohesion: 0.16
Nodes (23): Job, Postgres-backed work queue (claimed with FOR UPDATE SKIP LOCKED)., claim(), complete(), enqueue(), fail(), Any, AsyncSession (+15 more)

### Community 46 - "test_temporal_properties.py"
Cohesion: 0.17
Nodes (20): date, given, settings, Hypothesis property tests for papertrail.temporal. Properties from requirements…, %B %d, %Y format: found with the right value and span., %Y-%m-%d format: found with the right value and span., %d %B %Y format: found with the right value and span., Every returned mention satisfies text[m.start:m.end] == m.text. (+12 more)

### Community 47 - "global_session"
Cohesion: 0.24
Nodes (19): Request, client_ip(), create_user_with_workspace(), demo(), _issue(), login(), logout(), post (+11 more)

### Community 48 - "Bm25Index"
Cohesion: 0.13
Nodes (14): Bm25Index, add, b_, doc_len_, doc_terms_, k1_, postings_, remove (+6 more)

### Community 49 - "auth.py"
Cohesion: 0.23
Nodes (12): UUID, Authentication: register, login, refresh (rotating, reuse-detecting), logout,…, Unauthorized, create_access_token(), decode_access_token(), hash_password(), hash_token(), new_refresh_token() (+4 more)

### Community 50 - "gateway.py"
Cohesion: 0.22
Nodes (10): Runtime configuration. Everything comes from environment variables prefixed…, build_gateway(), The only entry point for model calls: budget gate, circuit breaker, timeout,…, cost_usd(), USD per 1M tokens (input, output). Used for the cost gate; unknown models count…, _bucket(), hash_embed(), OfflineProvider (+2 more)

### Community 51 - "deps.py"
Cohesion: 0.23
Nodes (12): Cookie, Depends, Header, current_user(), CurrentUser, Path, UUID, Request dependencies: authenticated user and authorized workspace (decided… (+4 more)

### Community 52 - "worker.py"
Cohesion: 0.23
Nodes (9): LogRecord, User, JsonFormatter, Structured JSON logs with request ids; OpenTelemetry → Azure Application…, setup(), cleanup_demo_accounts(), main(), main_async() (+1 more)

### Community 53 - "Message"
Cohesion: 0.32
Nodes (9): _bulletize(), compose(), decide(), _first_sentence_with(), _last_user(), Rule-based policy used by the offline provider. Same tools, same loop as a real…, Message, Provider-neutral LLM types shared by the gateway, the providers and the agent… (+1 more)

### Community 54 - "to_day"
Cohesion: 0.19
Nodes (12): Temporal engine public API. Re-exports :class:`DateMention`,…, from_day(), Return the number of days since 1970-01-01 (epoch day). Args: d: Any…, Inverse of :func:`to_day`. Args: n: Integer day offset from 1970-01-01.…, to_day(), to_day(from_day(n)) == n for every integer., test_roundtrip_from_day(), test_from_day_epoch() (+4 more)

### Community 55 - "Settings"
Cohesion: 0.18
Nodes (5): BaseSettings, model_validator, Settings, AzureBlobStore, Uses DefaultAzureCredential (managed identity in Container Apps); no connection…

### Community 56 - "AnthropicProvider"
Cohesion: 0.40
Nodes (4): AnthropicProvider, Any, Purpose, T

### Community 57 - "analyze"
Cohesion: 0.28
Nodes (8): analyze(), int64_t, NodeId, Obligation, pair, size_t, vector, tarjan()

### Community 58 - "vector"
Cohesion: 0.36
Nodes (4): Bm25, string, unordered_map, vector

### Community 60 - "critic.py"
Cohesion: 0.47
Nodes (4): check(), _norm_money(), Answer verification. Cheap deterministic checks first; a model rewrite only…, Verdict

### Community 61 - "Global Leaders Scholarship 2027 — Application Guide"
Cohesion: 0.40
Nodes (4): After you apply, Eligibility, Global Leaders Scholarship 2027 — Application Guide, How to apply

### Community 62 - "engine.py"
Cohesion: 0.50
Nodes (3): ModuleType, _load(), Engine facade: the compiled C++ core when available, else the pure-Python…

### Community 63 - "me"
Cohesion: 0.67
Nodes (3): me(), get, UserDep

## Knowledge Gaps
- **77 isolated node(s):** `add`, `remove`, `search`, `k1_`, `b_` (+72 more)
  These have ≤1 connection - possible missing edges or undocumented components.
- **16 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `find_dates()` connect `find_dates` to `test_timezone_suffix_does_not_eat_words`, `models.py`, `parser.py`, `test_temporal_properties.py`, `to_day`, `critic.py`?**
  _High betweenness centrality (0.106) - this node is a cross-community bridge._
- **Why does `tokenize()` connect `engine_py/__init__.py` to `gateway.py`?**
  _High betweenness centrality (0.057) - this node is a cross-community bridge._
- **Why does `hash_embed()` connect `gateway.py` to `engine_py/__init__.py`, `LlmGateway`?**
  _High betweenness centrality (0.056) - this node is a cross-community bridge._
- **Are the 16 inferred relationships involving `Obligation` (e.g. with `_valid_ids()` and `_execute()`) actually correct?**
  _`Obligation` has 16 INFERRED edges - model-reasoned connections that need verification._
- **What connects `add`, `remove`, `search` to the rest of the system?**
  _77 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `TEST` be split into smaller, more focused modules?**
  _Cohesion score 0.1225296442687747 - nodes in this community are weakly interconnected._
- **Should `engine_py/__init__.py` be split into smaller, more focused modules?**
  _Cohesion score 0.08780487804878048 - nodes in this community are weakly interconnected._