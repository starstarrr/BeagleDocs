// SPDX-License-Identifier: MIT
#include "ptcore/bm25.hpp"

#include <algorithm>
#include <cmath>
#include <set>

#include "ptcore/tokenize.hpp"

namespace ptcore {

void top_k(std::vector<Scored>& items, std::size_t k) {
  const auto better = [](const Scored& a, const Scored& b) {
    return a.second != b.second ? a.second > b.second : a.first < b.first;
  };
  if (k < items.size()) {
    std::partial_sort(items.begin(), items.begin() + static_cast<std::ptrdiff_t>(k), items.end(), better);
    items.resize(k);
  } else {
    std::sort(items.begin(), items.end(), better);
  }
}

Bm25Index::Bm25Index(double k1, double b) : k1_(k1), b_(b) {}

void Bm25Index::add(DocId id, std::string_view text) {
  remove(id);
  std::unordered_map<std::string, std::uint32_t> tf;
  const auto tokens = tokenize(text);
  for (const auto& t : tokens) ++tf[t];
  for (const auto& [term, count] : tf) postings_[term][id] = count;
  doc_len_[id] = static_cast<std::uint32_t>(tokens.size());
  total_len_ += tokens.size();
  doc_terms_[id] = std::move(tf);
}

bool Bm25Index::remove(DocId id) {
  auto it = doc_terms_.find(id);
  if (it == doc_terms_.end()) return false;
  for (const auto& [term, _] : it->second) {
    auto p = postings_.find(term);
    if (p == postings_.end()) continue;
    p->second.erase(id);
    if (p->second.empty()) postings_.erase(p);
  }
  total_len_ -= doc_len_[id];
  doc_len_.erase(id);
  doc_terms_.erase(it);
  return true;
}

std::vector<Scored> Bm25Index::search(std::string_view query, std::size_t k) const {
  std::vector<Scored> out;
  const std::size_t n = doc_terms_.size();
  if (n == 0 || k == 0) return out;
  const auto tokens = tokenize(query);
  const std::set<std::string> unique(tokens.begin(), tokens.end());  // sorted, de-duplicated
  const double avgdl = static_cast<double>(total_len_) / static_cast<double>(n);
  std::unordered_map<DocId, double> acc;
  for (const auto& term : unique) {
    const auto p = postings_.find(term);
    if (p == postings_.end()) continue;
    const double df = static_cast<double>(p->second.size());
    const double idf = std::log(1.0 + (static_cast<double>(n) - df + 0.5) / (df + 0.5));
    for (const auto& [id, tf_raw] : p->second) {
      const double tf = static_cast<double>(tf_raw);
      const double dl = static_cast<double>(doc_len_.at(id));
      const double norm = avgdl > 0.0 ? (1.0 - b_ + b_ * dl / avgdl) : 1.0;
      acc[id] += idf * (tf * (k1_ + 1.0)) / (tf + k1_ * norm);
    }
  }
  out.reserve(acc.size());
  for (const auto& [id, s] : acc) out.emplace_back(id, s);
  top_k(out, k);
  return out;
}

}  // namespace ptcore
