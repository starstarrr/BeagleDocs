// SPDX-License-Identifier: MIT
#pragma once
#include <cstddef>
#include <unordered_map>
#include <vector>

#include "ptcore/bm25.hpp"

namespace ptcore {

// Exact cosine-similarity index. Vectors are stored L2-normalized as float32 in one contiguous
// row-major buffer; dot products accumulate in double so results are reproducible.
class VectorIndex {
 public:
  explicit VectorIndex(std::size_t dim);

  void add(DocId id, const std::vector<float>& vec);  // replaces an existing id
  bool remove(DocId id);
  [[nodiscard]] std::vector<Scored> search(const std::vector<float>& query, std::size_t k) const;

  // Maximal marginal relevance over `ids` (ids missing from the index are skipped).
  // Picks argmax lambda * relevance[i] - (1 - lambda) * max_sim(i, selected), ties -> smaller id.
  [[nodiscard]] std::vector<DocId> mmr(const std::vector<DocId>& ids, const std::vector<double>& relevance,
                                       double lambda, std::size_t k) const;

  [[nodiscard]] double similarity(DocId a, DocId b) const;
  [[nodiscard]] std::size_t size() const noexcept { return ids_.size(); }
  [[nodiscard]] std::size_t dim() const noexcept { return dim_; }

 private:
  [[nodiscard]] std::vector<float> normalized(const std::vector<float>& vec) const;
  [[nodiscard]] double dot_row(std::size_t row, const float* q) const noexcept;

  std::size_t dim_;
  std::vector<float> data_;
  std::vector<DocId> ids_;
  std::unordered_map<DocId, std::size_t> row_of_;
};

}  // namespace ptcore
