"""Evaluate saved rankings against qrels; no hand-entered aggregate metrics.

Standalone: python src/evaluate.py --config configs/experiment.yaml
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
import yaml


METRIC_COLUMNS = ["recall_at_1", "recall_at_3", "recall_at_5", "recall_at_10", "mrr_at_10", "ndcg_at_10"]


def file_hash(path: str | Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def metrics_for_ranking(ranked_ids: list[str], judgments: dict[str, float]) -> dict[str, float]:
    relevant = {doc for doc, rel in judgments.items() if rel > 0}
    if not relevant:
        raise ValueError("A query has no positive qrel")
    if len(ranked_ids) != len(set(ranked_ids)):
        raise ValueError("A ranking contains duplicate doc IDs")
    result = {f"recall_at_{k}": sum(doc in relevant for doc in ranked_ids[:k]) / len(relevant) for k in [1, 3, 5, 10]}
    hits = [i for i, doc in enumerate(ranked_ids[:10], start=1) if doc in relevant]
    result["mrr_at_10"] = 1 / hits[0] if hits else 0.0
    dcg = sum((2 ** judgments.get(doc, 0) - 1) / math.log2(i + 1) for i, doc in enumerate(ranked_ids[:10], start=1))
    ideal = sorted([rel for rel in judgments.values() if rel > 0], reverse=True)[:10]
    idcg = sum((2 ** rel - 1) / math.log2(i + 1) for i, rel in enumerate(ideal, start=1))
    result["ndcg_at_10"] = dcg / idcg
    return result


def evaluate_outputs(config_path: str | Path = "configs/experiment.yaml") -> tuple[pd.DataFrame, pd.DataFrame]:
    config = yaml.safe_load(Path(config_path).read_text(encoding="utf-8"))
    result_dir = Path(config["results_dir"])
    current_data_hashes = {key: file_hash(config["data"][key]) for key in ["corpus", "queries", "qrels"]}
    queries = pd.read_csv(config["data"]["queries"], keep_default_na=False, dtype=str)
    if "split" in queries and config["data"].get("split"):
        queries = queries[queries["split"] == config["data"]["split"]]
    query_lookup = queries.set_index("query_id").to_dict("index")
    qrels = pd.read_csv(config["data"]["qrels"], keep_default_na=False, dtype={"query_id": str, "doc_id": str})
    judgments = {qid: {str(row.doc_id): float(row.relevance) for row in group.itertuples()} for qid, group in qrels.groupby("query_id", sort=False)}
    rows, summary = [], []
    for model in config["models"]:
        ranking_path = result_dir / "raw" / f"{model}_rankings.csv"
        metadata_path = result_dir / "raw" / f"{model}_metadata.json"
        latency_path = result_dir / "raw" / f"{model}_latency.csv"
        if not all(path.is_file() for path in [ranking_path, metadata_path, latency_path]):
            continue
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        if metadata.get("status") != "complete":
            continue
        if metadata["data_sha256"] != current_data_hashes or metadata["config_sha256"] != file_hash(config_path):
            raise ValueError(f"{model}: saved experiment data/config hashes do not match current frozen inputs")
        for filename, expected in metadata["raw_sha256"].items():
            if file_hash(result_dir / "raw" / filename) != expected:
                raise ValueError(f"{model}: raw artifact SHA256 mismatch: {filename}")
        rankings = pd.read_csv(ranking_path, dtype={"query_id": str, "doc_id": str})
        latencies = pd.read_csv(latency_path, dtype={"query_id": str})
        if set(rankings["query_id"]) != set(query_lookup):
            raise ValueError(f"{model}: ranking query set differs from frozen evaluation set")
        if set(latencies["query_id"]) != set(query_lookup):
            raise ValueError(f"{model}: latency query set differs from evaluation set")
        observed_passes = latencies.groupby("query_id")["pass"].nunique()
        if not (observed_passes == metadata["passes"]).all() or not (latencies.groupby("query_id").size() == metadata["passes"]).all():
            raise ValueError(f"{model}: missing latency passes")
        for query_id, group in rankings.groupby("query_id", sort=False):
            group = group.sort_values("rank")
            if group["rank"].tolist() != list(range(1, len(group) + 1)):
                raise ValueError(f"{model}/{query_id}: invalid ranks")
            qmeta = query_lookup[query_id]
            query_latency = latencies.loc[latencies["query_id"] == query_id, "latency_ms"].to_numpy()
            rows.append({
                "model": model, "query_id": query_id, "source_id": qmeta["source_id"],
                "condition": qmeta["condition"], "domain": qmeta["domain"],
                **metrics_for_ranking(group["doc_id"].tolist(), judgments[query_id]),
                "query_latency_median_ms": float(np.median(query_latency)),
                "query_latency_p95_ms": float(np.quantile(query_latency, 0.95)),
                "latency_calls": len(query_latency), "run_id": metadata["run_id"],
            })
        model_rows = pd.DataFrame([row for row in rows if row["model"] == model])
        for condition, group in model_rows.groupby("condition", sort=True):
            condition_calls = latencies[latencies["query_id"].isin(group["query_id"])]["latency_ms"].to_numpy()
            summary.append({
                "model": model, "condition": condition, "query_count": len(group),
                **group[METRIC_COLUMNS].mean().to_dict(),
                "latency_median_ms": float(np.median(condition_calls)),
                "latency_p95_ms": float(np.quantile(condition_calls, 0.95)),
                "latency_calls": len(condition_calls),
                "indexing_time_s": metadata["index_time_s"],
                "model_loading_time_s": metadata["model_load_s"],
                "device": metadata["device"], "precision": metadata["precision"],
                "timing_context": metadata["timing_context"],
                "latency_valid_for_publication": metadata["latency_valid_for_publication"],
                "run_id": metadata["run_id"],
            })
    per_query = pd.DataFrame(rows)
    aggregates = pd.DataFrame(summary)
    result_dir.mkdir(parents=True, exist_ok=True)
    per_query.to_csv(result_dir / "per_query_metrics.csv", index=False, float_format="%.12g")
    aggregates.to_csv(result_dir / "metrics.csv", index=False, float_format="%.12g")
    return per_query, aggregates


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="configs/experiment.yaml")
    args = parser.parse_args()
    per_query, aggregates = evaluate_outputs(args.config)
    print(json.dumps({"per_query_rows": len(per_query), "aggregate_rows": len(aggregates)}))
