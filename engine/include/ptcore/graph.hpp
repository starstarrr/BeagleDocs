// SPDX-License-Identifier: MIT
#pragma once
#include <cstdint>
#include <optional>
#include <string>
#include <utility>
#include <vector>

namespace ptcore {

using NodeId = std::int64_t;

struct Obligation {
  NodeId id;
  std::int64_t duration_days;          // work needed, >= 0
  std::optional<std::int64_t> due_day;  // day number (e.g. days since epoch), none = no own deadline
};

struct Conflict {
  std::string kind;           // "infeasible" | "order" | "overload"
  std::vector<NodeId> nodes;  // infeasible: [n]; order: [prerequisite, dependent]; overload: nodes in window
  std::int64_t value;         // infeasible: total float (< 0); order: days prerequisite is due after dependent; overload: total days
  std::int64_t day;           // infeasible: latest start; order: dependent due day; overload: window start
};

struct Analysis {
  std::vector<NodeId> order;                     // empty when cyclic
  std::vector<std::vector<NodeId>> cycles;       // each sorted ascending; list sorted by first id
  std::vector<std::pair<NodeId, std::int64_t>> latest_start;  // nodes with a bound, ascending id
  std::vector<std::pair<NodeId, std::int64_t>> slack;         // total float: latest_start - earliest_start, ascending id
  std::vector<NodeId> critical_path;
  std::vector<Conflict> conflicts;
};

// edges are (prerequisite, dependent): the prerequisite must finish before the dependent starts.
// window_days <= 0 disables overload detection.
Analysis analyze(const std::vector<Obligation>& nodes, const std::vector<std::pair<NodeId, NodeId>>& edges,
                 std::int64_t today, std::int64_t window_days, std::int64_t capacity_days);

}  // namespace ptcore
