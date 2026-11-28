"""Obligation dependency analysis matching engine/src/graph.cpp."""

from __future__ import annotations

import heapq
from typing import Any

NodeSpec = tuple[int, int, int | None]


def _tarjan(adj: list[list[int]]) -> list[list[int]]:
    n = len(adj)
    index = [-1] * n
    low = [0] * n
    on_stack = [False] * n
    stack: list[int] = []
    sccs: list[list[int]] = []
    counter = 0
    for root in range(n):
        if index[root] != -1:
            continue
        call: list[list[int]] = [[root, 0]]
        index[root] = low[root] = counter
        counter += 1
        stack.append(root)
        on_stack[root] = True
        while call:
            frame = call[-1]
            v, pos = frame
            if pos < len(adj[v]):
                w = adj[v][pos]
                frame[1] += 1
                if index[w] == -1:
                    index[w] = low[w] = counter
                    counter += 1
                    stack.append(w)
                    on_stack[w] = True
                    call.append([w, 0])
                elif on_stack[w]:
                    low[v] = min(low[v], index[w])
            else:
                call.pop()
                if call:
                    parent = call[-1][0]
                    low[parent] = min(low[parent], low[v])
                if low[v] == index[v]:
                    comp: list[int] = []
                    while True:
                        w = stack.pop()
                        on_stack[w] = False
                        comp.append(w)
                        if w == v:
                            break
                    sccs.append(comp)
    return sccs


def analyze(
    nodes: list[NodeSpec],
    edges: list[tuple[int, int]],
    today: int,
    window_days: int = 7,
    capacity_days: int = 5,
) -> dict[str, Any]:
    srt = sorted(nodes, key=lambda x: x[0])
    n = len(srt)
    idx: dict[int, int] = {}
    for i, (node_id, duration, _due) in enumerate(srt):
        if duration < 0:
            raise ValueError("duration must be >= 0")
        if node_id in idx:
            raise ValueError("duplicate node id")
        idx[node_id] = i
    e_set: set[tuple[int, int]] = set()
    for p, d in edges:
        if p not in idx or d not in idx:
            raise ValueError("edge references unknown node")
        e_set.add((idx[p], idx[d]))
    e = sorted(e_set)
    out_adj: list[list[int]] = [[] for _ in range(n)]
    in_adj: list[list[int]] = [[] for _ in range(n)]
    for p, d in e:
        out_adj[p].append(d)
        in_adj[d].append(p)
    ids = [s[0] for s in srt]
    dur = [s[1] for s in srt]
    due = [s[2] for s in srt]

    result: dict[str, Any] = {
        "order": [],
        "cycles": [],
        "latest_start": [],
        "slack": [],
        "critical_path": [],
        "conflicts": [],
    }

    overload: list[dict[str, Any]] = []
    if window_days > 0:
        dated = sorted((i for i in range(n) if due[i] is not None), key=lambda i: due[i])  # type: ignore[arg-type,return-value]
        last: list[int] = []
        lo = 0
        while lo < len(dated):
            start = due[dated[lo]]
            assert start is not None
            total = 0
            members: list[int] = []
            j = lo
            while j < len(dated) and due[dated[j]] <= start + window_days - 1:  # type: ignore[operator]
                total += dur[dated[j]]
                members.append(ids[dated[j]])
                j += 1
            members.sort()
            subset = set(members) <= set(last)
            if total > capacity_days and not (subset and last):
                overload.append({"kind": "overload", "nodes": members, "value": total, "day": start})
                last = members
            while lo < len(dated) and due[dated[lo]] == start:
                lo += 1

    cycles = []
    for comp in _tarjan(out_adj):
        if len(comp) > 1 or (len(comp) == 1 and comp[0] in out_adj[comp[0]]):
            cycles.append(sorted(ids[i] for i in comp))
    cycles.sort()
    result["cycles"] = cycles
    if cycles:
        result["conflicts"] = overload
        return result

    indeg = [0] * n
    for _p, d in e:
        indeg[d] += 1
    ready = [i for i in range(n) if indeg[i] == 0]
    heapq.heapify(ready)
    order: list[int] = []
    while ready:
        v = heapq.heappop(ready)
        order.append(v)
        for w in out_adj[v]:
            indeg[w] -= 1
            if indeg[w] == 0:
                heapq.heappush(ready, w)
    result["order"] = [ids[v] for v in order]

    es = [today] * n
    for v in order:
        for p in in_adj[v]:
            es[v] = max(es[v], es[p] + dur[p])

    ls: list[int | None] = [None] * n
    for v in reversed(order):
        lf = due[v]
        for d in out_adj[v]:
            ld = ls[d]
            if ld is not None:
                lf = ld if lf is None else min(lf, ld)
        if lf is not None:
            ls[v] = lf - dur[v]
    for i in range(n):
        li = ls[i]
        if li is None:
            continue
        result["latest_start"].append((ids[i], li))
        result["slack"].append((ids[i], li - es[i]))

    conflicts: list[dict[str, Any]] = []
    for i in range(n):
        li = ls[i]
        if li is not None and li < es[i]:
            conflicts.append({"kind": "infeasible", "nodes": [ids[i]], "value": li - es[i], "day": li})
    for p, d in e:
        dp, dd = due[p], due[d]
        if dp is not None and dd is not None and dp > dd:
            conflicts.append({"kind": "order", "nodes": [ids[p], ids[d]], "value": dp - dd, "day": dd})
    conflicts.extend(overload)
    result["conflicts"] = conflicts

    if result["slack"]:
        floats = {i: li - es[i] for i in range(n) if (li := ls[i]) is not None}
        min_float = min(floats.values())
        critical = [i in floats and floats[i] == min_float for i in range(n)]
        best = [0] * n
        prev: list[int | None] = [None] * n
        for v in order:
            if not critical[v]:
                continue
            bp: int | None = None
            for p in in_adj[v]:
                if critical[p] and es[p] + dur[p] == es[v] and (bp is None or best[p] > best[bp]):
                    bp = p
            best[v] = dur[v] + (0 if bp is None else best[bp])
            prev[v] = bp
        end: int | None = None
        for i in range(n):
            if critical[i] and (end is None or best[i] > best[end]):
                end = i
        path: list[int] = []
        cur = end
        while cur is not None:
            path.append(ids[cur])
            cur = prev[cur]
        result["critical_path"] = path[::-1]
    return result
