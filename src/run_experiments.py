"""Execute the predeclared retrieval pilot; logs and raw outputs are authoritative.

Run from repository root, e.g.:
  python src/run_experiments.py --config configs/experiment.yaml
  python src/run_experiments.py --models bm25 word_tfidf char_tfidf

No automatic adjustment of model choices, lexical parameters or RRF weights.
"""

from __future__ import annotations

import os

# Fixed before importing numerical libraries. Exact values are logged.
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"
os.environ["OMP_NUM_THREADS"] = "1"
os.environ["TOKENIZERS_PARALLELISM"] = "false"
os.environ["CUBLAS_WORKSPACE_CONFIG"] = ":4096:8"
os.environ["HF_HUB_DISABLE_SYMLINKS_WARNING"] = "1"

import argparse
import csv
from datetime import datetime, timezone
import importlib.metadata
import json
import logging
from pathlib import Path
import platform
import random
import shutil
import sys
import time
import traceback

import numpy as np
import yaml

from evaluate import evaluate_outputs
from retrievers import BM25Retriever, TfidfRetriever, DenseRetriever, RRFRetriever
from retrievers.common import content_hash, sha256_file


def utcnow() -> str:
    return datetime.now(timezone.utc).isoformat()


def load_data(config: dict) -> tuple[list[dict], list[dict]]:
    corpus = [json.loads(line) for line in Path(config["data"]["corpus"]).read_text(encoding="utf-8-sig").splitlines() if line.strip()]
    corpus.sort(key=lambda row: row["doc_id"])
    with open(config["data"]["queries"], encoding="utf-8-sig", newline="") as stream:
        queries = list(csv.DictReader(stream))
    split = config["data"].get("split")
    if split:
        queries = [row for row in queries if row.get("split") == split]
    for label, rows, id_name in [("corpus", corpus, "doc_id"), ("queries", queries, "query_id")]:
        if not rows or any(not row.get(id_name) or not row.get("text", "").strip() for row in rows):
            raise ValueError(f"Invalid or empty {label}")
        if len({row[id_name] for row in rows}) != len(rows):
            raise ValueError(f"Duplicate IDs in {label}")
    source_conditions = {}
    for query in queries:
        source_conditions.setdefault(query["source_id"], set()).add(query["condition"])
    if len({tuple(sorted(v)) for v in source_conditions.values()}) != 1:
        raise ValueError("Sources do not all have identical query conditions")
    corpus_ids = {row["doc_id"] for row in corpus}
    query_ids = {row["query_id"] for row in queries}
    with open(config["data"]["qrels"], encoding="utf-8-sig", newline="") as stream:
        qrels = list(csv.DictReader(stream))
    if any(row["query_id"] not in query_ids or row["doc_id"] not in corpus_ids for row in qrels):
        raise ValueError("Qrels contain unknown IDs")
    judged = {row["query_id"] for row in qrels if float(row["relevance"]) > 0}
    if judged != query_ids:
        raise ValueError("Some evaluation queries lack positive qrels")
    return corpus, queries


def environment(config: dict) -> dict:
    packages = {}
    for name in ["torch", "transformers", "numpy", "scipy", "pandas", "scikit-learn", "huggingface-hub", "PyYAML", "safetensors", "sentencepiece"]:
        try:
            packages[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            packages[name] = None
    info = {
        "python": sys.version, "python_executable": sys.executable,
        "platform": platform.platform(), "processor": platform.processor(),
        "logical_cpu_count": os.cpu_count(), "packages": packages,
        "thread_environment": {key: os.environ.get(key) for key in ["OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS", "TOKENIZERS_PARALLELISM", "CUBLAS_WORKSPACE_CONFIG"]},
    }
    try:
        import torch
        torch.manual_seed(config["seed"])
        torch.set_num_threads(config["runtime"]["cpu_threads"])
        torch.use_deterministic_algorithms(True)
        torch.backends.cudnn.benchmark = False
        torch.backends.cuda.matmul.allow_tf32 = False
        torch.backends.cudnn.allow_tf32 = False
        info.update({"torch_cuda_version": torch.version.cuda, "cuda_available": torch.cuda.is_available()})
        if torch.cuda.is_available():
            torch.cuda.manual_seed_all(config["seed"])
            props = torch.cuda.get_device_properties(0)
            info["gpu"] = {"name": props.name, "memory_bytes": props.total_memory, "capability": [props.major, props.minor]}
    except ImportError:
        info["cuda_available"] = False
    return info


def make_retriever(name: str, documents: list[str], config: dict, reuse_index: bool = False):
    if name == "bm25":
        return BM25Retriever(documents, **config["lexical"]["bm25"])
    if name in ["word_tfidf", "char_tfidf"]:
        specification = config["lexical"][name]
        return TfidfRetriever(documents, specification["analyzer"], tuple(specification["ngram_range"]))
    dense = config["dense"]
    if name in ["e5_small", "bge_m3"]:
        return DenseRetriever(
            documents, dense[name], config["cache_dir"], device=dense["device"],
            precision=dense["precision"], batch_size=dense["index_batch_size"],
            max_length=dense["max_length"], reuse_index=reuse_index,
        )
    if name == "hybrid_rrf":
        lexical = BM25Retriever(documents, **config["lexical"]["bm25"])
        semantic = make_retriever("e5_small", documents, config, reuse_index=reuse_index)
        return RRFRetriever(lexical, semantic, config["hybrid"]["rrf_k"])
    raise ValueError(f"Unknown model {name}")


def archive_existing(result_dir: Path, model: str, run_id: str) -> None:
    existing = list((result_dir / "raw").glob(f"{model}_*"))
    if existing:
        archive = result_dir / "archived" / run_id
        archive.mkdir(parents=True, exist_ok=True)
        for path in existing:
            shutil.move(str(path), str(archive / path.name))


def execute_model(name: str, corpus: list[dict], queries: list[dict], config: dict, run_id: str, common_metadata: dict, reuse_index: bool = False, timing_context: str = "quiet_final") -> dict:
    result_dir = Path(config["results_dir"])
    raw_dir = result_dir / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    archive_existing(result_dir, name, run_id)
    logging.info("%s: constructing retriever", name)
    start = time.perf_counter()
    retriever = make_retriever(name, [row["text"] for row in corpus], config, reuse_index)
    setup_elapsed = time.perf_counter() - start
    metadata = {
        **common_metadata, "model": name, "run_id": run_id, "started_utc": utcnow(),
        "status": "running", "device": retriever.device, "precision": retriever.precision,
        "model_load_s": retriever.model_load_s, "index_time_s": retriever.index_time_s,
        "setup_total_s": setup_elapsed, "implementation": retriever.metadata,
        "passes": config["runtime"]["passes"], "warmup_queries": config["runtime"]["warmup_queries"],
        "query_count": len(queries), "source_count": len({row["source_id"] for row in queries}), "document_count": len(corpus),
        "timing_context": timing_context, "latency_valid_for_publication": timing_context == "quiet_final",
        "model_loading_includes_network": False,
        "latency_includes": "tokenization, query encoding, exact full-corpus cosine/BM25 scoring, full stable sort; hybrid recomputes both branches and fusion",
        "latency_excludes": "model loading, corpus indexing, file I/O and metric calculation",
    }
    metadata_path = raw_dir / f"{name}_metadata.json"
    metadata_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    try:
        encoder = getattr(retriever, "dense", retriever)
        if hasattr(encoder, "audit_lengths"):
            for condition in sorted({row["condition"] for row in queries}):
                record = encoder.audit_lengths([row["text"] for row in queries if row["condition"] == condition], condition)
                logging.info("%s token lengths %s: %s", name, condition, record)
        rng = np.random.default_rng(config["seed"])
        for query_row in rng.permutation(len(queries))[:config["runtime"]["warmup_queries"]]:
            retriever.search(queries[int(query_row)]["text"])
        retriever.synchronize()
        logging.info("%s: setup %.3fs, index %.3fs; timing %s queries x %s passes", name, setup_elapsed, retriever.index_time_s, len(queries), config["runtime"]["passes"])
        first_pass_ranks = [None] * len(queries)
        first_pass_scores = np.zeros((len(queries), len(corpus)), dtype=np.float64)
        ranking_changes = 0
        latency_path = raw_dir / f"{name}_latency.csv"
        with latency_path.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=["model", "query_id", "source_id", "condition", "pass", "order_in_pass", "latency_ms"])
            writer.writeheader()
            for pass_number in range(1, config["runtime"]["passes"] + 1):
                for order, index in enumerate(rng.permutation(len(queries)), start=1):
                    index = int(index)
                    query = queries[index]
                    retriever.synchronize()
                    clock = time.perf_counter_ns()
                    ranks, scores = retriever.search(query["text"])
                    retriever.synchronize()
                    elapsed_ms = (time.perf_counter_ns() - clock) / 1e6
                    writer.writerow({"model": name, "query_id": query["query_id"], "source_id": query["source_id"], "condition": query["condition"], "pass": pass_number, "order_in_pass": order, "latency_ms": format(elapsed_ms, ".9f")})
                    if pass_number == 1:
                        first_pass_ranks[index] = ranks[:config["evaluation"]["ranking_depth_saved"]].copy()
                        first_pass_scores[index] = scores
                    elif not np.array_equal(first_pass_ranks[index], ranks[:config["evaluation"]["ranking_depth_saved"]]):
                        ranking_changes += 1
                    if order % 200 == 0 or order == len(queries):
                        logging.info("%s: pass%s %s/%s", name, pass_number, order, len(queries))
                        stream.flush()
        with (raw_dir / f"{name}_rankings.csv").open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=["model", "query_id", "source_id", "condition", "doc_id", "rank", "score"])
            writer.writeheader()
            for query_index, query in enumerate(queries):
                for rank, doc_row in enumerate(first_pass_ranks[query_index], start=1):
                    writer.writerow({"model": name, "query_id": query["query_id"], "source_id": query["source_id"], "condition": query["condition"], "doc_id": corpus[int(doc_row)]["doc_id"], "rank": rank, "score": format(first_pass_scores[query_index, int(doc_row)], ".17g")})
        score_path = raw_dir / f"{name}_scores.npz"
        np.savez_compressed(score_path, scores=first_pass_scores, query_ids=np.array([row["query_id"] for row in queries]), doc_ids=np.array([row["doc_id"] for row in corpus]))
        metadata.update({
            "status": "complete", "finished_utc": utcnow(),
            "ranking_change_count_across_repeated_calls": ranking_changes,
            "truncation": getattr(encoder, "truncation", {}),
            "raw_sha256": {path.name: sha256_file(path) for path in [latency_path, raw_dir / f"{name}_rankings.csv", score_path]},
        })
        metadata_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
        logging.info("%s COMPLETE; repeated-call ranking changes=%s", name, ranking_changes)
        return metadata
    except Exception:
        metadata.update({"status": "failed", "finished_utc": utcnow(), "traceback": traceback.format_exc()})
        metadata_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
        raise
    finally:
        retriever.close()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="configs/experiment.yaml")
    parser.add_argument("--models", nargs="+", help="Fixed subset to execute; aggregates include all compatible completed raw files")
    parser.add_argument("--reuse-index", action="store_true", help="Use verified cached embeddings; indexing timing will explicitly identify cache load")
    parser.add_argument("--validate-only", action="store_true", help="Check schema and qrels without scoring or loading models")
    parser.add_argument("--timing-context", default="quiet_final", help="Use quiet_final only after concurrent downloads/install jobs finish; other values explicitly mark latency provisional")
    args = parser.parse_args()
    config_path = Path(args.config)
    config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    result_dir = Path(config["results_dir"])
    (result_dir / "execution_logs").mkdir(parents=True, exist_ok=True)
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s", handlers=[logging.FileHandler(result_dir / "execution_logs" / f"run_{run_id}.log", encoding="utf-8"), logging.StreamHandler(sys.stdout)])
    random.seed(config["seed"])
    np.random.seed(config["seed"])
    corpus, queries = load_data(config)
    logging.info("Validated data: %s documents, %s queries, %s sources", len(corpus), len(queries), len({row["source_id"] for row in queries}))
    if args.validate_only:
        return 0
    selected = args.models or config["models"]
    if any(name not in config["models"] for name in selected):
        raise ValueError("Selected model not predeclared in config")
    common_metadata = {
        "seed": config["seed"], "config_sha256": sha256_file(config_path),
        "protocol_sha256": sha256_file("RESEARCH_PROTOCOL.md"),
        "protocol_amendment_sha256": {str(path): sha256_file(path) for path in sorted(Path("configs").glob("PROTOCOL_AMENDMENT_*.md"))},
        "data_sha256": {key: sha256_file(config["data"][key]) for key in ["corpus", "queries", "qrels"]},
        "corpus_order_hash": content_hash([row["doc_id"] for row in corpus]),
        "query_order_hash": content_hash([row["query_id"] for row in queries]),
        "environment": environment(config),
        "code_sha256": {str(path): sha256_file(path) for path in sorted(Path("src/retrievers").glob("*.py")) + [Path("src/run_experiments.py"), Path("src/evaluate.py")]},
    }
    manifest = {**common_metadata, "run_id": run_id, "started_utc": utcnow(), "models_requested": selected, "completed": [], "failed": []}
    manifest_path = result_dir / "execution_logs" / f"manifest_{run_id}.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    for name in selected:
        try:
            execute_model(name, corpus, queries, config, run_id, common_metadata, reuse_index=args.reuse_index or config["dense"]["reuse_index"], timing_context=args.timing_context)
            manifest["completed"].append(name)
        except Exception as error:
            logging.exception("%s FAILED; continuing feasible methods", name)
            failure = {"model": name, "run_id": run_id, "utc": utcnow(), "error": repr(error), "traceback": traceback.format_exc()}
            manifest["failed"].append(failure)
            with (result_dir / "execution_logs" / "errors.jsonl").open("a", encoding="utf-8") as stream:
                stream.write(json.dumps(failure) + "\n")
        manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    # Prevent stale raw runs from being blended after a dataset/protocol change.
    for name in config["models"]:
        path = result_dir / "raw" / f"{name}_metadata.json"
        if path.is_file():
            raw_meta = json.loads(path.read_text(encoding="utf-8"))
            if raw_meta.get("status") == "complete" and any(raw_meta.get(key) != common_metadata[key] for key in ["data_sha256", "config_sha256", "protocol_sha256", "protocol_amendment_sha256"]):
                raise ValueError(f"Stale incompatible raw outputs for {name}; archive before aggregating")
    per_query, aggregate = evaluate_outputs(args.config)
    manifest.update({"finished_utc": utcnow(), "aggregate_rows": len(aggregate), "per_query_rows": len(per_query)})
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    logging.info("FINISHED completed=%s failed=%s; aggregate=%s per_query=%s", manifest["completed"], [row["model"] for row in manifest["failed"]], len(aggregate), len(per_query))
    return int(bool(manifest["failed"]))


if __name__ == "__main__":
    raise SystemExit(main())
