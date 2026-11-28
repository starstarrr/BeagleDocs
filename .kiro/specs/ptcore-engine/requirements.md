# Requirements: ptcore engine

## Introduction
`ptcore` is the C++20 compute core used by the Python service for retrieval and planning. It must be
fast, deterministic and exactly match a pure-Python reference implementation.

## Requirement 1: Lexical index (BM25)
**User story:** As the retrieval service, I want BM25 ranking over a workspace's chunks so keyword queries
(course codes, form numbers, names) find the exact passage.

1. WHEN documents are added with an integer id and text THEN the index SHALL tokenize text by lowercasing
   ASCII, keeping other non-ASCII letters inside words, splitting on ASCII/Latin-1/general/CJK punctuation
   and invalid UTF-8, and emitting each CJK ideograph, kana or Hangul syllable as its own token.
2. WHEN `search(query, k)` is called THEN the system SHALL return at most k `(id, score)` pairs ordered by
   descending BM25 score (k1 = 1.2, b = 0.75), ties broken by ascending id.
3. WHEN a document id is removed THEN subsequent searches SHALL NOT return it.
4. IF the query has no known tokens THEN the system SHALL return an empty list.

## Requirement 2: Vector index
1. WHEN vectors of dimension d are added THEN the index SHALL store L2-normalized copies.
2. WHEN `search(vector, k)` is called THEN the system SHALL return the top-k ids by cosine similarity,
   ties broken by ascending id.
3. IF a vector's dimension differs from the index dimension THEN the system SHALL raise an error.
4. IF a vector has zero norm THEN the system SHALL raise an error.

## Requirement 3: Fusion and diversity
1. WHEN several ranked lists are fused THEN the system SHALL use Reciprocal Rank Fusion with constant 60
   and return ids ordered by fused score, ties by ascending id.
2. WHEN MMR is requested with lambda λ THEN the system SHALL greedily select items maximizing
   λ·relevance − (1−λ)·max similarity to already-selected items.

## Requirement 4: Near-duplicate detection
1. WHEN a text is fingerprinted THEN the system SHALL return a 64-bit SimHash over word 3-shingles
   using FNV-1a 64 hashing.
2. WHEN two fingerprints are compared THEN the system SHALL return their Hamming distance.

## Requirement 5: Obligation dependency graph
**User story:** As the planner, I want to know the order, critical path and conflicts of a user's
obligations so I can warn before a deadline becomes impossible.

1. WHEN nodes (id, duration_days, due_day or none) and edges (prerequisite → dependent) are given THEN the
   system SHALL return a topological order (Kahn's algorithm, smallest id first among ready nodes).
2. IF the graph has a cycle THEN the system SHALL report every strongly connected component with more than
   one node (or a self-loop) and SHALL NOT return a topological order.
3. WHEN the graph is acyclic THEN the system SHALL compute each node's earliest start (forward pass from
   `today`), latest start (backward pass from due days) and total float = latest start − earliest start.
4. WHEN a node's total float is negative THEN the system SHALL report an `infeasible` conflict for that node.
5. WHEN a prerequisite has an explicit due day later than a dependent's due day THEN the system SHALL
   report an `order` conflict for that edge.
6. WHEN the total duration of obligations due inside any window of `window_days` exceeds `capacity_days`
   THEN the system SHALL report an `overload` conflict for that window.
7. The system SHALL return the critical path: the longest-duration chain of driving prerequisites through
   nodes with minimum total float.

## Requirement 6: Bindings and parity
1. The library SHALL be importable from Python as `ptcore` and release the GIL during searches.
3. Floating-point results SHALL be bit-identical across platforms (no FMA contraction).
2. For every function above, outputs SHALL equal the Python reference for the same inputs (property tests).
