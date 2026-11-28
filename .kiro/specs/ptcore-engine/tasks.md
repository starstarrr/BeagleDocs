# Tasks: ptcore engine

- [x] 1. CMake project, scikit-build-core packaging, GoogleTest via FetchContent _(Req 6)_
- [x] 2. UTF-8 tokenizer with CJK unigrams _(Req 1.1)_
- [x] 3. BM25 index: add / remove / search _(Req 1)_
- [x] 4. Vector index: add / remove / cosine top-k _(Req 2)_
- [x] 5. RRF and MMR _(Req 3)_
- [x] 6. SimHash fingerprint + Hamming distance _(Req 4)_
- [x] 7. Obligation graph: topo order, SCC cycles, backward pass, slack, critical path, conflicts _(Req 5)_
- [x] 8. pybind11 bindings releasing the GIL in search calls _(Req 6.1)_
- [x] 9. Python reference implementation `papertrail.engine_py` _(Req 6.2)_
- [x] 10. Property tests: C++ == Python on random inputs _(Req 6.2)_
- [x] 11. Benchmark script: C++ vs Python (and NumPy) on 10k chunks, results in `docs/benchmarks.md`
