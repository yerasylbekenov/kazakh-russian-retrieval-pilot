"""Download only pinned model inference files and verify public LFS SHA256.

HTTP Range is used for large public files to work around long-response stalls.
Downloads precede experimental model-load/index/query timing.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import time
import urllib.request

import yaml

from download_ranges import download


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def fetch_model(name: str, specification: dict, workers: int, chunk_mb: int) -> dict:
    started = time.perf_counter()
    repository, revision = specification["repository"], specification["revision"]
    target = Path(specification["local_directory"])
    target.mkdir(parents=True, exist_ok=True)
    api_url = f"https://huggingface.co/api/models/{repository}/tree/{revision}?recursive=true"
    with urllib.request.urlopen(api_url, timeout=90) as stream:
        tree = json.load(stream)
    Path(f"agents/retrieval/{name}_tree_at_download.json").write_text(json.dumps(tree, indent=2), encoding="utf-8")
    by_path = {row["path"]: row for row in tree if row["type"] == "file"}
    weight_name = "model.safetensors" if "model.safetensors" in by_path else "pytorch_model.bin"
    names = [path for path in ["config.json", "tokenizer_config.json", "special_tokens_map.json", "tokenizer.json", "sentencepiece.bpe.model", "sentence_bert_config.json", "1_Pooling/config.json", "modules.json", "README.md", "LICENSE", weight_name] if path in by_path]
    records = []
    for path in names:
        entry = by_path[path]
        size = entry["size"]
        expected_sha256 = entry.get("lfs", {}).get("oid")
        destination = target / path
        destination.parent.mkdir(parents=True, exist_ok=True)
        url = f"https://huggingface.co/{repository}/resolve/{revision}/{path}"
        if destination.is_file() and destination.stat().st_size == size and (not expected_sha256 or digest(destination) == expected_sha256):
            print(json.dumps({"model": name, "file": path, "status": "verified_existing"}), flush=True)
        else:
            print(json.dumps({"model": name, "file": path, "bytes": size, "status": "downloading"}), flush=True)
            if size >= 1024 * 1024:
                download(url, destination, size=size, sha256=expected_sha256, workers=workers, chunk_mb=chunk_mb)
            else:
                with urllib.request.urlopen(url, timeout=90) as response:
                    data = response.read()
                if len(data) != size:
                    raise ValueError(f"Wrong downloaded size for {path}")
                destination.write_bytes(data)
        actual = digest(destination)
        if expected_sha256 and actual != expected_sha256:
            raise ValueError(f"SHA256 verification failed for {path}")
        records.append({"path": path, "size": size, "sha256": actual, "expected_lfs_sha256": expected_sha256, "url": url})
    manifest = {"repository": repository, "revision": revision, "license": specification["license"], "finished_utc": datetime.now(timezone.utc).isoformat(), "download_wall_s": time.perf_counter() - started, "files": records}
    (target / "download_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    Path(f"results/execution_logs/{name}_download_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(json.dumps({"model": name, "status": "complete", "wall_s": manifest["download_wall_s"]}), flush=True)
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="configs/experiment.yaml")
    parser.add_argument("--models", nargs="+", default=["e5_small", "bge_m3"])
    parser.add_argument("--workers", type=int, default=32)
    parser.add_argument("--chunk-mb", type=int, default=1)
    args = parser.parse_args()
    config = yaml.safe_load(Path(args.config).read_text(encoding="utf-8"))
    Path("agents/retrieval").mkdir(parents=True, exist_ok=True)
    Path("results/execution_logs").mkdir(parents=True, exist_ok=True)
    for name in args.models:
        fetch_model(name, config["dense"][name], args.workers, args.chunk_mb)
