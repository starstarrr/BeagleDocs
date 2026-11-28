# Career skill map: what PaperTrail adds to the resume

Written 2026-11-27. Purpose: every major technical choice in PaperTrail should close a real gap
between the current resume (PetalPal, ReviewLens, Cassandra Log Viewer) and what backend + AI
co-op postings ask for. Nothing here is a resume line until it is built and verified in this repo.

## What postings ask for (research, Nov 2026)

Sources: web searches of 2026–2027 co-op / intern postings (IBM AI SWE co-op 2027, Cohere SWE
intern W27, Achievers SWE co-op W27, Microsoft Vancouver SWE intern W27, several "AI Engineer
Intern" postings). Recurring themes:

| Theme | Typical wording | Already on resume? |
| --- | --- | --- |
| Python services that integrate APIs | "Python, building services that integrate APIs" | Partial (Python is experiments/scripts; production backend is Node.js) |
| LLM APIs, Azure OpenAI | "Azure OpenAI or similar providers" | Claude, Workers AI, Bedrock. **No Azure** |
| RAG, embeddings, vector DB, hybrid search | "Azure AI Search, Pinecone, pgvector" | pgvector + BGE in PetalPal. No hybrid / rerank |
| Agents, tool calling, structured output | "LangGraph / AutoGen, function calling" | **No agent** (PetalPal has no chatbot/agent) |
| LLM evaluation & observability | "LLM evaluation, Azure AI Foundry, LangSmith" | Retrieval benchmark only |
| Cloud (Azure) + IaC | "Azure, Terraform/Bicep, managed identity" | Render, Cloudflare, AWS S3/RDS. **No Azure, no IaC** |
| Containers, CI/CD | "Docker, GitHub Actions / Azure DevOps" | Yes |
| Kubernetes / container orchestration | sometimes | No |
| Observability | "observability" (Microsoft W27 tag) | Power BI ops dashboard; no OpenTelemetry |
| Data structures & algorithms, systems languages | "C++", "DS&A" | **No C/C++** |
| Distributed / async processing | queues, workers, idempotency | Cloudflare Queues (PetalPal) |
| MCP / A2A | newer AI-engineer postings | No |
| Security of AI systems | prompt injection, tenant isolation | Strong (PetalPal SECURITY.md) |

## Gaps PaperTrail closes, and how

| Gap | PaperTrail feature that proves it | Where |
| --- | --- | --- |
| **C++** | `ptcore`: C++20 engine for BM25 + vector hybrid retrieval, reciprocal rank fusion, SimHash near-duplicate detection and the obligation dependency graph (topological order, cycle detection, critical path, conflict detection). pybind11 bindings, CMake, GoogleTest, ASan/UBSan in CI, benchmarked against the pure-Python fallback. | `engine/` |
| **Python production backend** | FastAPI async API + background worker, SQLAlchemy 2 + Alembic, Pydantic v2 | `services/api/` |
| **Azure** | Azure Container Apps (API + worker), Blob Storage, Key Vault, Application Insights, Azure OpenAI, optional Document Intelligence; GitHub Actions deploy with OIDC workload identity federation (no long-lived secrets) | `infra/terraform/`, `.github/workflows/deploy-azure.yml` |
| **IaC** | Terraform for every Azure resource | `infra/terraform/` |
| **AI agent** | Plan → act → observe agent with typed tool calling, JSON-schema output, human-in-the-loop approval for side effects, critic pass that verifies every citation | `services/api/papertrail/agent/` |
| **Hallucination control** | Evidence contract: every extracted deadline / obligation carries an exact quote + location that is string-verified against the source before it is stored | `papertrail/extraction/` |
| **Advanced RAG** | Hybrid BM25 + embeddings, RRF fusion, MMR diversity, query rewriting, per-workspace isolation | `ptcore` + `papertrail/retrieval/` |
| **LLM evaluation** | Golden dataset + eval runner (deadline extraction P/R/F1, citation faithfulness, retrieval Recall@k / MRR, latency, cost); runs in CI on the offline provider | `evals/` |
| **Observability** | OpenTelemetry traces + metrics to Application Insights, request IDs, structured JSON logs | `papertrail/observability.py` |
| **MCP** | PaperTrail MCP server so Kiro / Claude Desktop can query a user's paper trail | `services/api/papertrail/mcp_server.py` |
| **Property-based testing** | Hypothesis: C++ engine == Python reference on random inputs; graph invariants | `services/api/tests/property/` |
| **Multi-tenant security** | Workspace scoping on every query + PostgreSQL row-level security, rate limits, upload sniffing, prompt-injection isolation, cost budgets | `docs/SECURITY.md` |

## Deliberately not chosen (and why)

- **Kubernetes (AKS):** costs money even idle and adds no user value at this size. Container Apps runs
  on Kubernetes (KEDA autoscaling) and is what an Azure team would pick for this workload. Can be
  discussed in interviews honestly as "Container Apps, KEDA-scaled".
- **LangChain / LangGraph:** the agent loop is hand-written (about 300 lines) so every step is
  testable and explainable in an interview ("design your own framework" is a common question).
  The tool interface mirrors MCP so swapping in a framework later is easy.
- **Fine-tuning / GPU serving (vLLM, LoRA):** no GPU budget; would be fake on a resume. The eval
  harness is the honest place to show model-quality thinking.
- **C# / .NET:** C++ is the bigger gap for systems-flavoured postings; C# is easy to pick up later.

## Course outline cross-check (friend's bootcamp syllabus, reference only)

Covered by PaperTrail: prompt + context engineering, RAG pipeline, hybrid retrieval + rerank,
function calling, MCP server, ReAct-style agent, self-reflection/critic, human-in-the-loop,
JSON-mode constraints, agent memory (workspace facts + episodic summaries), RAG evaluation,
multi-agent orchestration (planner / extractor / critic roles), harness engineering
(sandboxed tools, permissions, feedback loop), AI-coding workflow (Kiro specs + hooks + steering).

Not covered (would need separate projects): model fine-tuning / distillation, vLLM / SGLang serving,
YOLO / vision training (partly covered by PetalPal's YOLO11n experiment), video generation.
