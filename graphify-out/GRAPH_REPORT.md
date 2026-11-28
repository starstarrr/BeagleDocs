# Graph Report - PaperTrail  (2026-11-27)

## Corpus Check
- 62 files · ~18,566 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 437 nodes · 725 edges · 39 communities (27 shown, 12 thin omitted)
- Extraction: 94% EXTRACTED · 6% INFERRED · 0% AMBIGUOUS · INFERRED: 47 edges (avg confidence: 0.91)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `107e10fc`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- gateway.py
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
- .complete
- Requirements: ptcore engine
- PaperTrail architecture
- Requirements: temporal engine
- Career skill map: what PaperTrail adds to the resume
- Design: ptcore engine
- CircuitBreaker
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

## God Nodes (most connected - your core abstractions)
1. `LlmGateway` - 22 edges
2. `TEST()` - 19 edges
3. `Base` - 19 edges
4. `VectorIndex` - 18 edges
5. `Bm25Index` - 17 edges
6. `AnthropicProvider` - 16 edges
7. `Message` - 16 edges
8. `AzureOpenAIProvider` - 15 edges
9. `Settings` - 14 edges
10. `ToolSpec` - 14 edges

## Surprising Connections (you probably didn't know these)
- `PYBIND11_MODULE()` --references--> `ptcore`  [EXTRACTED]
  engine/bindings/module.cpp → engine/pyproject.toml
- `TEST()` --calls--> `VectorIndex`  [INFERRED]
  engine/tests/test_retrieval.cpp → engine/include/ptcore/vector_index.hpp
- `VectorIndex::mmr()` --calls--> `similarity`  [INFERRED]
  engine/src/vector_index.cpp → engine/include/ptcore/vector_index.hpp
- `rrf()` --calls--> `top_k()`  [INFERRED]
  engine/src/fusion.cpp → engine/src/bm25.cpp
- `VectorIndex::search()` --calls--> `top_k()`  [INFERRED]
  engine/src/vector_index.cpp → engine/src/bm25.cpp

## Import Cycles
- None detected.

## Communities (39 total, 12 thin omitted)

### Community 0 - "gateway.py"
Cohesion: 0.07
Nodes (45): BaseModel, BaseSettings, model_validator, ModuleType, Protocol, get_settings(), Runtime configuration. Everything comes from environment variables prefixed…, Settings (+37 more)

### Community 1 - "TEST"
Cohesion: 0.06
Nodes (39): Bm25, CosineTopKAndTies, Bm25Index, add, b_, doc_len_, doc_terms_, k1_ (+31 more)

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
Cohesion: 0.16
Nodes (21): DeclarativeBase, AgentRun, Approval, AuditEvent, Base, Chunk, Document, Entity (+13 more)

### Community 6 - "TEST"
Cohesion: 0.10
Nodes (21): BackwardPassFloatAndCriticalPath, DetectsCyclesAndSelfLoops, PYBIND11_MODULE(), analyze(), int64_t, NodeId, pair, size_t (+13 more)

### Community 7 - "Analysis"
Cohesion: 0.12
Nodes (21): Analysis, conflicts, critical_path, cycles, latest_start, order, slack, Conflict (+13 more)

### Community 8 - "session.py"
Cohesion: 0.17
Nodes (18): async_sessionmaker, AsyncEngine, AsyncSession, Connection, _main(), Alembic environment (async). URL comes from PAPERTRAIL_DATABASE_URL., _run(), dispose() (+10 more)

### Community 9 - "test_engine_parity.py"
Cohesion: 0.23
Nodes (14): composite, DrawFn, given, PaperTrail: turn paperwork into a verified, connected plan., graphs(), SETTINGS, Property tests: the C++ engine (ptcore) must agree with the Python reference on…, test_bm25_parity() (+6 more)

### Community 10 - "errors.py"
Cohesion: 0.26
Nodes (11): Exception, AppError, BudgetExceeded, Conflict, Forbidden, NotFound, PayloadTooLarge, RateLimited (+3 more)

### Community 11 - ".complete"
Cohesion: 0.24
Nodes (7): Purpose, T, UUID, Returns (completion, degraded). Degraded means the offline policy answered…, Validated structured output, or None when no model is available (caller uses…, cost_usd(), USD per 1M tokens (input, output). Used for the cost gate; unknown models count…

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

### Community 18 - "Roadmap"
Cohesion: 0.50
Nodes (3): After the hackathon, Hackathon window (Kiroween 2026, closes **Fri Dec 4, 2:00 PM PT**), Roadmap

### Community 19 - "pull_request_template.md"
Cohesion: 0.50
Nodes (3): How it was tested, Risk, What and why

### Community 20 - "Tech steering"
Cohesion: 0.50
Nodes (3): Rules, Stack, Tech steering

## Knowledge Gaps
- **73 isolated node(s):** `add`, `remove`, `search`, `k1_`, `b_` (+68 more)
  These have ≤1 connection - possible missing edges or undocumented components.
- **12 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `tokenize()` connect `engine_py/__init__.py` to `gateway.py`?**
  _High betweenness centrality (0.241) - this node is a cross-community bridge._
- **Why does `hash_embed()` connect `gateway.py` to `engine_py/__init__.py`?**
  _High betweenness centrality (0.236) - this node is a cross-community bridge._
- **Why does `TEST()` connect `TEST` to `VectorIndex`?**
  _High betweenness centrality (0.097) - this node is a cross-community bridge._
- **Are the 9 inferred relationships involving `LlmGateway` (e.g. with `Settings` and `BudgetExceeded`) actually correct?**
  _`LlmGateway` has 9 INFERRED edges - model-reasoned connections that need verification._
- **Are the 6 inferred relationships involving `TEST()` (e.g. with `Bm25Index` and `VectorIndex`) actually correct?**
  _`TEST()` has 6 INFERRED edges - model-reasoned connections that need verification._
- **What connects `add`, `remove`, `search` to the rest of the system?**
  _73 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `gateway.py` be split into smaller, more focused modules?**
  _Cohesion score 0.06596491228070175 - nodes in this community are weakly interconnected._