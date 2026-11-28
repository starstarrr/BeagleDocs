"""Pure-Python reference implementation of the ptcore C++ engine.

Same signatures and the same floating-point operation order as engine/src/*.cpp, so property tests can
compare results exactly. Used as a fallback when the compiled extension is unavailable.
"""

from .graph import analyze
from .retrieval import Bm25Index, VectorIndex, fnv1a64, hamming, rrf, simhash
from .tokenize import tokenize

__all__ = ["Bm25Index", "VectorIndex", "analyze", "fnv1a64", "hamming", "rrf", "simhash", "tokenize"]
