# Resume bullets (truthful as of 2026-11-29)

Rules from your resume skill apply: no parentheses, 1–2 bold skills per bullet, never invent numbers. Every number
below comes from this repo: `evals/reports/latest.md`, `evals/reports/cloudflare.md`, `docs/benchmarks.md` and the
test suites. Re-run them before quoting if the code has changed.

## Project entry

**PaperTrail** · AI agent that turns paperwork into a verified plan · live on Azure · github.com/starstarrr/PaperTrail

Pick 3 or 4 by posting:

- Built a **C++20** retrieval and planning engine with **pybind11** bindings, implementing BM25, cosine top-k,
  reciprocal rank fusion and critical-path analysis, 4 to 9 times faster than the pure-Python reference on BM25
  and graph workloads.
- Verified the C++ engine against a Python reference with **property-based tests** in Hypothesis, which caught
  floating-point drift from fused multiply-add on ARM; ran 22 GoogleTest cases under AddressSanitizer and UBSan in CI.
- Designed a tool-calling **AI agent** in Python with typed tools, a deterministic critic that checks every
  citation, date and amount, and human approval for any external action; it resisted a document-borne
  prompt-injection attack in evaluation.
- Built a provider-agnostic **LLM gateway** for Cloudflare Workers AI, Claude and Azure OpenAI with budgets, a
  circuit breaker and an offline fallback; live testing on Workers AI exposed four integration bugs, and fixing them
  raised extraction F1 on the evaluation set from 0.86 to 0.97 to 1.0 across runs.
- Built a **RAG** pipeline with hybrid BM25 and vector retrieval on **pgvector**, raising Recall@3 from 0.87 to
  0.93 over either retriever alone on a labelled query set, and an evidence contract that stores an extracted
  deadline only when its quote matches the source text.
- Built an **LLM evaluation** harness with golden, held-out and per-domain datasets measuring extraction F1, date
  accuracy, retrieval Recall@3, conflict detection and agent answer accuracy, enforced as a regression gate in
  GitHub Actions.
- Built a multi-tenant **FastAPI** backend with PostgreSQL row-level security verified under a non-superuser
  role, Argon2id auth with rotating refresh tokens and reuse detection, and a Postgres job queue with retries.
- Deployed to **Azure** Container Apps, Blob Storage, Key Vault and AI Document Intelligence with **Terraform**,
  working through student-subscription limits on regions, model quota and app registration.
- Built read-only Gmail import with **OAuth 2.0** authorization code and PKCE, refresh tokens encrypted with
  AES-256-GCM, and revocation on disconnect and account deletion.
- Shipped a **React** and **TypeScript** dashboard with live document processing, an evidence viewer that
  highlights source sentences, a critical-path timeline, owner assignment and a streaming agent panel.

Use with care: the Gmail import is tested against a mocked Google API; say "built", not "used by", until it runs
with a real OAuth client.

## Skills line additions

Languages: C++20, Python, TypeScript · AI: RAG, pgvector, hybrid search, tool-calling agents, LLM evaluation,
MCP, Cloudflare Workers AI, Claude API · Cloud/DevOps: Azure Container Apps, Terraform, GitHub Actions, Docker,
OpenTelemetry · Security: OAuth 2.0 with PKCE, AES-GCM, row-level security · Testing: Hypothesis, GoogleTest,
ASan/UBSan, pytest

## Interview talking points (true stories)

1. **FMA bug:** the property test failed on the last bit of a BM25 score; root cause was Clang fusing a*b+c on
   Apple Silicon; fixed with -ffp-contract=off and made cross-platform determinism a written requirement.
2. **Why NumPy beats my C++ on vectors:** double accumulation without SIMD for bit-exact parity; the next step is
   a float32 SIMD path with tolerance-based tests. Shows you measure before claiming speed.
3. **Superuser RLS trap, twice:** Postgres superusers bypass row-level security, so the tests connect as a
   dedicated non-superuser role. In production, Prisma Postgres only offers a restricted superuser that cannot
   create roles; I proved the bypass with a deny-all policy on a temporary table, documented the gap and kept the
   server-side membership checks as the enforced layer.
4. **Overfitting honesty:** the rule extractor scored F1 1.0 on the documents it was built against, so a held-out
   set was written afterwards and never tuned on: F1 0.78, later 0.875 after a general rule change. Both numbers
   are reported, along with the fact that the held-out files were read during later work.
5. **Live-testing an LLM provider:** mocked tests passed, but the real Workers AI rejected `content: null` on
   tool-only turns, so every agent follow-up silently fell back to offline mode; it also cited sources as 【S1】
   and missed a referee's lead time. Fixes: provider-specific message shaping, citation normalization and a
   rule backstop that merges what the model missed, which brought the cross-document conflict back.
6. **A schema bug no mock could find:** the helper that builds strict JSON schemas removed every key named
   `title`, including the extraction schema's own `title` field, so strict structured output could never validate
   for any provider. A test with a field literally called `title` caught it.
7. **Notice periods:** "give 60 days notice before the renewal date" is a deadline 60 days earlier; calendar months
   are counted exactly, and an end date in the previous sentence wins over a nearer "renew by" date.
8. **Cost-aware demos:** the evals used up Workers AI's 10,000 free daily neurons, so demo accounts now extract
   with the deterministic rules, which are exact on the demo documents, and spend the allowance only on questions.
9. **Human in the loop by construction:** the model can only create approval rows; execution requires an
   authenticated request from the user, and approved emails become mailto drafts, never server-sent mail.
