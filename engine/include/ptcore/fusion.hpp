// SPDX-License-Identifier: MIT
#pragma once
#include <cstdint>
#include <string_view>
#include <vector>

#include "ptcore/bm25.hpp"

namespace ptcore {

// Reciprocal Rank Fusion: score(id) = sum over lists of 1 / (k_const + rank), rank starting at 1.
// Duplicate ids inside one list count only at their first position.
std::vector<Scored> rrf(const std::vector<std::vector<DocId>>& lists, double k_const = 60.0);

// 64-bit SimHash over word 3-shingles of tokenize(text), FNV-1a 64 per shingle.
std::uint64_t simhash(std::string_view text);
int hamming(std::uint64_t a, std::uint64_t b) noexcept;
std::uint64_t fnv1a64(std::string_view s) noexcept;

}  // namespace ptcore
