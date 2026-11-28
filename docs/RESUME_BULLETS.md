# Resume bullets (draft, truthful as of 2026-11-28)

Rules from your resume skill apply: no parentheses, 1–2 bold skills per bullet, never invent numbers. Lines marked
**after deploy** become true only once the cloud deployment / real model runs; until then leave them out.

## Project entry

**PaperTrail** · AI agent that turns paperwork into a verified plan · Kiroween 2026 · github.com/starstarrr/PaperTrail

Pick 3 by posting:

- Built a **C++20** retrieval and planning engine with **pybind11** bindings, implementing BM25, cosine top-k,
  reciprocal rank fusion and critical-path analysis, 4 to 9 times faster than the pure-Python reference on BM25
  and graph workloads.
- Verified the C++ engine against a Python reference with **property-based tests** in Hypothesis, which caught
  floating-point drift from fused multiply-add on ARM; ran 22 GoogleTest cases under AddressSanitizer and UBSan in CI.
- Designed a tool-calling **AI agent** in Python with typed tools, a deterministic critic that checks every
  citation, date and amount, and human approval for any external action; it resisted a document-borne
  prompt-injection attack in evaluation.
- Built a **RAG** pipeline with hybrid BM25 and vector retrieval on **pgvector**, raising Recall@3 from 0.87 to
  0.93 over either retriever alone on a labelled query set, and an evidence contract that stores an extracted
  deadline only when its quote matches the source text.
- Built an **LLM evaluation** harness with golden and held-out datasets measuring extraction F1, date accuracy,
  retrieval Recall@3, MRR and agent tool accuracy, enforced as a regression gate in GitHub Actions.
- Built a multi-tenant **FastAPI** backend with PostgreSQL row-level security verified under a non-superuser
  role, Argon2id auth with rotating refresh tokens and reuse detection, and a Postgres job queue with retries.
- Wrote **Terraform** for Azure Container Apps, Key Vault, Blob Storage and keyless Azure OpenAI through managed
  identity, deployed from **GitHub Actions** with OIDC federation and no stored cloud secrets. **(after deploy)**
- Exposed the product as an **MCP** server so AI assistants can query a user's deadlines, conflicts and documents.
- Shipped a **React** and **TypeScript** dashboard with live document processing, an evidence viewer that
  highlights source sentences, a critical-path timeline and a streaming agent panel.

## Skills line additions

Languages: C++20, Python, TypeScript · AI: RAG, pgvector, hybrid search, tool-calling agents, LLM evaluation,
MCP, Azure OpenAI, Claude API · Cloud/DevOps: Azure Container Apps, Terraform, GitHub Actions OIDC, Docker,
OpenTelemetry · Testing: Hypothesis, GoogleTest, ASan/UBSan, pytest

## Interview talking points (true stories)

1. **FMA bug:** the property test failed on the last bit of a BM25 score; root cause was Clang fusing a*b+c on
   Apple Silicon; fixed with -ffp-contract=off and made cross-platform determinism a written requirement.
2. **Why NumPy beats my C++ on vectors:** double accumulation without SIMD for bit-exact parity; the next step is
   a float32 SIMD path with tolerance-based tests. Shows you measure before claiming speed.
3. **Superuser RLS trap:** Postgres superusers bypass row-level security, so the tests connect as a dedicated
   non-superuser role; otherwise the isolation test would pass for the wrong reason.
4. **Overfitting honesty:** the rule extractor scored F1 1.0 on the documents it was built against, so a held-out
   set was written afterwards and never tuned on: F1 0.78. Both numbers are reported.
5. **Cross-document reasoning:** the reference letter's three-week lead time comes from an email, the deadline
   from a guide; a linker joins them through the shared program entity and CPM shows the chain is 10 days short.
6. **Human in the loop by construction:** the model can only create approval rows; execution requires an
   authenticated request from the user, and approved emails become mailto drafts, never server-sent mail.
