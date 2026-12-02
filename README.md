# BeagleDocs

_Formerly PaperTrail; the repository, the Python package and the demo URL keep the old name._

![The BeagleDocs beagle sorting a messy pile of papers into a neat stack](docs/brand/banner-2x1.jpg)

**Don't get haunted by a deadline buried in your paperwork.**

BeagleDocs reads the documents that run your life (scholarship guides, offer letters, study permits, bills,
syllabi, emails), finds every deadline and requirement with the exact sentence it came from, connects them across
documents into one dependency graph, and warns you before a deadline becomes impossible. An agent plans your next
steps, drafts emails and prepares calendar entries, and anything that leaves BeagleDocs waits for your approval.

> Built for **Kiroween 2026** (category: Frankenstein). Live demo: [papertrail-api…azurecontainerapps.io](https://papertrail-api.salmonground-18bdcebb.canadacentral.azurecontainerapps.io) (first load can take ~30 s while it wakes up) · Video: [2:42 demo on YouTube](https://www.youtube.com/watch?v=dKqIWxdz27U)

![BeagleDocs landing page](docs/img/landing.jpg)

![BeagleDocs Today view](docs/img/dashboard.jpg)

## Why it's different

| | Typical "chat with your PDFs" | BeagleDocs |
| --- | --- | --- |
| Output | Free-text answers | Structured obligations: kind, due date, effort, amount, **verified quote + offsets** |
| Scope | One document at a time | **Cross-document context**: a professor's email and a scholarship guide are linked by the program they share |
| Reasoning | Model guesses | **Critical-path analysis** (C++): latest start dates, total float, impossible chains, overloaded weeks |
| Trust | "The model said so" | Evidence contract: no quote match → not stored. Critic checks every citation, date and amount |
| Actions | None, or fully autonomous | Agent prepares; **you approve** (mailto draft, .ics export, status change) |
| Outages | Feature stops | Deterministic offline mode: same tools, same UI |
| Intake | Upload one file at a time | Uploads plus **read-only Gmail import** (emails and their PDF/Word attachments); deadlines flow back out as a **live calendar subscription** |

**The demo moment:** the scholarship is due in 16 days. That looks fine, until BeagleDocs links it to a separate
email where the referee says she needs three weeks. The chain *send CV → 3-week letter → submit application* is
**10 days short**, and you learn that today.

## Architecture

```mermaid
flowchart LR
  UI[React + Vite UI<br/>light / dark themes] -->|same origin /api| API[FastAPI<br/>auth · workspaces · SSE agent]
  API --> Q[(Postgres job queue<br/>SKIP LOCKED)]
  Q --> W[Worker<br/>parse → chunk → embed → extract → verify → link]
  API --> DB[(PostgreSQL + pgvector<br/>row-level security)]
  W --> DB
  API --> GW[LLM gateway<br/>budget · breaker · fallback]
  W --> GW
  GW --> AOAI[Azure OpenAI<br/>managed identity] & CL[Claude] & OFF[Offline policy]
  API --> CPP[[ptcore C++20<br/>BM25 · vectors · RRF · MMR · SimHash · CPM]]
  W --> BLOB[(Azure Blob)]
  MCP[MCP server] --> API
```

| Layer | Tech |
| --- | --- |
| Engine | **C++20** `ptcore` with **pybind11**: BM25, cosine top-k, Reciprocal Rank Fusion, MMR, SimHash, iterative Tarjan SCC, critical-path method. GoogleTest under ASan/UBSan; a pure-Python reference with **Hypothesis** parity tests |
| Backend | **Python 3.12, FastAPI**, Pydantic v2, SQLAlchemy 2 (async), Alembic, Postgres job queue, OCR via **Azure AI Document Intelligence** |
| AI | Provider-neutral gateway (**Azure OpenAI**, **Claude**, offline), strict JSON-schema outputs, tool-calling agent with critic, hybrid RAG, evidence contract, eval harness |
| Data | **PostgreSQL + pgvector** (Azure Database for PostgreSQL), **row-level security** per workspace |
| Frontend | **React 19, TypeScript (strict), Vite, Tailwind v4**, TanStack Query, d3-force; design system in [DESIGN.md](docs/DESIGN.md) (Geist, putty and teal, light and dark) |
| Observability | Prometheus metrics, OpenTelemetry traces → Application Insights, JSON logs with request ids |
| Cloud | **Azure Container Apps** (KEDA, scale to zero), Key Vault, Blob Storage, Application Insights (OpenTelemetry), **Terraform**; Render fallback |
| Collaboration | Workspaces per pack (Student / Personal / Business), sharing with owner / editor / viewer roles, data export and account deletion |
| Delivery | GitHub Actions: lint, mypy strict, tests, sanitizers, clang-tidy, CodeQL, gitleaks, pip/npm audit, Trivy, SBOM + provenance, **OIDC** deploy with manual approval |
| Kiro | Steering, 3 specs, 2 custom agents, 6 hooks, MCP server ([how](docs/KIRO_USAGE.md)) |

## Quality numbers (measured, reproducible)

From `make eval` (`evals/reports/latest.md`, offline provider) and `make bench` (`docs/benchmarks.md`):

| What | Result |
| --- | --- |
| Hybrid retrieval Recall@3 (15 queries) | **0.933** vs 0.867 BM25-only and 0.867 vector-only |
| Evidence validity (stored quotes that match the source at their offsets) | **1.0** |
| Extraction F1, held-out documents (offline rule extractor, never tuned on them) | **0.875** (P 0.875, R 0.875; was 0.778 before a general rule change, see PROGRESS) |
| Extraction F1, demo documents (used during development, so a regression check only) | 1.0 |
| Personal and Business packs (bills, auto-renewals, leases, contracts with notice periods, filings; development sets) | F1 1.0 / 1.0, dates 1.0 (notice periods counted back from the stated date), Business conflict found |
| Cross-document conflict detection on the demo semester | found |
| Document prompt-injection eval (no actions proposed, nothing sent) | resisted |
| C++ vs pure-Python engine | 5–9x faster BM25, 4x graph analysis; NumPy beats it on vector search (see the doc for why) |
| Same evals on Cloudflare Workers AI (`gpt-oss-120b`, two runs, `evals/reports/cloudflare.md`) | extraction F1 1.0 / 0.97, conflict found, agent answers 3/4 and 4/4, injection resisted; ~80 s to ingest 7 docs, 3.5-11 s per question |
| Tests | 188 Python (unit, property, integration with RLS as a non-superuser), 22 C++, web unit tests |

## Run it locally

Requirements: Python 3.12 via [uv](https://docs.astral.sh/uv/), Node 22, CMake + a C++20 compiler. No Docker
needed: Postgres + pgvector run embedded via `pgserver`.

```bash
make setup          # uv sync (builds the C++ extension) + npm ci
make api            # http://localhost:8000  (offline AI by default)
make web            # http://localhost:5173  → "Try the live demo"
make check          # everything CI runs
make engine-test    # C++ tests with AddressSanitizer + UBSan
make eval           # eval report → evals/reports/latest.md
```

Use a real model with `PAPERTRAIL_LLM_PROVIDER=azure_openai` (plus `PAPERTRAIL_AZURE_OPENAI_ENDPOINT`; keyless
with `az login`) or `PAPERTRAIL_LLM_PROVIDER=anthropic` (plus `PAPERTRAIL_ANTHROPIC_API_KEY`).

Connect Kiro or Claude Desktop through MCP: `uv run --directory services/api papertrail-mcp --demo`
(tools: `whats_next`, `conflicts`, `search_documents`, `ask_agent`).

## Deploy

- **Azure:** `infra/terraform` creates the resource group, Container Apps (API + worker), Key Vault, Blob Storage,
  Azure OpenAI with keyless access, App Insights and a GitHub OIDC deploy identity. `deploy-azure.yml` rolls out a
  released image after a reviewer approves the `production` environment.
- **Render:** `render.yaml` blueprint (one service, embedded worker).
- Database: any Postgres 16 with pgvector. Production runs on Azure Database for PostgreSQL Flexible Server (B1ms,
  Canada Central, next to the Container Apps); allow the extension with `azure.extensions=VECTOR`.

## Repository map

```
engine/          C++ ptcore + pybind11 bindings + GoogleTest
services/api/    FastAPI app, worker, agent, LLM gateway, MCP server, tests
apps/web/        React frontend
evals/           golden + held-out datasets, eval runner, benchmark
infra/terraform/ Azure infrastructure
.kiro/           steering, specs, custom agents, hooks, MCP settings
docs/            architecture, security, Kiro usage, benchmarks, roadmap, progress log
```

More: [Architecture](docs/ARCHITECTURE.md) · [Security](docs/SECURITY.md) · [Roadmap](docs/ROADMAP.md) ·
[Kiro usage](docs/KIRO_USAGE.md) · [Benchmarks](docs/benchmarks.md)

## License

[MIT](LICENSE)
