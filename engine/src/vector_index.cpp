// SPDX-License-Identifier: MIT
#include "ptcore/vector_index.hpp"

#include <cmath>
#include <limits>
#include <stdexcept>

namespace ptcore {

VectorIndex::VectorIndex(std::size_t dim) : dim_(dim) {
  if (dim == 0) throw std::invalid_argument("dimension must be positive");
}

std::vector<float> VectorIndex::normalized(const std::vector<float>& vec) const {
  if (vec.size() != dim_) throw std::invalid_argument("vector dimension mismatch");
  double sq = 0.0;
  for (const float x : vec) sq += static_cast<double>(x) * static_cast<double>(x);
  const double norm = std::sqrt(sq);
  if (!(norm > 0.0) || !std::isfinite(norm)) throw std::invalid_argument("vector must have finite non-zero norm");
  std::vector<float> out(dim_);
  for (std::size_t i = 0; i < dim_; ++i) out[i] = static_cast<float>(static_cast<double>(vec[i]) / norm);
  return out;
}

double VectorIndex::dot_row(std::size_t row, const float* q) const noexcept {
  const float* r = data_.data() + row * dim_;
  double s = 0.0;
  for (std::size_t i = 0; i < dim_; ++i) s += static_cast<double>(r[i]) * static_cast<double>(q[i]);
  return s;
}

void VectorIndex::add(DocId id, const std::vector<float>& vec) {
  auto norm = normalized(vec);  // validate before mutating
  remove(id);
  row_of_[id] = ids_.size();
  ids_.push_back(id);
  data_.insert(data_.end(), norm.begin(), norm.end());
}

bool VectorIndex::remove(DocId id) {
  const auto it = row_of_.find(id);
  if (it == row_of_.end()) return false;
  const std::size_t row = it->second;
  const std::size_t last = ids_.size() - 1;
  if (row != last) {
    std::copy(data_.begin() + static_cast<std::ptrdiff_t>(last * dim_),
              data_.begin() + static_cast<std::ptrdiff_t>((last + 1) * dim_),
              data_.begin() + static_cast<std::ptrdiff_t>(row * dim_));
    ids_[row] = ids_[last];
    row_of_[ids_[row]] = row;
  }
  ids_.pop_back();
  data_.resize(ids_.size() * dim_);
  row_of_.erase(it);
  return true;
}

std::vector<Scored> VectorIndex::search(const std::vector<float>& query, std::size_t k) const {
  const auto q = normalized(query);
  std::vector<Scored> out;
  out.reserve(ids_.size());
  for (std::size_t row = 0; row < ids_.size(); ++row) out.emplace_back(ids_[row], dot_row(row, q.data()));
  top_k(out, k);
  return out;
}

double VectorIndex::similarity(DocId a, DocId b) const {
  const auto ia = row_of_.find(a);
  const auto ib = row_of_.find(b);
  if (ia == row_of_.end() || ib == row_of_.end()) throw std::invalid_argument("unknown id");
  return dot_row(ia->second, data_.data() + ib->second * dim_);
}

std::vector<DocId> VectorIndex::mmr(const std::vector<DocId>& ids, const std::vector<double>& relevance,
                                    double lambda, std::size_t k) const {
  if (ids.size() != relevance.size()) throw std::invalid_argument("ids and relevance differ in length");
  std::vector<std::size_t> pool;  // positions into ids that exist in the index
  for (std::size_t i = 0; i < ids.size(); ++i)
    if (row_of_.count(ids[i]) != 0U) pool.push_back(i);
  std::vector<DocId> selected;
  std::vector<double> max_sim(ids.size(), -std::numeric_limits<double>::infinity());
  std::vector<bool> used(ids.size(), false);
  while (selected.size() < k && selected.size() < pool.size()) {
    std::size_t best = ids.size();
    double best_score = -std::numeric_limits<double>::infinity();
    for (const std::size_t i : pool) {
      if (used[i]) continue;
      const double penalty = selected.empty() ? 0.0 : max_sim[i];
      const double score = lambda * relevance[i] - (1.0 - lambda) * penalty;
      if (best == ids.size() || score > best_score || (score == best_score && ids[i] < ids[best])) {
        best = i;
        best_score = score;
      }
    }
    used[best] = true;
    selected.push_back(ids[best]);
    for (const std::size_t i : pool)
      if (!used[i]) max_sim[i] = std::max(max_sim[i], similarity(ids[i], ids[best]));
  }
  return selected;
}

}  // namespace ptcore
