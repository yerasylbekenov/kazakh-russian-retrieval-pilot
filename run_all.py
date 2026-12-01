"""Replay the frozen computational pilot, retaining real stage logs.

Install requirements first. Default runs data, pinned model downloads, experiments,
and independent analysis. --stage verify checks existing core artifacts only.
Publication approval and human language review are never automated by this script.
"""
from __future__ import annotations
import argparse, datetime, hashlib, json, pathlib, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parent

def verify():
    stats = json.loads((ROOT/'data/dataset_statistics.json').read_text(encoding='utf-8'))
    for rel, expected in stats['hashes'].items():
        actual = hashlib.sha256((ROOT/rel).read_bytes()).hexdigest()
        if actual != expected:
            raise ValueError(f'Data hash mismatch: {rel}')
    print(json.dumps({'data_hashes_verified': len(stats['hashes']),
                      'sources': stats['evaluation_source_records'], 'queries': stats['queries']}))

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage', choices=['all','data','download','experiments','analysis','verify'], default='all')
    parser.add_argument('--skip-download', action='store_true', help='Use existing verified local model files')
    parser.add_argument('--refresh-source', action='store_true', help='Re-download pinned public raw source')
    parser.add_argument('--models', nargs='+', help='Predeclared model subset for experiments; defaults to all six')
    parser.add_argument('--bootstrap', type=int, default=5000)
    args = parser.parse_args()
    if args.stage == 'verify':
        verify(); return 0
    stages = ['data','download','experiments','analysis'] if args.stage == 'all' else [args.stage]
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    log_dir = ROOT/'results/execution_logs'; log_dir.mkdir(parents=True, exist_ok=True)
    events=[]
    for stage in stages:
        if stage == 'download' and args.skip_download:
            continue
        if stage == 'data':
            command = [sys.executable, 'src/prepare_dataset.py'] + (['--download'] if args.refresh_source else [])
        elif stage == 'download':
            dense = [x for x in (args.models or ['e5_small','bge_m3']) if x in ['e5_small','bge_m3']]
            if args.models and 'hybrid_rrf' in args.models and 'e5_small' not in dense:
                dense.append('e5_small')
            if not dense: continue
            command = [sys.executable, 'src/download_models.py', '--models', *dense]
        elif stage == 'experiments':
            verify()
            command = [sys.executable, 'src/run_experiments.py', '--timing-context', 'quiet_final']
            if args.models: command += ['--models', *args.models]
        else:
            command = [sys.executable, 'src/statistical_analysis.py', '--bootstrap', str(args.bootstrap), '--reproduce-dense']
        log_path = log_dir/f'replay_{stamp}_{stage}.log'
        print(f'Executing {stage}; log: {log_path}', flush=True)
        started = datetime.datetime.now(datetime.timezone.utc).isoformat()
        with log_path.open('w',encoding='utf-8') as stream:
            process = subprocess.Popen(command, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                       encoding='utf-8', errors='replace')
            for line in process.stdout:
                stream.write(line); stream.flush(); print(line,end='',flush=True)
            code = process.wait()
        events.append({'stage':stage,'command':command,'started_utc':started,
                       'finished_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
                       'exit_code':code,'log':str(log_path.relative_to(ROOT))})
        (log_dir/f'replay_{stamp}.json').write_text(json.dumps(events,indent=2),encoding='utf-8')
        # A corrupt preparation must stop all scoring. Model failures remain logged
        # while feasible experiments/independent analysis may still be attempted.
        if code and stage == 'data': return code
    return int(any(e['exit_code'] for e in events))

if __name__ == '__main__':
    raise SystemExit(main())
