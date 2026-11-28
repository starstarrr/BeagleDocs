"""Property tests: the C++ engine (ptcore) must agree with the Python reference on random inputs."""

from __future__ import annotations

import os

import pytest
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from papertrail import engine_py as ref

ptcore = pytest.importorskip("ptcore")

SETTINGS = settings(
    max_examples=int(os.environ.get("HYPOTHESIS_EXAMPLES", "150")),
    deadline=None,
    suppress_health_check=[HealthCheck.too_slow],
)

# Words drawn from a small vocabulary (so queries hit documents) plus arbitrary unicode noise.
vocab = st.sampled_from(
    [
        "deadline",
        "scholarship",
        "co-op",
        "transcript",
        "截止",
        "日期",
        "Café",
        "CPSC310",
        "march",
        "1",
        "form",
    ]
)
noise = st.text(
    alphabet=st.characters(blacklist_categories=["Cs"]),  # no lone surrogates: not valid UTF-8 anywhere
    max_size=12,
)
texts = st.lists(st.one_of(vocab, noise), max_size=25).map(" ".join)


@SETTINGS
@given(texts)
def test_tokenize_parity(text: str) -> None:
    assert ptcore.tokenize(text) == ref.tokenize(text)


@SETTINGS
@given(
    st.dictionaries(st.integers(-1000, 1000), texts, max_size=25),
    texts,
    st.integers(0, 30),
    st.lists(st.integers(-1000, 1000), max_size=5),
)
def test_bm25_parity(docs: dict[int, str], query: str, k: int, removals: list[int]) -> None:
    a, b = ptcore.Bm25Index(), ref.Bm25Index()
    for doc_id, text in docs.items():
        a.add(doc_id, text)
        b.add(doc_id, text)
    for doc_id in removals:
        assert a.remove(doc_id) == b.remove(doc_id)
    assert len(a) == len(b)
    assert a.search(query, k) == b.search(query, k)


finite = st.floats(-100, 100, allow_nan=False, width=32)


@SETTINGS
@given(
    st.integers(1, 8).flatmap(
        lambda d: st.tuples(
            st.just(d),
            st.dictionaries(st.integers(0, 50), st.lists(finite, min_size=d, max_size=d), max_size=20),
            st.lists(finite, min_size=d, max_size=d),
        )
    ),
    st.integers(0, 25),
    st.floats(0, 1),
)
def test_vector_parity(case: tuple[int, dict[int, list[float]], list[float]], k: int, lam: float) -> None:
    dim, vectors, query = case
    a, b = ptcore.VectorIndex(dim), ref.VectorIndex(dim)
    for doc_id, vec in vectors.items():
        err_a = err_b = None
        try:
            a.add(doc_id, vec)
        except ValueError as e:
            err_a = e
        try:
            b.add(doc_id, vec)
        except ValueError as e:
            err_b = e
        assert (err_a is None) == (err_b is None)
    try:
        expected = b.search(query, k)
    except ValueError:
        with pytest.raises(ValueError):
            a.search(query, k)
        return
    assert a.search(query, k) == expected
    ids = sorted(vectors)
    rel = [((i * 37) % 11) / 10 for i in ids]
    assert a.mmr(ids, rel, lam, k) == b.mmr(ids, rel, lam, k)


@SETTINGS
@given(st.lists(st.lists(st.integers(0, 30), max_size=15), max_size=5))
def test_rrf_parity(lists: list[list[int]]) -> None:
    assert ptcore.rrf(lists) == ref.rrf(lists)


@SETTINGS
@given(texts, texts)
def test_simhash_parity(x: str, y: str) -> None:
    hx, hy = ptcore.simhash(x), ref.simhash(x)
    assert hx == hy
    assert ptcore.hamming(hx, ptcore.simhash(y)) == ref.hamming(hy, ref.simhash(y))


@st.composite
def graphs(draw: st.DrawFn) -> tuple[list[tuple[int, int, int | None]], list[tuple[int, int]]]:
    ids = draw(st.lists(st.integers(-50, 50), unique=True, max_size=14))
    nodes = [(i, draw(st.integers(0, 6)), draw(st.one_of(st.none(), st.integers(-5, 40)))) for i in ids]
    edges = draw(st.lists(st.tuples(st.sampled_from(ids), st.sampled_from(ids)), max_size=20)) if ids else []
    return nodes, edges


@SETTINGS
@given(graphs(), st.integers(-5, 10), st.integers(0, 10), st.integers(0, 12))
def test_graph_parity(
    g: tuple[list[tuple[int, int, int | None]], list[tuple[int, int]]], today: int, window: int, cap: int
) -> None:
    nodes, edges = g
    got = ptcore.analyze(nodes, edges, today, window, cap)
    want = ref.analyze(nodes, edges, today, window, cap)
    got["latest_start"] = [tuple(x) for x in got["latest_start"]]
    got["slack"] = [tuple(x) for x in got["slack"]]
    assert got == want


@SETTINGS
@given(graphs(), st.integers(-5, 10))
def test_graph_invariants(
    g: tuple[list[tuple[int, int, int | None]], list[tuple[int, int]]], today: int
) -> None:
    nodes, edges = g
    res = ref.analyze(nodes, edges, today, 0, 0)
    if res["cycles"]:
        assert res["order"] == []
        return
    pos = {node_id: i for i, node_id in enumerate(res["order"])}
    assert len(pos) == len(nodes)
    for p, d in edges:
        assert pos[p] < pos[d]  # every prerequisite comes first
    ls = dict(res["latest_start"])
    durations = {i: d for i, d, _ in nodes}
    for p, d in edges:
        if p in ls and d in ls:
            assert ls[p] + durations[p] <= ls[d]  # prerequisite finishes before dependent's latest start
