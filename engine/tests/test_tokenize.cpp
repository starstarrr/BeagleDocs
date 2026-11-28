#include <gtest/gtest.h>

#include "ptcore/tokenize.hpp"

using ptcore::tokenize;
using V = std::vector<std::string>;

TEST(Tokenize, LowercasesAsciiAndSplitsPunctuation) {
  EXPECT_EQ(tokenize("CPSC-310: Due Dec 4, 2026!"), (V{"cpsc", "310", "due", "dec", "4", "2026"}));
}

TEST(Tokenize, CjkIsOneTokenPerCodePoint) {
  EXPECT_EQ(tokenize("奖学金deadline"), (V{"奖", "学", "金", "deadline"}));
  EXPECT_EQ(tokenize("截止，日期"), (V{"截", "止", "日", "期"}));  // full-width comma is a separator
}

TEST(Tokenize, KeepsAccentedLetters) { EXPECT_EQ(tokenize("Café Montréal"), (V{"café", "montréal"})); }

TEST(Tokenize, InvalidUtf8IsSeparator) {
  const std::string bad = std::string("ab") + static_cast<char>(0xFF) + "cd";
  EXPECT_EQ(tokenize(bad), (V{"ab", "cd"}));
}

TEST(Tokenize, EmptyInput) { EXPECT_TRUE(tokenize("").empty()); }
