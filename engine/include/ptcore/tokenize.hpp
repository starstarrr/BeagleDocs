// SPDX-License-Identifier: MIT
#pragma once
#include <string>
#include <string_view>
#include <vector>

namespace ptcore {

// Splits UTF-8 text into search tokens.
//  * ASCII letters/digits form word runs, lowercased.
//  * CJK ideographs, kana and Hangul syllables are emitted one code point per token.
//  * Other non-ASCII letters join word runs unchanged (e.g. "café" -> "café").
//  * ASCII punctuation/space, Latin-1 symbols (U+0080..U+00BF, U+00D7, U+00F7), general punctuation
//    (U+2000..U+206F), CJK punctuation (U+3000..U+303F), CJK compatibility forms (U+FE30..U+FE4F),
//    full-width ASCII punctuation, and invalid UTF-8 bytes are separators.
std::vector<std::string> tokenize(std::string_view text);

bool is_cjk(char32_t cp) noexcept;

}  // namespace ptcore
