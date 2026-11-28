// SPDX-License-Identifier: MIT
#pragma once
#include <cstdint>
#include <string>
#include <string_view>
#include <unordered_map>
#include <utility>
#include <vector>

namespace ptcore {

using DocId = std::int64_t;
using Scored = std::pair<DocId, double>;

// Okapi BM25 (k1 = 1.2, b = 0.75, idf = ln(1 + (N - df + 0.5) / (df + 0.5))).
// Query terms are de-duplicated and scored in sorted order so results are reproducible bit-for-bit.
class Bm25Index {
 public:
  explicit Bm25Index(double k1 = 1.2, double b = 0.75);

  void add(DocId id, std::string_view text);  // replaces an existing id
  bool remove(DocId id);
  [[nodiscard]] std::vector<Scored> search(std::string_view query, std::size_t k) const;
  [[nodiscard]] std::size_t size() const noexcept { return doc_terms_.size(); }

 private:
  double k1_;
  double b_;
  std::uint64_t total_len_ = 0;
  std::unordered_map<std::string, std::unordered_map<DocId, std::uint32_t>> postings_;
  std::unordered_map<DocId, std::unordered_map<std::string, std::uint32_t>> doc_terms_;
  std::unordered_map<DocId, std::uint32_t> doc_len_;
};

// Sorts by descending score, then ascending id, and keeps the first k.
void top_k(std::vector<Scored>& items, std::size_t k);

}  // namespace ptcore
