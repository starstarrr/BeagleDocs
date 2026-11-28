// SPDX-License-Identifier: MIT
#include "ptcore/graph.hpp"

#include <algorithm>
#include <functional>
#include <limits>
#include <queue>
#include <stdexcept>
#include <unordered_map>

namespace ptcore {
namespace {

// Iterative Tarjan SCC (no recursion, safe for long dependency chains).
std::vector<std::vector<std::size_t>> tarjan(const std::vector<std::vector<std::size_t>>& adj) {
  const std::size_t n = adj.size();
  constexpr std::size_t kUnvisited = std::numeric_limits<std::size_t>::max();
  std::vector<std::size_t> index(n, kUnvisited), low(n, 0);
  std::vector<bool> on_stack(n, false);
  std::vector<std::size_t> stack;
  std::vector<std::vector<std::size_t>> sccs;
  std::size_t counter = 0;
  for (std::size_t root = 0; root < n; ++root) {
    if (index[root] != kUnvisited) continue;
    std::vector<std::pair<std::size_t, std::size_t>> call;  // (node, next edge position)
    call.emplace_back(root, 0);
    index[root] = low[root] = counter++;
    stack.push_back(root);
    on_stack[root] = true;
    while (!call.empty()) {
      auto& [v, pos] = call.back();
      if (pos < adj[v].size()) {
        const std::size_t w = adj[v][pos++];
        if (index[w] == kUnvisited) {
          index[w] = low[w] = counter++;
          stack.push_back(w);
          on_stack[w] = true;
          call.emplace_back(w, 0);
        } else if (on_stack[w]) {
          low[v] = std::min(low[v], index[w]);
        }
      } else {
        const std::size_t done = v;
        call.pop_back();
        if (!call.empty()) low[call.back().first] = std::min(low[call.back().first], low[done]);
        if (low[done] == index[done]) {
          std::vector<std::size_t> comp;
          std::size_t w = 0;
          do {
            w = stack.back();
            stack.pop_back();
            on_stack[w] = false;
            comp.push_back(w);
          } while (w != done);
          sccs.push_back(std::move(comp));
        }
      }
    }
  }
  return sccs;
}

}  // namespace

Analysis analyze(const std::vector<Obligation>& nodes, const std::vector<std::pair<NodeId, NodeId>>& edges,
                 std::int64_t today, std::int64_t window_days, std::int64_t capacity_days) {
  // Index nodes by ascending id so every tie-break below is "smaller id first".
  std::vector<Obligation> sorted = nodes;
  std::sort(sorted.begin(), sorted.end(), [](const Obligation& a, const Obligation& b) { return a.id < b.id; });
  const std::size_t n = sorted.size();
  std::unordered_map<NodeId, std::size_t> idx;
  for (std::size_t i = 0; i < n; ++i) {
    if (sorted[i].duration_days < 0) throw std::invalid_argument("duration must be >= 0");
    if (!idx.emplace(sorted[i].id, i).second) throw std::invalid_argument("duplicate node id");
  }
  std::vector<std::pair<std::size_t, std::size_t>> e;
  e.reserve(edges.size());
  for (const auto& [p, d] : edges) {
    const auto ip = idx.find(p);
    const auto id = idx.find(d);
    if (ip == idx.end() || id == idx.end()) throw std::invalid_argument("edge references unknown node");
    e.emplace_back(ip->second, id->second);
  }
  std::sort(e.begin(), e.end());
  e.erase(std::unique(e.begin(), e.end()), e.end());
  std::vector<std::vector<std::size_t>> out_adj(n), in_adj(n);
  for (const auto& [p, d] : e) {
    out_adj[p].push_back(d);
    in_adj[d].push_back(p);
  }

  Analysis result;

  // Overload windows do not need an acyclic graph.
  std::vector<Conflict> overload;
  if (window_days > 0) {
    std::vector<std::size_t> dated;
    for (std::size_t i = 0; i < n; ++i)
      if (sorted[i].due_day) dated.push_back(i);
    std::stable_sort(dated.begin(), dated.end(),
                     [&](std::size_t a, std::size_t b) { return *sorted[a].due_day < *sorted[b].due_day; });
    std::vector<NodeId> last_reported;
    std::size_t lo = 0;
    while (lo < dated.size()) {
      const std::int64_t start = *sorted[dated[lo]].due_day;
      std::int64_t total = 0;
      std::vector<NodeId> members;
      for (std::size_t j = lo; j < dated.size() && *sorted[dated[j]].due_day <= start + window_days - 1; ++j) {
        total += sorted[dated[j]].duration_days;
        members.push_back(sorted[dated[j]].id);
      }
      std::sort(members.begin(), members.end());
      const bool subset = std::includes(last_reported.begin(), last_reported.end(), members.begin(), members.end());
      if (total > capacity_days && !(subset && !last_reported.empty())) {
        overload.push_back({"overload", members, total, start});
        last_reported = members;
      }
      while (lo < dated.size() && *sorted[dated[lo]].due_day == start) ++lo;  // next distinct day
    }
  }

  // Cycles.
  for (auto& comp : tarjan(out_adj)) {
    const bool self_loop = comp.size() == 1 &&
                           std::find(out_adj[comp[0]].begin(), out_adj[comp[0]].end(), comp[0]) != out_adj[comp[0]].end();
    if (comp.size() > 1 || self_loop) {
      std::vector<NodeId> ids;
      for (const std::size_t i : comp) ids.push_back(sorted[i].id);
      std::sort(ids.begin(), ids.end());
      result.cycles.push_back(std::move(ids));
    }
  }
  std::sort(result.cycles.begin(), result.cycles.end());
  if (!result.cycles.empty()) {
    result.conflicts = std::move(overload);
    return result;
  }

  // Kahn's algorithm, smallest ready id first.
  std::vector<std::size_t> indeg(n, 0);
  for (const auto& [p, d] : e) ++indeg[d];
  std::priority_queue<std::size_t, std::vector<std::size_t>, std::greater<>> ready;
  for (std::size_t i = 0; i < n; ++i)
    if (indeg[i] == 0) ready.push(i);
  std::vector<std::size_t> order;
  while (!ready.empty()) {
    const std::size_t v = ready.top();
    ready.pop();
    order.push_back(v);
    for (const std::size_t w : out_adj[v])
      if (--indeg[w] == 0) ready.push(w);
  }
  for (const std::size_t v : order) result.order.push_back(sorted[v].id);

  // Forward pass: earliest start = max(today, earliest finish of every prerequisite).
  std::vector<std::int64_t> es(n, today);
  for (const std::size_t v : order)
    for (const std::size_t p : in_adj[v]) es[v] = std::max(es[v], es[p] + sorted[p].duration_days);

  // Backward pass: latest finish = min(own due, latest start of each dependent).
  std::vector<std::optional<std::int64_t>> ls(n);
  for (auto it = order.rbegin(); it != order.rend(); ++it) {
    const std::size_t v = *it;
    std::optional<std::int64_t> lf = sorted[v].due_day;
    for (const std::size_t d : out_adj[v])
      if (ls[d]) lf = lf ? std::min(*lf, *ls[d]) : *ls[d];
    if (lf) ls[v] = *lf - sorted[v].duration_days;
  }
  for (std::size_t i = 0; i < n; ++i) {
    if (!ls[i]) continue;
    result.latest_start.emplace_back(sorted[i].id, *ls[i]);
    result.slack.emplace_back(sorted[i].id, *ls[i] - es[i]);  // total float
  }

  // Conflicts: infeasible (ascending id), then order (sorted edges), then overload.
  for (std::size_t i = 0; i < n; ++i)
    if (ls[i] && *ls[i] < es[i]) result.conflicts.push_back({"infeasible", {sorted[i].id}, *ls[i] - es[i], *ls[i]});
  for (const auto& [p, d] : e) {
    const auto& dp = sorted[p].due_day;
    const auto& dd = sorted[d].due_day;
    if (dp && dd && *dp > *dd) result.conflicts.push_back({"order", {sorted[p].id, sorted[d].id}, *dp - *dd, *dd});
  }
  for (auto& c : overload) result.conflicts.push_back(std::move(c));

  // Critical path: among nodes with minimum total float, follow driving prerequisites
  // (es[p] + duration[p] == es[v]) and keep the longest-duration chain.
  if (!result.slack.empty()) {
    std::int64_t min_float = std::numeric_limits<std::int64_t>::max();
    for (std::size_t i = 0; i < n; ++i)
      if (ls[i]) min_float = std::min(min_float, *ls[i] - es[i]);
    std::vector<bool> critical(n, false);
    for (std::size_t i = 0; i < n; ++i) critical[i] = ls[i] && (*ls[i] - es[i]) == min_float;
    constexpr std::size_t kNone = std::numeric_limits<std::size_t>::max();
    std::vector<std::int64_t> best(n, 0);
    std::vector<std::size_t> prev(n, kNone);
    for (const std::size_t v : order) {
      if (!critical[v]) continue;
      std::size_t bp = kNone;
      for (const std::size_t p : in_adj[v])  // ascending, so ties keep the smaller id
        if (critical[p] && es[p] + sorted[p].duration_days == es[v] && (bp == kNone || best[p] > best[bp])) bp = p;
      best[v] = sorted[v].duration_days + (bp == kNone ? 0 : best[bp]);
      prev[v] = bp;
    }
    std::size_t end = kNone;
    for (std::size_t i = 0; i < n; ++i)
      if (critical[i] && (end == kNone || best[i] > best[end])) end = i;
    std::vector<NodeId> path;
    for (std::size_t v = end; v != kNone; v = prev[v]) path.push_back(sorted[v].id);
    std::reverse(path.begin(), path.end());
    result.critical_path = std::move(path);
  }
  return result;
}

}  // namespace ptcore
