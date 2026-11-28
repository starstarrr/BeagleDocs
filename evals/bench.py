"""Benchmark: ptcore (C++) vs the pure-Python reference vs NumPy, on synthetic workspaces.

    uv run python -m evals.bench

Prints a markdown table; numbers are from the machine it runs on (record the CPU with the results).
"""

from __future__ import annotations

import platform
import random
import statistics
import time
from collections.abc import Callable
from typing import Any

import numpy as np

import ptcore
from papertrail import engine_py

WORDS = [f"w{i}" for i in range(5000)] + [
    "deadline",
    "scholarship",
    "tuition",
    "permit",
    "reference",
    "co-op",
]


def timeit(fn: Callable[[], Any], repeat: int = 5) -> float:
    times = []
    for _ in range(repeat):
        t = time.perf_counter()
        fn()
        times.append(time.perf_counter() - t)
    return statistics.median(times) * 1000


def main() -> None:
    rng = random.Random(7)
    rows = []
    for n_docs in (2_000, 10_000):
        docs = [" ".join(rng.choices(WORDS, k=120)) for _ in range(n_docs)]
        queries = [" ".join(rng.choices(WORDS, k=4)) for _ in range(20)]

        def build(mod: Any) -> Any:
            idx = mod.Bm25Index()
            for i, d in enumerate(docs):
                idx.add(i, d)
            return idx

        cpp_idx, py_idx = build(ptcore), build(engine_py)
        rows.append(
            (
                f"BM25 index build, {n_docs:,} chunks",
                timeit(lambda: build(ptcore), 3),
                timeit(lambda: build(engine_py), 1),
                None,
            )
        )
        rows.append(
            (
                f"BM25 20 queries, {n_docs:,} chunks",
                timeit(lambda: [cpp_idx.search(q, 10) for q in queries]),
                timeit(lambda: [py_idx.search(q, 10) for q in queries], 2),
                None,
            )
        )

        dim = 512
        mat = np.random.default_rng(1).standard_normal((n_docs, dim)).astype(np.float32)
        q = mat[0].tolist()
        vi = ptcore.VectorIndex(dim)
        for i in range(n_docs):
            vi.add(i, mat[i].tolist())
        normed = mat / np.linalg.norm(mat, axis=1, keepdims=True)
        qn = np.asarray(q, dtype=np.float32) / np.linalg.norm(q)

        def np_search() -> Any:
            scores = normed @ qn
            top = np.argpartition(-scores, 10)[:10]
            return top[np.argsort(-scores[top])]

        py_time = None
        if n_docs <= 2_000:
            pv = engine_py.VectorIndex(dim)
            for i in range(n_docs):
                pv.add(i, mat[i].tolist())
            py_time = timeit(lambda: pv.search(q, 10), 1)
        rows.append(
            (
                f"Vector top-10, {n_docs:,} x {dim}",
                timeit(lambda: vi.search(q, 10)),
                py_time,
                timeit(np_search),
            )
        )

    nodes = [(i, rng.randint(0, 5), rng.choice([None, rng.randint(0, 200)])) for i in range(5_000)]
    edges = [
        (i, j)
        for i in range(5_000)
        for j in rng.sample(range(i + 1, min(5_000, i + 50)), k=min(2, max(0, min(5_000, i + 50) - i - 1)))
    ]
    rows.append(
        (
            "Obligation graph analysis, 5,000 nodes",
            timeit(lambda: ptcore.analyze(nodes, edges, 0, 7, 5)),
            timeit(lambda: engine_py.analyze(nodes, edges, 0, 7, 5), 2),
            None,
        )
    )

    print(
        f"Machine: {platform.machine()} {platform.processor() or ''} · Python {platform.python_version()}\n"
    )
    print("| workload | C++ ptcore (ms) | pure Python (ms) | NumPy (ms) | C++ speed-up vs Python |")
    print("| --- | ---: | ---: | ---: | ---: |")
    for name, c, p, n in rows:
        speed = f"{p / c:.0f}x" if p else "-"
        print(
            f"| {name} | {c:.2f} | {p:.1f} | {n:.2f} | {speed} |".replace("| None |", "| - |")
            if p and n
            else f"| {name} | {c:.2f} | {f'{p:.1f}' if p else '-'} | {f'{n:.2f}' if n else '-'} | {speed} |"
        )


if __name__ == "__main__":
    main()
