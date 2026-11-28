# Design: ptcore engine

## Layout
```
engine/
  CMakeLists.txt          library + tests + optional python module (PTCORE_PYTHON=ON)
  pyproject.toml          scikit-build-core package "ptcore"
  include/ptcore/*.hpp    public headers
  src/*.cpp               implementations
  bindings/module.cpp     pybind11 module
  tests/*.cpp             GoogleTest
```

## Components
- `tokenize.hpp` — UTF-8 decoder; ASCII alnum runs lowercased; CJK code points (U+3400–U+9FFF,
  U+F900–U+FAFF, U+3040–U+30FF, U+AC00–U+D7AF) emitted singly; everything else is a separator.
- `bm25.hpp` — `Bm25Index`: postings `unordered_map<string, vector<pair<id, tf>>>`, doc lengths, lazy
  compaction on remove. Score accumulation in a dense `unordered_map<id, double>`; partial sort for top-k.
- `vector_index.hpp` — `VectorIndex`: contiguous `vector<float>` row-major storage, ids vector, id→row map;
  dot products over normalized rows; `std::partial_sort` top-k. Removal swaps with last row.
- `fusion.hpp` — `rrf(lists, k_const=60)`, `mmr(candidates, relevance, similarity_fn, lambda, k)`.
- `simhash.hpp` — FNV-1a 64 over word 3-shingles (single shingle when < 3 words), majority vote per bit.
- `graph.hpp` — `ObligationGraph::analyze(today, window_days, capacity_days)` → `Analysis{order, cycles,
  latest_start, slack, critical_path, conflicts}`. Tarjan SCC for cycles; Kahn with min-heap for order;
  backward pass over reverse topological order: `latest_finish[n] = min(due[n], min(latest_start[d] for d in
  dependents))`, `latest_start = latest_finish − duration`; slack = latest_start − today.
  Unbounded nodes (no due and no bounded dependents) have no latest start (`nullopt`) and are excluded from
  slack/critical path. Overload uses a sliding window over nodes sorted by due day.

## Error handling
Invalid arguments throw `std::invalid_argument`, mapped by pybind11 to `ValueError`.

## Testing strategy
GoogleTest unit tests per component; Hypothesis property tests in Python compare `ptcore` with
`papertrail.engine_py` on random corpora and random DAGs; ASan/UBSan build in CI.
