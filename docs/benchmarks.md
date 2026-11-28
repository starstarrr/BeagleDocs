# Engine benchmarks

`uv run python -m evals.bench` · Apple Silicon (arm64, 8 GB), Python 3.12, Release build, single thread, median of
repeated runs. Synthetic data: 120-word chunks from a 5,000-word vocabulary; 512-d random vectors.

| workload | C++ ptcore (ms) | pure Python (ms) | NumPy (ms) | C++ vs Python |
| --- | ---: | ---: | ---: | ---: |
| BM25 index build, 2,000 chunks | 43.3 | 382.0 | - | 9x |
| BM25 20 queries, 2,000 chunks | 0.18 | 1.2 | - | 7x |
| Vector top-10, 2,000 x 512 | 0.74 | 27.8 | 0.20 | 38x |
| BM25 index build, 10,000 chunks | 366.5 | 1,834.3 | - | 5x |
| BM25 20 queries, 10,000 chunks | 0.88 | 5.5 | - | 6x |
| Vector top-10, 10,000 x 512 | 3.69 | - | 1.61 | - |
| Obligation graph analysis, 5,000 nodes | 5.2 | 20.7 | - | 4x |

## Reading these honestly

- **C++ vs pure Python** is the fair comparison for BM25 and graph analysis: there is no NumPy equivalent of an
  inverted index or a CPM pass, and the Python reference uses the same algorithms.
- **Vector search: NumPy is ~2.3x faster than ptcore.** ptcore accumulates dot products in double precision with
  FMA contraction disabled so results are bit-identical to the Python reference (property tests compare exact
  values). NumPy uses float32 BLAS with SIMD. Next step: a float32 SIMD path (NEON/AVX2) with tolerance-based
  parity tests, or delegating to Accelerate/OpenBLAS — measured, not assumed.
- End-to-end latency is dominated by the network and the model, not the engine: hybrid search p95 on the demo
  workspace is 0.4 ms (see `evals/reports/latest.md`).
