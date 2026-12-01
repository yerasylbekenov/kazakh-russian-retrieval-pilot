"""Resumable standards-compliant HTTP range download for large public artifacts.

Validates Content-Range and optional upstream SHA256. No credentials/access bypass.
"""
import argparse, concurrent.futures, hashlib, json, math, os, pathlib, time, urllib.request

def download(url, target, size, sha256=None, workers=24, chunk_mb=8):
    target = pathlib.Path(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    parts = pathlib.Path(str(target) + '.parts')
    parts.mkdir(exist_ok=True)
    chunk = chunk_mb * 1024 * 1024
    total = math.ceil(size / chunk)
    started = time.perf_counter()
    def one(i):
        start, stop = i * chunk, min(size, (i + 1) * chunk) - 1
        p = parts / f'{i:06d}'
        if p.exists() and p.stat().st_size == stop - start + 1:
            return i
        for attempt in range(5):
            try:
                req = urllib.request.Request(url, headers={'Range': f'bytes={start}-{stop}', 'User-Agent': 'CASJ-reproducible-research/1.0'})
                with urllib.request.urlopen(req, timeout=90) as response:
                    expected = f'bytes {start}-{stop}/{size}'
                    if response.status != 206 or response.headers.get('Content-Range') != expected:
                        raise ValueError(f'Invalid range {response.status} {response.headers.get("Content-Range")} != {expected}')
                    data = response.read()
                if len(data) != stop - start + 1:
                    raise ValueError(f'Incomplete part {i}: {len(data)}')
                p.write_bytes(data)
                return i
            except Exception as exc:
                print(json.dumps({'part': i, 'attempt': attempt + 1, 'error': repr(exc)}), flush=True)
                if attempt == 4:
                    raise
                time.sleep(min(2 ** attempt, 10))
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        for done, _ in enumerate(pool.map(one, range(total)), 1):
            if done % 10 == 0 or done == total:
                print(json.dumps({'parts_complete_ordered': done, 'parts_total': total, 'seconds': round(time.perf_counter() - started, 1)}), flush=True)
    digest = hashlib.sha256()
    with target.open('wb') as out:
        for i in range(total):
            with (parts / f'{i:06d}').open('rb') as source:
                while block := source.read(1024 * 1024):
                    out.write(block)
                    digest.update(block)
    actual = digest.hexdigest()
    if sha256 and actual != sha256:
        raise ValueError(f'SHA256 mismatch: {actual} != {sha256}')
    record = {'url': url, 'size': size, 'sha256': actual, 'expected_sha256': sha256,
              'workers': workers, 'chunk_mb': chunk_mb, 'seconds': time.perf_counter() - started}
    pathlib.Path(str(target) + '.download.json').write_text(json.dumps(record, indent=2), encoding='utf-8')
    for p in parts.iterdir():
        p.unlink()
    parts.rmdir()
    print(json.dumps(record), flush=True)
    return record

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('url'); parser.add_argument('target'); parser.add_argument('--size', required=True, type=int)
    parser.add_argument('--sha256'); parser.add_argument('--workers', type=int, default=24)
    parser.add_argument('--chunk-mb', type=int, default=8)
    args = parser.parse_args()
    download(args.url, args.target, args.size, args.sha256, args.workers, args.chunk_mb)
