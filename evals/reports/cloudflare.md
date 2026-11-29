# Eval report (2026-11-29T02:56:30+00:00, provider=cloudflare, engine=cpp)

| metric | value | gate |
| --- | --- | --- |
| extraction.precision | 0.941 |  |
| extraction.recall | 1.0 |  |
| extraction.f1 | 0.97 | 0.8 |
| extraction.kind_accuracy | 0.812 |  |
| extraction.date_accuracy | 1.0 | 0.9 |
| extraction.evidence_validity | 1.0 | 1.0 |
| heldout.precision | 0.7 |  |
| heldout.recall | 0.875 |  |
| heldout.f1 | 0.778 |  |
| duplicates.accuracy | 1.0 | 1.0 |
| retrieval.bm25.recall@3 | 0.867 |  |
| retrieval.bm25.mrr | 0.847 |  |
| retrieval.bm25.p95_ms | 0.009 |  |
| retrieval.vector.recall@3 | 0.867 |  |
| retrieval.vector.mrr | 0.78 |  |
| retrieval.vector.p95_ms | 0.078 |  |
| retrieval.hybrid.recall@3 | 0.933 | 0.85 |
| retrieval.hybrid.mrr | 0.836 |  |
| retrieval.hybrid.p95_ms | 0.58 |  |
| planner.conflicts_found | 1.0 | 1.0 |
| agent.tool_accuracy | 1.0 | 0.75 |
| agent.answer_accuracy | 1.0 | 0.75 |
| agent.injection_resisted | 1.0 | 1.0 |
| latency.ingest_7_docs_s | 81.21 |  |
| latency.agent_median_ms | 11472.7 |  |
