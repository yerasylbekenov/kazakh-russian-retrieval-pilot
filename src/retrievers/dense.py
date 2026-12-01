"""Pinned public transformer encoders, explicit model-specific pooling."""

from __future__ import annotations

import gc
import json
from pathlib import Path
import time

import numpy as np

from .common import content_hash, stable_rank, sha256_file


class DenseRetriever:
    def __init__(
        self, documents: list[str], model_spec: dict, cache_dir: str | Path,
        device: str = "auto", precision: str = "float32", batch_size: int = 16,
        max_length: int = 512, reuse_index: bool = False,
    ):
        import torch
        from transformers import AutoModel, AutoTokenizer

        self.torch = torch
        self.spec, self.precision = model_spec, precision
        self.max_length, self.batch_size = max_length, batch_size
        self.device = "cuda" if device == "auto" and torch.cuda.is_available() else ("cpu" if device == "auto" else device)
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        dtype = {"float32": torch.float32, "float16": torch.float16}[precision]
        if self.device == "cpu" and precision == "float16":
            raise ValueError("CPU float16 was not approved in the fixed protocol")
        local_directory = model_spec.get("local_directory")
        local_manifest = None
        if local_directory:
            manifest_path = Path(local_directory) / "download_manifest.json"
            if not manifest_path.is_file():
                raise FileNotFoundError("Run src/download_models.py before evaluation; local pinned download manifest missing")
            local_manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            if (local_manifest["repository"], local_manifest["revision"]) != (model_spec["repository"], model_spec["revision"]):
                raise ValueError("Local model revision does not match frozen config")
            if not all((Path(local_directory) / row["path"]).stat().st_size == row["size"] for row in local_manifest["files"]):
                raise ValueError("Local model file sizes differ from verified download manifest")
        start = time.perf_counter()
        self.tokenizer = AutoTokenizer.from_pretrained(
            local_directory or model_spec["repository"], revision=model_spec["revision"],
            cache_dir=str(self.cache_dir / "huggingface"), trust_remote_code=False,
            local_files_only=bool(local_directory),
        )
        self.model = AutoModel.from_pretrained(
            local_directory or model_spec["repository"], revision=model_spec["revision"],
            cache_dir=str(self.cache_dir / "huggingface"), trust_remote_code=False,
            torch_dtype=dtype, attn_implementation="eager",
            local_files_only=bool(local_directory),
        ).to(self.device).eval()
        self.synchronize()
        self.model_load_s = time.perf_counter() - start
        identity = {
            "texts": documents, "repository": model_spec["repository"],
            "revision": model_spec["revision"], "pooling": model_spec["pooling"],
            "document_prefix": model_spec.get("document_prefix", ""),
            "max_length": max_length, "precision": precision,
        }
        cache_key = content_hash(identity)
        vector_path = self.cache_dir / f"{cache_key}_documents.npy"
        metadata_path = self.cache_dir / f"{cache_key}_documents.json"
        start = time.perf_counter()
        self.truncation = {}
        self.audit_lengths(documents, "documents")
        cache_hit = reuse_index and vector_path.is_file() and metadata_path.is_file()
        if cache_hit:
            cached_metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
            if cached_metadata["cache_key"] != cache_key or cached_metadata["embedding_sha256"] != sha256_file(vector_path):
                raise ValueError("Embedding cache metadata/hash mismatch")
            self.document_vectors = np.load(vector_path, allow_pickle=False)
            if self.document_vectors.shape[0] != len(documents):
                raise ValueError("Embedding cache corpus size mismatch")
        else:
            self.document_vectors = self.encode(documents, is_query=False, batch_size=batch_size)
            np.save(vector_path, self.document_vectors, allow_pickle=False)
        self.synchronize()
        self.index_time_s = time.perf_counter() - start
        self.metadata = {
            "repository": model_spec["repository"], "revision": model_spec["revision"],
            "license": model_spec["license"], "pooling": model_spec["pooling"],
            "local_download_manifest": local_manifest,
            "query_prefix": model_spec.get("query_prefix", ""),
            "document_prefix": model_spec.get("document_prefix", ""),
            "max_length": max_length, "index_batch_size": batch_size,
            "embedding_dimension": int(self.document_vectors.shape[1]),
            "embedding_sha256": sha256_file(vector_path), "cache_key": cache_key,
            "embedding_path": str(vector_path), "cache_hit": cache_hit,
            "index_time_kind": "cache_load_and_length_audit" if cache_hit else "full_build_including_length_audit_and_cache_write",
            "truncation": self.truncation,
            "similarity": "cosine_exact_exhaustive_cpu_float32", "normalized": True,
        }
        if not cache_hit:
            metadata_path.write_text(json.dumps({**self.metadata, "index_time_s": self.index_time_s}, indent=2), encoding="utf-8")

    def prefixed(self, text: str, is_query: bool) -> str:
        return self.spec.get("query_prefix" if is_query else "document_prefix", "") + text

    def audit_lengths(self, texts: list[str], label: str) -> dict:
        prefix_is_query = label != "documents"
        lengths = [len(ids) for ids in self.tokenizer(
            [self.prefixed(t, prefix_is_query) for t in texts], truncation=False,
            add_special_tokens=True,
        )["input_ids"]]
        record = {
            "count": len(lengths), "maximum_tokens": int(max(lengths)),
            "truncated_count": sum(x > self.max_length for x in lengths),
            "limit": self.max_length,
        }
        self.truncation[label] = record
        return record

    def encode(self, texts: list[str], is_query: bool, batch_size: int = 1) -> np.ndarray:
        torch = self.torch
        encoded_rows = []
        with torch.inference_mode():
            for offset in range(0, len(texts), batch_size):
                batch = self.tokenizer(
                    [self.prefixed(t, is_query) for t in texts[offset:offset + batch_size]],
                    padding=True, truncation=True, max_length=self.max_length, return_tensors="pt",
                ).to(self.device)
                hidden = self.model(**batch).last_hidden_state
                if self.spec["pooling"] == "attention_mask_mean":
                    mask = batch["attention_mask"].unsqueeze(-1).bool()
                    pooled = hidden.masked_fill(~mask, 0.0).sum(dim=1) / mask.sum(dim=1)
                elif self.spec["pooling"] == "cls":
                    pooled = hidden[:, 0]
                else:
                    raise ValueError("Unrecognized pooling method")
                normalized = torch.nn.functional.normalize(pooled.float(), p=2, dim=1)
                encoded_rows.append(normalized.cpu().numpy())
        return np.concatenate(encoded_rows, axis=0).astype(np.float32, copy=False)

    def score(self, query: str) -> np.ndarray:
        vector = self.encode([query], is_query=True, batch_size=1)[0]
        return self.document_vectors @ vector

    def search(self, query: str) -> tuple[np.ndarray, np.ndarray]:
        scores = self.score(query)
        return stable_rank(scores), scores

    def synchronize(self) -> None:
        if self.device.startswith("cuda"):
            self.torch.cuda.synchronize()

    def close(self) -> None:
        del self.model
        del self.tokenizer
        gc.collect()
        if self.device.startswith("cuda"):
            self.torch.cuda.empty_cache()
