"""Equal-weight full-corpus reciprocal-rank fusion, fixed before scoring."""

from __future__ import annotations

import numpy as np

from .common import stable_rank


class RRFRetriever:
    def __init__(self, lexical, dense, k: int = 60):
        self.lexical, self.dense, self.k = lexical, dense, k
        self.device = f"cpu+{dense.device}"
        self.precision = f"lexical_float64+dense_{dense.precision}"
        self.model_load_s = lexical.model_load_s + dense.model_load_s
        self.index_time_s = lexical.index_time_s + dense.index_time_s
        self.metadata = {"components": ["bm25", "e5_small"], "k": k, "weights": [1, 1], "rank_depth": "full_corpus", "lexical": lexical.metadata, "dense": dense.metadata}

    def search(self, query: str) -> tuple[np.ndarray, np.ndarray]:
        lexical_rank, _ = self.lexical.search(query)
        dense_rank, _ = self.dense.search(query)
        n = len(lexical_rank)
        reciprocal = 1.0 / (self.k + np.arange(1, n + 1))
        scores = np.zeros(n, dtype=np.float64)
        scores[lexical_rank] += reciprocal
        scores[dense_rank] += reciprocal
        return stable_rank(scores), scores

    def synchronize(self) -> None:
        self.dense.synchronize()

    def close(self) -> None:
        self.dense.close()
