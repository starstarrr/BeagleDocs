#include <gtest/gtest.h>

#include <stdexcept>

#include "ptcore/graph.hpp"

using namespace ptcore;

TEST(Graph, TopologicalOrderSmallestIdFirst) {
  const auto a = analyze({{3, 1, std::nullopt}, {1, 1, std::nullopt}, {2, 1, std::nullopt}}, {{1, 3}}, 0, 0, 0);
  EXPECT_EQ(a.order, (std::vector<NodeId>{1, 2, 3}));
  EXPECT_TRUE(a.cycles.empty());
  EXPECT_TRUE(a.slack.empty());  // nothing is bounded
}

TEST(Graph, DetectsCyclesAndSelfLoops) {
  const auto a = analyze({{1, 1, 10}, {2, 1, 10}, {3, 1, 10}, {4, 1, 10}}, {{1, 2}, {2, 1}, {4, 4}}, 0, 0, 0);
  EXPECT_TRUE(a.order.empty());
  ASSERT_EQ(a.cycles.size(), 2u);
  EXPECT_EQ(a.cycles[0], (std::vector<NodeId>{1, 2}));
  EXPECT_EQ(a.cycles[1], (std::vector<NodeId>{4}));
}

// Transcript request (3 days) -> scholarship application (2 days, due day 10).
TEST(Graph, BackwardPassFloatAndCriticalPath) {
  const auto a = analyze({{1, 3, std::nullopt}, {2, 2, 10}, {3, 1, 20}}, {{1, 2}}, 0, 0, 0);
  EXPECT_EQ(a.latest_start, (std::vector<std::pair<NodeId, std::int64_t>>{{1, 5}, {2, 8}, {3, 19}}));
  EXPECT_EQ(a.slack, (std::vector<std::pair<NodeId, std::int64_t>>{{1, 5}, {2, 5}, {3, 19}}));
  EXPECT_EQ(a.critical_path, (std::vector<NodeId>{1, 2}));
  EXPECT_TRUE(a.conflicts.empty());
}

TEST(Graph, InfeasibleWhenPrerequisiteWorkDoesNotFit) {
  // Reference letter needs 7 days, application due day 5: both are infeasible.
  const auto a = analyze({{1, 7, std::nullopt}, {2, 1, 5}}, {{1, 2}}, 0, 0, 0);
  ASSERT_EQ(a.conflicts.size(), 2u);
  EXPECT_EQ(a.conflicts[0].kind, "infeasible");
  EXPECT_EQ(a.conflicts[0].nodes, (std::vector<NodeId>{1}));
  EXPECT_EQ(a.conflicts[0].value, -3);
  EXPECT_EQ(a.conflicts[1].nodes, (std::vector<NodeId>{2}));
}

TEST(Graph, OrderConflict) {
  const auto a = analyze({{1, 0, 30}, {2, 0, 20}}, {{1, 2}}, 0, 0, 0);
  bool found = false;
  for (const auto& c : a.conflicts)
    if (c.kind == "order") {
      found = true;
      EXPECT_EQ(c.nodes, (std::vector<NodeId>{1, 2}));
      EXPECT_EQ(c.value, 10);
    }
  EXPECT_TRUE(found);
}

TEST(Graph, OverloadWindowsAreNotRepeatedForSubsets) {
  // capacity 3 days per 7-day window; three 2-day tasks due days 1, 3, 5 -> one overload report.
  const auto a = analyze({{1, 2, 1}, {2, 2, 3}, {3, 2, 5}}, {}, -100, 7, 3);
  int overloads = 0;
  for (const auto& c : a.conflicts)
    if (c.kind == "overload") {
      ++overloads;
      EXPECT_EQ(c.nodes, (std::vector<NodeId>{1, 2, 3}));
      EXPECT_EQ(c.value, 6);
      EXPECT_EQ(c.day, 1);
    }
  EXPECT_EQ(overloads, 1);
}

TEST(Graph, RejectsBadInput) {
  EXPECT_THROW(analyze({{1, -1, std::nullopt}}, {}, 0, 0, 0), std::invalid_argument);
  EXPECT_THROW(analyze({{1, 1, std::nullopt}, {1, 1, std::nullopt}}, {}, 0, 0, 0), std::invalid_argument);
  EXPECT_THROW(analyze({{1, 1, std::nullopt}}, {{1, 9}}, 0, 0, 0), std::invalid_argument);
}

TEST(Graph, LongChainDoesNotOverflowStack) {
  std::vector<Obligation> nodes;
  std::vector<std::pair<NodeId, NodeId>> edges;
  for (NodeId i = 0; i < 200000; ++i) {
    nodes.push_back({i, 0, std::nullopt});
    if (i > 0) edges.emplace_back(i - 1, i);
  }
  const auto a = analyze(nodes, edges, 0, 0, 0);
  EXPECT_EQ(a.order.size(), 200000u);
}
