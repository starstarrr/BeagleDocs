---
inclusion: always
---

# Tech steering

## Stack
- Backend: Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2 (async, asyncpg), Alembic, uv workspace.
- Engine: C++20 library `ptcore` (CMake, pybind11, GoogleTest). Every engine function has a pure-Python
  reference in `papertrail/engine_py/` with the same signature; property tests assert they agree.
- Frontend: React 19 + Vite + TypeScript (strict) + Tailwind + TanStack Query.
- Data: PostgreSQL 16 + pgvector; row-level security on tenant tables.
- Cloud: Azure Container Apps, Blob Storage, Key Vault, Application Insights, Azure OpenAI; Terraform in
  `infra/terraform`. Render is the fallback host.

## Rules
- Type everything (mypy strict for `papertrail`, `tsc --strict` for web). No `Any` in public signatures.
- LLM calls go only through `papertrail.llm.gateway` (budget, timeout, retry, circuit breaker, usage log).
  Never call a provider SDK directly from feature code.
- LLM structured output must be validated with a Pydantic model; invalid output is a handled error, not a crash.
- Every DB query on tenant data takes `workspace_id`; use `papertrail.db.scoped_session(workspace_id)`.
- Tests: pytest + Hypothesis (property tests for engine/graph/temporal), vitest for web, GoogleTest for C++.
  New behaviour ships with tests. CI must pass with the `offline` LLM provider and no network keys.
- Performance: endpoints p95 < 300 ms excluding LLM; ingestion runs in the worker, never in the request.
- Logs are structured JSON; never log document text, prompts, tokens or secrets.
