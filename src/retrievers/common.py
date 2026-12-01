"""Shared deterministic ordering; corpus rows MUST be sorted by doc_id."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np


def sha256_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def content_hash(value: object) -> str:
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()


def stable_rank(scores: np.ndarray) -> np.ndarray:
    """Descending score, then ascending corpus row/doc_id for exact ties."""
    scores = np.asarray(scores).reshape(-1)
    if not np.isfinite(scores).all():
        raise ValueError("Non-finite retrieval scores")
    return np.argsort(-scores, kind="stable")
