"""Engine facade: the compiled C++ core when available, else the pure-Python reference.

Set PAPERTRAIL_ENGINE=python to force the reference implementation (used in parity tests and as an
escape hatch if a native build misbehaves in production).
"""

from __future__ import annotations

import os
from types import ModuleType


def _load() -> tuple[ModuleType, str]:
    if os.environ.get("PAPERTRAIL_ENGINE", "").lower() != "python":
        try:
            import ptcore

            return ptcore, "cpp"
        except ImportError:
            pass
    from . import engine_py

    return engine_py, "python"


core, BACKEND = _load()
Bm25Index = core.Bm25Index
VectorIndex = core.VectorIndex
analyze = core.analyze
rrf = core.rrf
simhash = core.simhash
hamming = core.hamming
tokenize = core.tokenize
