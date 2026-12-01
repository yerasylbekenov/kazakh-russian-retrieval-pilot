"""Fixed, answer-only lexical retrieval. No query-label fitting."""

from __future__ import annotations

from collections import Counter
import re
import time

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

from .common import stable_rank


TOKEN_PATTERN = r"(?u)\b\w\w+\b"
_TOKENS = re.compile(TOKEN_PATTERN)


def tokenize(text: str) -> list[str]:
    return _TOKENS.findall(text.lower())


class BM25Retriever:
    """Robertson-style positive IDF, exact exhaustive scoring.

    IDF(t)=log(1+(N-df(t)+0.5)/(df(t)+0.5)); repeated query tokens
    contribute repeatedly. No stop words, stemmer or language detection.
    """

    device = "cpu"
    precision = "float64"

    def __init__(self, documents: list[str], k1: float = 1.2, b: float = 0.75):
        self.model_load_s = 0.0
        start = time.perf_counter()
        self.k1, self.b, self.n = k1, b, len(documents)
        terms = [Counter(tokenize(text)) for text in documents]
        lengths = np.array([sum(row.values()) for row in terms], dtype=np.float64)
        average_length = lengths.mean()
        if not average_length:
            raise ValueError("Empty BM25 corpus")
        df = Counter(term for row in terms for term in row)
        postings: dict[str, list[tuple[int, float]]] = {}
        norm = k1 * (1 - b + b * lengths / average_length)
        for doc_row, row in enumerate(terms):
            for term, frequency in row.items():
                idf = np.log1p((self.n - df[term] + 0.5) / (df[term] + 0.5))
                weight = idf * frequency * (k1 + 1) / (frequency + norm[doc_row])
                postings.setdefault(term, []).append((doc_row, float(weight)))
        self.postings = {
            term: (np.array([v[0] for v in entries], dtype=np.int64),
                   np.array([v[1] for v in entries], dtype=np.float64))
            for term, entries in postings.items()
        }
        self.index_time_s = time.perf_counter() - start
        self.metadata = {
            "token_pattern": TOKEN_PATTERN, "k1": k1, "b": b,
            "idf": "log(1+(N-df+0.5)/(df+0.5))", "vocabulary_size": len(df),
            "mean_document_tokens": float(average_length), "fit_on": "answers_only",
            "cache_hit": False,
        }

    def score(self, query: str) -> np.ndarray:
        scores = np.zeros(self.n, dtype=np.float64)
        for term, count in Counter(tokenize(query)).items():
            if term in self.postings:
                indices, weights = self.postings[term]
                scores[indices] += count * weights
        return scores

    def search(self, query: str) -> tuple[np.ndarray, np.ndarray]:
        scores = self.score(query)
        return stable_rank(scores), scores

    def synchronize(self) -> None:
        pass

    def close(self) -> None:
        pass


class TfidfRetriever:
    device = "cpu"
    precision = "float64"

    def __init__(self, documents: list[str], analyzer: str, ngram_range: tuple[int, int]):
        self.model_load_s = 0.0
        start = time.perf_counter()
        self.vectorizer = TfidfVectorizer(
            analyzer=analyzer, ngram_range=ngram_range, lowercase=True,
            token_pattern=TOKEN_PATTERN, norm="l2", use_idf=True,
            smooth_idf=True, sublinear_tf=False, dtype=np.float64,
        )
        self.document_vectors = self.vectorizer.fit_transform(documents)
        self.index_time_s = time.perf_counter() - start
        self.metadata = {
            "analyzer": analyzer, "ngram_range": list(ngram_range),
            "token_pattern": TOKEN_PATTERN if analyzer == "word" else None,
            "vocabulary_size": len(self.vectorizer.vocabulary_),
            "norm": "l2", "smooth_idf": True, "sublinear_tf": False,
            "fit_on": "answers_only", "cache_hit": False,
        }

    def score(self, query: str) -> np.ndarray:
        vector = self.vectorizer.transform([query])
        return (self.document_vectors @ vector.T).toarray().reshape(-1)

    def search(self, query: str) -> tuple[np.ndarray, np.ndarray]:
        scores = self.score(query)
        return stable_rank(scores), scores

    def synchronize(self) -> None:
        pass

    def close(self) -> None:
        pass
