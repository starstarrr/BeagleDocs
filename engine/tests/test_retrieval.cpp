#include <gtest/gtest.h>

#include <cmath>
#include <stdexcept>

#include "ptcore/bm25.hpp"
#include "ptcore/fusion.hpp"
#include "ptcore/vector_index.hpp"

using namespace ptcore;

TEST(Bm25, RanksExactKeywordFirst) {
  Bm25Index idx;
  idx.add(1, "Scholarship application due March 1");
  idx.add(2, "Co-op work term starts in January");
  idx.add(3, "Submit transcripts with the scholarship form");
  const auto res = idx.search("scholarship deadline", 10);
  ASSERT_EQ(res.size(), 2u);
  EXPECT_TRUE(res[0].first == 1 || res[0].first == 3);
  EXPECT_GT(res[0].second, 0.0);
}

TEST(Bm25, RemoveAndReplace) {
  Bm25Index idx;
  idx.add(1, "alpha beta");
  idx.add(2, "beta gamma");
  EXPECT_TRUE(idx.remove(1));
  EXPECT_FALSE(idx.remove(1));
  auto res = idx.search("alpha", 5);
  EXPECT_TRUE(res.empty());
  idx.add(2, "alpha");  // replace
  res = idx.search("gamma", 5);
  EXPECT_TRUE(res.empty());
  EXPECT_EQ(idx.search("alpha", 5).at(0).first, 2);
  EXPECT_EQ(idx.size(), 1u);
}

TEST(Bm25, UnknownQueryIsEmpty) {
  Bm25Index idx;
  idx.add(1, "hello");
  EXPECT_TRUE(idx.search("zzz", 3).empty());
  EXPECT_TRUE(Bm25Index().search("hello", 3).empty());
}

TEST(VectorIndexTest, CosineTopKAndTies) {
  VectorIndex idx(2);
  idx.add(10, {1.0f, 0.0f});
  idx.add(5, {2.0f, 0.0f});  // same direction as 10 -> tie broken by smaller id
  idx.add(7, {0.0f, 1.0f});
  const auto res = idx.search({3.0f, 0.0f}, 2);
  ASSERT_EQ(res.size(), 2u);
  EXPECT_EQ(res[0].first, 5);
  EXPECT_EQ(res[1].first, 10);
  EXPECT_NEAR(res[0].second, 1.0, 1e-6);
}

TEST(VectorIndexTest, RejectsBadVectors) {
  VectorIndex idx(3);
  EXPECT_THROW(idx.add(1, {1.0f, 2.0f}), std::invalid_argument);
  EXPECT_THROW(idx.add(1, {0.0f, 0.0f, 0.0f}), std::invalid_argument);
  EXPECT_THROW(VectorIndex(0), std::invalid_argument);
}

TEST(VectorIndexTest, RemoveSwapsLastRow) {
  VectorIndex idx(2);
  idx.add(1, {1.0f, 0.0f});
  idx.add(2, {0.0f, 1.0f});
  idx.add(3, {1.0f, 1.0f});
  EXPECT_TRUE(idx.remove(1));
  EXPECT_EQ(idx.size(), 2u);
  EXPECT_NEAR(idx.similarity(3, 3), 1.0, 1e-6);
  EXPECT_EQ(idx.search({0.0f, 1.0f}, 1).at(0).first, 2);
}

TEST(VectorIndexTest, MmrPrefersDiversity) {
  VectorIndex idx(2);
  idx.add(1, {1.0f, 0.0f});
  idx.add(2, {0.99f, 0.01f});  // near-duplicate of 1
  idx.add(3, {0.0f, 1.0f});
  const auto picked = idx.mmr({1, 2, 3}, {0.9, 0.89, 0.5}, 0.5, 2);
  ASSERT_EQ(picked.size(), 2u);
  EXPECT_EQ(picked[0], 1);
  EXPECT_EQ(picked[1], 3);
}

TEST(Fusion, RrfCombinesLists) {
  const auto fused = rrf({{1, 2, 3}, {3, 1}});
  ASSERT_EQ(fused.size(), 3u);
  EXPECT_EQ(fused[0].first, 1);  // 1/61 + 1/62
  EXPECT_EQ(fused[1].first, 3);  // 1/63 + 1/61
  EXPECT_NEAR(fused[0].second, 1.0 / 61 + 1.0 / 62, 1e-12);
}

TEST(Fusion, SimhashNearDuplicates) {
  const auto a = simhash("Your scholarship application must be submitted before March 1 2027 at noon");
  const auto b = simhash("Your scholarship application must be submitted before March 1 2027 at 12 noon");
  const auto c = simhash("The lease renews automatically unless you give sixty days written notice");
  EXPECT_LT(hamming(a, b), hamming(a, c));
  EXPECT_EQ(simhash(""), 0u);
  EXPECT_EQ(fnv1a64(""), 14695981039346656037ULL);
}
