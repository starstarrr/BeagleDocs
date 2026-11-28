"""BM25, vector index, RRF and SimHash matching engine/src/*.cpp operation order."""

from __future__ import annotations

import math
from array import array
from collections import Counter

from .tokenize import tokenize

Scored = tuple[int, float]


def _top_k(items: list[Scored], k: int) -> list[Scored]:
    items.sort(key=lambda x: (-x[1], x[0]))
    return items[:k]


class Bm25Index:
    def __init__(self, k1: float = 1.2, b: float = 0.75) -> None:
        self._k1 = k1
        self._b = b
        self._total_len = 0
        self._postings: dict[str, dict[int, int]] = {}
        self._doc_terms: dict[int, Counter[str]] = {}
        self._doc_len: dict[int, int] = {}

    def add(self, id: int, text: str) -> None:  # noqa: A002 - mirrors C++ API
        self.remove(id)
        tokens = tokenize(text)
        tf = Counter(tokens)
        for term, count in tf.items():
            self._postings.setdefault(term, {})[id] = count
        self._doc_len[id] = len(tokens)
        self._total_len += len(tokens)
        self._doc_terms[id] = tf

    def remove(self, id: int) -> bool:  # noqa: A002
        tf = self._doc_terms.pop(id, None)
        if tf is None:
            return False
        for term in tf:
            p = self._postings.get(term)
            if p is None:
                continue
            p.pop(id, None)
            if not p:
                del self._postings[term]
        self._total_len -= self._doc_len.pop(id)
        return True

    def search(self, query: str, k: int) -> list[Scored]:
        n = len(self._doc_terms)
        if n == 0 or k == 0:
            return []
        avgdl = self._total_len / n
        acc: dict[int, float] = {}
        for term in sorted(set(tokenize(query)), key=lambda t: t.encode("utf-8")):
            p = self._postings.get(term)
            if p is None:
                continue
            df = float(len(p))
            idf = math.log(1.0 + (n - df + 0.5) / (df + 0.5))
            for doc_id, tf_raw in p.items():
                tf = float(tf_raw)
                dl = float(self._doc_len[doc_id])
                norm = (1.0 - self._b + self._b * dl / avgdl) if avgdl > 0.0 else 1.0
                acc[doc_id] = acc.get(doc_id, 0.0) + idf * (tf * (self._k1 + 1.0)) / (tf + self._k1 * norm)
        return _top_k(list(acc.items()), k)

    def __len__(self) -> int:
        return len(self._doc_terms)


class VectorIndex:
    def __init__(self, dim: int) -> None:
        if dim <= 0:
            raise ValueError("dimension must be positive")
        self._dim = dim
        self._rows: dict[int, array[float]] = {}

    @property
    def dim(self) -> int:
        return self._dim

    def _normalized(self, vec: list[float]) -> array[float]:
        if len(vec) != self._dim:
            raise ValueError("vector dimension mismatch")
        f32 = array("f", vec)
        sq = 0.0
        for x in f32:
            sq += x * x
        norm = math.sqrt(sq)
        if not (norm > 0.0) or not math.isfinite(norm):
            raise ValueError("vector must have finite non-zero norm")
        return array("f", [x / norm for x in f32])

    @staticmethod
    def _dot(a: array[float], b: array[float]) -> float:
        s = 0.0
        for x, y in zip(a, b, strict=True):
            s += x * y
        return s

    def add(self, id: int, vector: list[float]) -> None:  # noqa: A002
        self._rows[id] = self._normalized(vector)

    def remove(self, id: int) -> bool:  # noqa: A002
        return self._rows.pop(id, None) is not None

    def search(self, vector: list[float], k: int) -> list[Scored]:
        q = self._normalized(vector)
        return _top_k([(i, self._dot(r, q)) for i, r in self._rows.items()], k)

    def similarity(self, a: int, b: int) -> float:
        if a not in self._rows or b not in self._rows:
            raise ValueError("unknown id")
        return self._dot(self._rows[a], self._rows[b])

    def mmr(self, ids: list[int], relevance: list[float], lambda_: float, k: int) -> list[int]:
        if len(ids) != len(relevance):
            raise ValueError("ids and relevance differ in length")
        pool = [i for i in range(len(ids)) if ids[i] in self._rows]
        selected: list[int] = []
        max_sim = [-math.inf] * len(ids)
        used = [False] * len(ids)
        while len(selected) < k and len(selected) < len(pool):
            best = -1
            best_score = -math.inf
            for i in pool:
                if used[i]:
                    continue
                penalty = 0.0 if not selected else max_sim[i]
                score = lambda_ * relevance[i] - (1.0 - lambda_) * penalty
                if best == -1 or score > best_score or (score == best_score and ids[i] < ids[best]):
                    best, best_score = i, score
            used[best] = True
            selected.append(ids[best])
            for i in pool:
                if not used[i]:
                    max_sim[i] = max(max_sim[i], self.similarity(ids[i], ids[best]))
        return selected

    def __len__(self) -> int:
        return len(self._rows)


def rrf(lists: list[list[int]], k_const: float = 60.0) -> list[Scored]:
    acc: dict[int, float] = {}
    for lst in lists:
        seen: set[int] = set()
        rank = 0.0
        for doc_id in lst:
            if doc_id in seen:
                continue
            seen.add(doc_id)
            rank += 1.0
            acc[doc_id] = acc.get(doc_id, 0.0) + 1.0 / (k_const + rank)
    return _top_k(list(acc.items()), len(acc))


_FNV_OFFSET = 14695981039346656037
_FNV_PRIME = 1099511628211
_MASK = (1 << 64) - 1


def fnv1a64(s: bytes) -> int:
    h = _FNV_OFFSET
    for c in s:
        h ^= c
        h = (h * _FNV_PRIME) & _MASK
    return h


def simhash(text: str) -> int:
    tokens = tokenize(text)
    if not tokens:
        return 0
    if len(tokens) < 3:
        shingles = [" ".join(tokens)]
    else:
        shingles = [f"{tokens[i]} {tokens[i + 1]} {tokens[i + 2]}" for i in range(len(tokens) - 2)]
    votes = [0] * 64
    for sh in shingles:
        h = fnv1a64(sh.encode("utf-8", "surrogatepass"))
        for bit in range(64):
            votes[bit] += 1 if (h >> bit) & 1 else -1
    fp = 0
    for bit in range(64):
        if votes[bit] > 0:
            fp |= 1 << bit
    return fp


def hamming(a: int, b: int) -> int:
    return (a ^ b).bit_count()
