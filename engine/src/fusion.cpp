// SPDX-License-Identifier: MIT
#include "ptcore/fusion.hpp"

#include <array>
#include <bit>
#include <string>
#include <unordered_map>
#include <unordered_set>

#include "ptcore/tokenize.hpp"

namespace ptcore {

std::vector<Scored> rrf(const std::vector<std::vector<DocId>>& lists, double k_const) {
  std::unordered_map<DocId, double> acc;
  for (const auto& list : lists) {
    std::unordered_set<DocId> seen;
    double rank = 0.0;
    for (const DocId id : list) {
      if (!seen.insert(id).second) continue;
      rank += 1.0;
      acc[id] += 1.0 / (k_const + rank);
    }
  }
  std::vector<Scored> out(acc.begin(), acc.end());
  top_k(out, out.size());
  return out;
}

std::uint64_t fnv1a64(std::string_view s) noexcept {
  std::uint64_t h = 14695981039346656037ULL;
  for (const char c : s) {
    h ^= static_cast<unsigned char>(c);
    h *= 1099511628211ULL;
  }
  return h;
}

std::uint64_t simhash(std::string_view text) {
  const auto tokens = tokenize(text);
  if (tokens.empty()) return 0;
  std::vector<std::string> shingles;
  if (tokens.size() < 3) {
    std::string all = tokens[0];
    for (std::size_t i = 1; i < tokens.size(); ++i) all += ' ' + tokens[i];
    shingles.push_back(std::move(all));
  } else {
    for (std::size_t i = 0; i + 2 < tokens.size(); ++i)
      shingles.push_back(tokens[i] + ' ' + tokens[i + 1] + ' ' + tokens[i + 2]);
  }
  std::array<std::int64_t, 64> votes{};
  for (const auto& sh : shingles) {
    const std::uint64_t h = fnv1a64(sh);
    for (int bit = 0; bit < 64; ++bit) votes[static_cast<std::size_t>(bit)] += ((h >> bit) & 1ULL) ? 1 : -1;
  }
  std::uint64_t fp = 0;
  for (int bit = 0; bit < 64; ++bit)
    if (votes[static_cast<std::size_t>(bit)] > 0) fp |= (1ULL << bit);
  return fp;
}

int hamming(std::uint64_t a, std::uint64_t b) noexcept { return std::popcount(a ^ b); }

}  // namespace ptcore
