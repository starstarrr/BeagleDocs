# BeagleDocs architecture

> Turn paperwork into understanding. Turn understanding into action.

BeagleDocs reads the documents that run a person's life (school policies, scholarship guides,
offer letters, leases, bills, government letters, contracts), finds every obligation and deadline
hidden in them with a verifiable quote, connects them into one context graph, warns about
conflicts before they happen, and runs an agent that plans and prepares the next actions with
the user approving anything that leaves the system.

## Product decisions

| Decision | Choice | Why |
| --- | --- | --- |
| Interaction model | **Hybrid**: dashboard (deadlines, graph, documents) + agent panel | A dashboard makes the value visible in 5 seconds; the agent does the multi-step work. |
| Autonomy | **Plan and prepare automatically, user approves side effects** | Drafting, planning and analysis run freely. Anything external (email, calendar, task export) is an approval card. |
| First vertical | **Student** (scholarships, co-op, course requirements, deadlines) | Real, frequent pain, the builder is the user, easy demo data. |
| Platform shape | **One engine, domain packs** (Student / Personal / Business) | A pack = extraction schema + rules + prompts + UI labels. Data never crosses workspaces. |
| Hackathon category | **Frankenstein** (C++ engine + Python agent + TypeScript UI + Azure AI + Postgres/pgvector + MCP) with a "haunted" theme skin | The chimera is real, not decoration; the skin is a toggle so the product stays usable afterwards. |

## System overview

```
                         ┌──────────────────────────────┐
  Browser (React/Vite) ──▶ Cloudflare (DNS, WAF, CDN)   │
                         └──────────────┬───────────────┘
                                        │ HTTPS
                ┌───────────────────────▼────────────────────────┐
                │  API  (FastAPI, Azure Container Apps)          │
                │  auth · workspaces · documents · obligations   │
                │  graph · agent (SSE stream) · approvals · MCP  │
                └──────┬───────────────┬───────────────┬─────────┘
                       │               │               │
            enqueue job│        query  │        LLM    │ calls (gateway: budget,
                       ▼               ▼               ▼ timeout, breaker, fallback)
            ┌──────────────┐  ┌─────────────────┐  ┌─────────────────────────┐
            │ Worker       │  │ PostgreSQL       │  │ Azure OpenAI │ Anthropic│
            │ (same image) │──▶ + pgvector + RLS │  │ │ offline deterministic │
            │ parse→chunk→ │  │ (Azure Postgres) │  └─────────────────────────┘
            │ embed→extract│  └─────────────────┘
            │ →verify→graph│  ┌─────────────────┐   ┌──────────────────────┐
            └──────┬───────┘  │ Blob storage     │   │ App Insights (OTel)  │
                   │          │ (Azure Blob/local)│  └──────────────────────┘
                   ▼          └─────────────────┘
            ┌──────────────────────────────────────┐
            │ ptcore (C++20, pybind11)              │
            │ BM25 · vector top-k · RRF · MMR ·     │
            │ SimHash dedup · obligation DAG / CPM  │
            │ (pure-Python reference fallback)      │
            └──────────────────────────────────────┘
```

## Core engine modules (domain-agnostic)

| Module | Responsibility |
| --- | --- |
| `ingestion` | Type sniffing (magic bytes), parsing (PDF, DOCX, TXT/MD, EML, HTML; OCR via Azure Document Intelligence when configured), page-aware chunking, SimHash dedup |
| `retrieval` | Embeddings (Azure OpenAI or offline hashing embedder) → pgvector; `ptcore` hybrid search (BM25 + vector + RRF + MMR) per workspace |
| `extraction` | Structured extraction of obligations, deadlines, requirements, entities, amounts. JSON-schema output. **Evidence contract**: each item's quote must match the source text (normalized) or it is dropped |
| `temporal` | Date normalization (absolute, relative, recurring), timezone, "N business days before X" resolution |
| `graph` | Context graph: documents, obligations, entities, people, organizations; edges `REQUIRES`, `DEPENDS_ON`, `CONFLICTS_WITH`, `MENTIONS`, `SUPERSEDES` |
| `planner` | `ptcore` DAG analysis: topological order, cycles, latest-start, critical path, conflicts (dependency after dependent deadline, overloaded days), risk score |
| `agent` | Plan → act → observe loop over typed tools, critic pass, approval gate, streamed trace |
| `memory` | Workspace facts ("I am an international student", "GPA 3.7") + episodic summaries of past agent runs, injected by relevance |
| `packs` | Student / Personal / Business: schemas, rules, prompt fragments, labels |

## Agent design

- **Tools** (typed with Pydantic, same shape as MCP tools): `search_documents`, `get_obligations`,
  `get_timeline`, `analyze_conflicts`, `what_if` (move a date, re-run CPM), `get_profile_facts`,
  `remember_fact`, `draft_email`, `propose_tasks`, `export_calendar`.
- **Side-effect classes**: `read` (runs freely), `prepare` (creates a draft, runs freely),
  `act` (needs an approval record created by the user in the UI; the agent can only *request* it).
- **Loop**: planner prompt → tool calls (max 8 steps, 60 s wall clock, token budget) → answer
  → **critic** checks each cited claim against retrieved chunks; unsupported claims are removed
  or the answer is regenerated once.
- **Prompt-injection posture**: document text is data. It is wrapped in delimited, labelled blocks,
  never concatenated into instructions; tool outputs that contain instructions cannot trigger `act`
  tools (approval is out-of-band); outbound content is limited to drafts shown to the user.
- **Offline provider**: a deterministic, rule-based provider implements the same interface
  (regex date + obligation extraction, template answers). CI, evals and the no-key demo use it.

## Data model (PostgreSQL)

`users`, `workspaces` (pack, owner), `memberships`, `documents` (blob key, sha256, mime, status),
`chunks` (text, page, offsets, embedding `vector(N)`, tsvector), `obligations` (title, kind, due_at,
due_text, status, confidence, evidence quote + chunk + offsets), `entities`, `edges`, `jobs`
(Postgres queue with `FOR UPDATE SKIP LOCKED`), `agent_runs`, `agent_steps`, `approvals`,
`memory_facts`, `audit_events`, `llm_usage`. Every tenant table has `workspace_id` and an RLS policy
keyed on `current_setting('app.workspace_id')`.

## Deployment

| Environment | Where | Notes |
| --- | --- | --- |
| Local | `make api` + `make web` | Python 3.12 via uv, Vite dev server proxying /api, embedded Postgres (`pgserver`) |
| CI | GitHub Actions | Postgres + pgvector service container, offline LLM provider |
| Primary prod | **Azure Container Apps** + Azure Database for PostgreSQL + Azure Blob + Key Vault + App Insights + Azure OpenAI | Terraform, OIDC deploy, manual approval gate on the `production` environment |
| Fallback prod | **Render** (Docker web service) | `render.yaml`; same image |
| Frontend | Served by the API container (same origin) | no CORS, first-party cookies; Cloudflare proxies the custom domain (CDN + WAF + edge rate limits) |

Decision records live in `docs/adr/`.

## Observability

- **Logs:** JSON lines with `request_id` (also returned as `X-Request-ID`); never document text, prompts or secrets.
- **Metrics:** Prometheus at `/metrics` (route templates as labels, never raw ids). In prod it needs
  `PAPERTRAIL_METRICS_TOKEN` as a Bearer token; unset means disabled. Series: `papertrail_http_requests_total`,
  `papertrail_http_request_seconds`, `papertrail_llm_calls_total`, `papertrail_llm_tokens_total`,
  `papertrail_llm_call_seconds`, `papertrail_llm_breaker_open`, `papertrail_jobs_total`, `papertrail_ingest_seconds`,
  `papertrail_obligations_total{result="kept|rejected_evidence"}`, `papertrail_agent_runs_total{verified}`,
  `papertrail_agent_tool_calls_total`, `papertrail_agent_run_tool_calls`.
- **Traces:** OpenTelemetry spans `llm.call`, `ingest.chunk`, `ingest.extract`, `agent.tool` (ids, counts and
  timings only); exported to Application Insights when `PAPERTRAIL_APPLICATIONINSIGHTS_CONNECTION_STRING` is set
  (the Azure Monitor distro also auto-instruments FastAPI, asyncpg and outbound HTTP).
