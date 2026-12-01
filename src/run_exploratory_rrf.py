"""Author-requested POSTHOC exploratory RRF ablation from frozen score caches.

Exclude BM25 scores <=0 from its rank list, retain the positive-score order,
and fuse with full E5 ranks at equal weight and k=60. No model inference or
latency benchmark is performed. Primary data/config/code/results are read-only.

Reproduce: python src/run_exploratory_rrf.py --output-dir results/exploratory_rrf_replay
"""
from __future__ import annotations

import argparse
import csv
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
import logging
from pathlib import Path
import sys
import time
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

from evaluate import METRIC_COLUMNS, metrics_for_ranking


ROOT = Path(__file__).resolve().parents[1]
MODEL = 'hybrid_rrf_positive_only_exploratory'
K = 60


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def stable_rank(scores: np.ndarray) -> np.ndarray:
    """Inputs have ascending doc_id columns; exact ties retain that order."""
    if not np.isfinite(scores).all():
        raise ValueError('Non-finite score')
    return np.argsort(-scores, kind='stable')


def full_rank_rrf(lexical: np.ndarray, dense: np.ndarray, k: int = K) -> np.ndarray:
    n = len(dense)
    reciprocal = 1.0 / (k + np.arange(1, n + 1))
    result = np.zeros(n, dtype=np.float64)
    result[stable_rank(lexical)] += reciprocal
    result[stable_rank(dense)] += reciprocal
    return result


def positive_only_rrf(lexical: np.ndarray, dense: np.ndarray, k: int = K) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return fused scores, retained positive lexical ranks, full dense ranks."""
    if lexical.shape != dense.shape or lexical.ndim != 1:
        raise ValueError('Lexical/dense score vectors must have identical1D shape')
    lexical_rank = stable_rank(lexical)
    positive_rank = lexical_rank[lexical[lexical_rank] > 0]
    dense_rank = stable_rank(dense)
    scores = np.zeros(len(dense), dtype=np.float64)
    scores[dense_rank] += 1.0 / (k + np.arange(1, len(dense) + 1))
    scores[positive_rank] += 1.0 / (k + np.arange(1, len(positive_rank) + 1))
    return scores, positive_rank, dense_rank


def tie_diagnostics(scores: np.ndarray) -> dict:
    counts = np.unique(scores, return_counts=True)[1]
    return {
        'tied_document_count': int(counts[counts > 1].sum()),
        'tied_score_group_count': int((counts > 1).sum()),
        'maximum_tie_group_size': int(counts.max()),
    }


def self_test() -> dict:
    dense = np.array([0.2, 0.8, 0.4, 0.1])
    empty, retained, dense_rank = positive_only_rrf(np.zeros(4), dense)
    assert len(retained) == 0
    assert np.array_equal(stable_rank(empty), stable_rank(dense))
    assert np.array_equal(dense_rank, np.array([1, 2, 0, 3]))
    lexical = np.array([0.0, 2.0, 2.0, 1.0])
    fused, retained, dense_rank = positive_only_rrf(lexical, dense)
    assert np.array_equal(retained, np.array([1, 2, 3]))
    dense_only, _, _ = positive_only_rrf(np.zeros(4), dense)
    increments = fused - dense_only
    assert increments[0] == 0.0
    assert np.allclose(increments[retained], 1.0 / (K + np.arange(1, 4)), rtol=0, atol=1e-17)
    all_positive = np.array([3.0, 1.0, 2.0, 4.0])
    positive, _, _ = positive_only_rrf(all_positive, dense)
    assert np.array_equal(positive, full_rank_rrf(all_positive, dense))
    return {'status': 'PASS', 'checks': ['empty_branch_exact_dense_full_order', 'positive_order_and_doc_id_ties_retained', 'zero_score_docs_receive_no_lexical_increment', 'all_positive_matches_original_full_rank_rrf']}


def frozen_snapshot() -> dict[str, str]:
    files = list((ROOT / 'results' / 'raw').glob('*'))
    files += [ROOT / 'results' / name for name in ['metrics.csv', 'per_query_metrics.csv']]
    files += [ROOT / 'data' / name for name in ['queries.csv', 'corpus.jsonl', 'qrels.csv']]
    files += [ROOT / 'configs' / 'experiment.yaml', ROOT / 'RESEARCH_PROTOCOL.md']
    files += list((ROOT / 'configs').glob('PROTOCOL_AMENDMENT_*.md'))
    files += list((ROOT / 'src' / 'retrievers').glob('*.py'))
    files += [ROOT / 'src' / name for name in ['run_experiments.py', 'evaluate.py']]
    return {str(path.relative_to(ROOT)).replace('\\', '/'): sha256(path) for path in sorted(files) if path.is_file()}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', default='results/exploratory_rrf')
    args = parser.parse_args()
    out = (ROOT / args.output_dir).resolve()
    relative = out.relative_to(ROOT / 'results')
    if not relative.parts or not relative.parts[0].startswith('exploratory_rrf'):
        raise ValueError('Output must be a separate results/exploratory_rrf* directory')
    if (out / 'metrics.csv').exists():
        raise FileExistsError('Choose a fresh exploratory output directory; existing results will not be overwritten')
    out.mkdir(parents=True, exist_ok=True)
    (out / 'raw').mkdir(exist_ok=True)
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s', handlers=[logging.FileHandler(out / 'execution.log', encoding='utf-8'), logging.StreamHandler(sys.stdout)])
    started = time.perf_counter()
    started_utc = datetime.now(timezone.utc).isoformat()
    before = frozen_snapshot()
    (out / 'primary_snapshot_before.json').write_text(json.dumps(before, indent=2), encoding='utf-8')
    logging.info('Author-requested posthoc positive-only BM25 RRF ablation; no inference or latency measurement')
    checks = self_test()
    (out / 'self_test.json').write_text(json.dumps(checks, indent=2), encoding='utf-8')
    inputs = {name: ROOT / 'results' / 'raw' / f'{name}_scores.npz' for name in ['bm25', 'e5_small', 'hybrid_rrf']}
    arrays = {}
    for model, path in inputs.items():
        with np.load(path, allow_pickle=False) as data:
            arrays[model] = {key: data[key].copy() for key in ['scores', 'query_ids', 'doc_ids']}
        metadata = json.loads(path.with_name(f'{model}_metadata.json').read_text(encoding='utf-8'))
        if sha256(path) != metadata['raw_sha256'][path.name]:
            raise ValueError(f'{model}: frozen score hash mismatch')
        for key, data_name in [('corpus','corpus.jsonl'),('queries','queries.csv'),('qrels','qrels.csv')]:
            if sha256(ROOT / 'data' / data_name) != metadata['data_sha256'][key]:
                raise ValueError(f'{model}: input data changed')
    query_ids = arrays['bm25']['query_ids']
    doc_ids = arrays['bm25']['doc_ids']
    for model in ['e5_small', 'hybrid_rrf']:
        if not all(np.array_equal(arrays[model][key], arrays['bm25'][key]) for key in ['query_ids','doc_ids']):
            raise ValueError(f'{model}: cache query/doc IDs/order differ')
    if doc_ids.tolist() != sorted(doc_ids.tolist()):
        raise ValueError('Document IDs must be sorted for stable ties')
    queries = pd.read_csv(ROOT / 'data' / 'queries.csv', keep_default_na=False, dtype=str)
    query_metadata = queries.set_index('query_id').to_dict('index')
    if set(query_ids) != set(query_metadata):
        raise ValueError('Cache/evaluation query IDs differ')
    qrels = pd.read_csv(ROOT / 'data' / 'qrels.csv', dtype={'query_id':str,'doc_id':str})
    judgments = {qid: {row.doc_id: float(row.relevance) for row in group.itertuples()} for qid, group in qrels.groupby('query_id', sort=False)}
    config = {
        'label': 'AUTHOR-REQUESTED POSTHOC EXPLORATORY ABLATION', 'started_utc': started_utc,
        'client_timezone': 'Asia/Qyzylorda', 'client_local_datetime': datetime.now(ZoneInfo('Asia/Qyzylorda')).isoformat(),
        'primary_protocol_modified': False, 'primary_results_replaced': False,
        'lexical_branch': 'Only BM25 score>0 documents, maintaining descending score/doc_id order; one-based positive ranks',
        'dense_branch': 'All documents in cached E5 descending-score/doc_id order',
        'rrf_k': K, 'weights': [1,1], 'selection_or_tuning': 'No parameter sweep; the author specified this single ablation after primary results',
        'conditions': sorted(queries['condition'].unique()), 'source_count': int(queries['source_id'].nunique()),
        'query_count': len(query_ids), 'document_count': len(doc_ids),
        'human_linguistic_validation_completed': False,
        'new_model_inference_performed': False, 'new_query_latency_measured': False,
        'input_sha256': {str(path.relative_to(ROOT)).replace('\\','/'): sha256(path) for path in inputs.values()},
        'data_sha256': {str(path.relative_to(ROOT)).replace('\\','/'): sha256(path) for path in [ROOT/'data'/'queries.csv',ROOT/'data'/'corpus.jsonl',ROOT/'data'/'qrels.csv']},
        'new_script_sha256': sha256(Path(__file__)), 'metric_code_sha256': sha256(ROOT / 'src' / 'evaluate.py'),
        'python': sys.version, 'versions': {name: importlib.metadata.version(name) for name in ['numpy','pandas']},
    }
    (out / 'config.json').write_text(json.dumps(config, indent=2), encoding='utf-8')
    all_scores = np.zeros(arrays['bm25']['scores'].shape, dtype=np.float64)
    rows, comparison_rows, diagnostic_rows, ranking_rows = [], [], [], []
    original_score_identity = True
    for i, query_id in enumerate(query_ids):
        qmeta = query_metadata[str(query_id)]
        common = {'query_id': str(query_id), 'source_id': qmeta['source_id'], 'condition': qmeta['condition'], 'domain': qmeta['domain']}
        bm25, dense = arrays['bm25']['scores'][i], arrays['e5_small']['scores'][i]
        fused, positive_rank, dense_rank = positive_only_rrf(bm25, dense)
        rank = stable_rank(fused)
        all_scores[i] = fused
        reconstructed_primary = full_rank_rrf(bm25, dense)
        original_scores = arrays['hybrid_rrf']['scores'][i]
        if not np.array_equal(reconstructed_primary, original_scores):
            original_score_identity = False
            raise AssertionError(f'{query_id}: full-rank reconstruction differs from saved primary hybrid scores')
        original_rank = stable_rank(original_scores)
        new_metrics = metrics_for_ranking(doc_ids[rank[:10]].tolist(), judgments[str(query_id)])
        original_metrics = metrics_for_ranking(doc_ids[original_rank[:10]].tolist(), judgments[str(query_id)])
        dense_metrics = metrics_for_ranking(doc_ids[dense_rank[:10]].tolist(), judgments[str(query_id)])
        empty = len(positive_rank) == 0
        equals_dense_full = bool(np.array_equal(rank, dense_rank))
        if empty and not equals_dense_full:
            raise AssertionError(f'{query_id}: empty lexical branch did not exactly preserve full E5 ranking')
        rows.append({'model': MODEL, **common, **new_metrics})
        for name, values in [(MODEL,new_metrics),('hybrid_rrf',original_metrics),('e5_small',dense_metrics)]:
            comparison_rows.append({'model':name, **common, **values})
        diagnostics = {
            **common, 'positive_bm25_document_count': len(positive_rank),
            'zero_bm25_document_count': int((bm25 == 0).sum()), 'negative_bm25_document_count': int((bm25 < 0).sum()),
            'empty_lexical_branch': empty, 'filtered_full_ranking_equals_e5': equals_dense_full,
            'filtered_full_ranking_equals_original_rrf': bool(np.array_equal(rank, original_rank)),
            'filtered_top10_equals_e5': bool(np.array_equal(rank[:10], dense_rank[:10])),
            'filtered_top10_equals_original_rrf': bool(np.array_equal(rank[:10], original_rank[:10])),
            'delta_mrr_vs_original_rrf': new_metrics['mrr_at_10'] - original_metrics['mrr_at_10'],
            'delta_mrr_vs_e5': new_metrics['mrr_at_10'] - dense_metrics['mrr_at_10'],
            **{f'filtered_{key}': value for key,value in tie_diagnostics(fused).items()},
            **{f'original_rrf_{key}': value for key,value in tie_diagnostics(original_scores).items()},
            **{f'bm25_{key}': value for key,value in tie_diagnostics(bm25).items()},
        }
        diagnostic_rows.append(diagnostics)
        for position, index in enumerate(rank[:10], start=1):
            ranking_rows.append({'model':MODEL, **common, 'doc_id':str(doc_ids[index]), 'rank':position, 'score':float(fused[index])})
    per_query = pd.DataFrame(rows)
    comparisons = pd.DataFrame(comparison_rows)
    diagnostics = pd.DataFrame(diagnostic_rows)
    per_query.to_csv(out / 'per_query_metrics.csv', index=False, float_format='%.12g')
    comparisons.to_csv(out / 'comparison_per_query_metrics.csv', index=False, float_format='%.12g')
    diagnostics.to_csv(out / 'query_diagnostics.csv', index=False, float_format='%.12g')
    pd.DataFrame(ranking_rows).to_csv(out / 'raw' / 'rankings.csv', index=False, float_format='%.17g')
    np.savez_compressed(out / 'raw' / 'scores.npz', scores=all_scores, query_ids=query_ids, doc_ids=doc_ids)
    aggregates = comparisons.groupby(['model','condition'], sort=True)[METRIC_COLUMNS].mean().reset_index()
    counts = comparisons.groupby(['model','condition']).size().rename('query_count').reset_index()
    aggregates = aggregates.merge(counts, on=['model','condition'])
    aggregates[aggregates['model'] == MODEL].to_csv(out / 'metrics.csv', index=False, float_format='%.12g')
    aggregates.to_csv(out / 'comparison_metrics.csv', index=False, float_format='%.12g')
    overall = comparisons.groupby('model',sort=True)[METRIC_COLUMNS].mean().reset_index()
    overall['query_count'] = len(query_ids)
    overall['source_count'] = int(queries['source_id'].nunique())
    overall.to_csv(out / 'overall_metrics.csv', index=False, float_format='%.12g')
    difference_rows = []
    for condition in sorted(queries['condition'].unique()):
        indexed = aggregates[aggregates['condition'] == condition].set_index('model')
        subset = diagnostics[diagnostics['condition'] == condition]
        for baseline in ['hybrid_rrf','e5_small']:
            deltas = subset['delta_mrr_vs_original_rrf' if baseline == 'hybrid_rrf' else 'delta_mrr_vs_e5']
            difference_rows.append({'condition':condition,'comparison':f'{MODEL}_minus_{baseline}','query_count':len(subset), **{f'delta_{metric}':float(indexed.loc[MODEL,metric] - indexed.loc[baseline,metric]) for metric in METRIC_COLUMNS},'mrr_better_queries':int((deltas>0).sum()),'mrr_equal_queries':int((deltas==0).sum()),'mrr_worse_queries':int((deltas<0).sum())})
    pd.DataFrame(difference_rows).to_csv(out / 'condition_differences.csv', index=False, float_format='%.12g')
    branch_summary = diagnostics.groupby('condition',sort=True).agg(query_count=('query_id','size'),empty_lexical_queries=('empty_lexical_branch','sum'),full_ranking_equals_e5=('filtered_full_ranking_equals_e5','sum'),top10_equals_e5=('filtered_top10_equals_e5','sum'),mean_positive_bm25_documents=('positive_bm25_document_count','mean'),mean_filtered_tied_documents=('filtered_tied_document_count','mean'),mean_original_rrf_tied_documents=('original_rrf_tied_document_count','mean')).reset_index()
    branch_summary.to_csv(out / 'branch_and_tie_summary.csv', index=False, float_format='%.12g')
    ru_empty = diagnostics[(diagnostics['condition']=='ru') & diagnostics['empty_lexical_branch']]
    empty_identity = {'all_conditions_empty_branch_queries':int(diagnostics['empty_lexical_branch'].sum()),'all_empty_branch_full_ranking_equals_e5':bool(diagnostics.loc[diagnostics['empty_lexical_branch'],'filtered_full_ranking_equals_e5'].all()),'russian_empty_lexical_queries':len(ru_empty),'russian_empty_full_ranking_equals_e5':int(ru_empty['filtered_full_ranking_equals_e5'].sum()),'russian_expected269_verified':len(ru_empty)==269,'original_full_rank_score_reconstruction_exact':original_score_identity}
    if len(ru_empty) != 269:
        raise AssertionError('Unexpected Russian empty lexical branch count; investigate, do not silently change data')
    after = frozen_snapshot()
    (out / 'primary_snapshot_after.json').write_text(json.dumps(after, indent=2), encoding='utf-8')
    if before != after:
        raise AssertionError('Frozen primary artifacts changed during exploratory calculation')
    validation = {'status':'PASS','self_test':checks,'empty_branch_identity':empty_identity,'primary_artifacts_unchanged':True,'primary_artifact_count':len(before),'per_query_metric_rows':len(per_query),'comparison_per_query_rows':len(comparisons),'aggregate_condition_rows':len(aggregates[aggregates['model']==MODEL]),'raw_top10_rows':len(ranking_rows),'new_model_inference_performed':False,'new_latency_claims':False}
    (out / 'validation.json').write_text(json.dumps(validation,indent=2),encoding='utf-8')
    finished = {'started_utc':started_utc,'finished_utc':datetime.now(timezone.utc).isoformat(),'offline_analysis_wall_s':time.perf_counter()-started,'note':'Offline cache analysis elapsed time, NOT query latency or new model inference time','output_sha256':{str(path.relative_to(out)).replace('\\','/'):sha256(path) for path in sorted(out.rglob('*')) if path.is_file() and path.name!='execution.log'}}
    (out / 'run_manifest.json').write_text(json.dumps(finished,indent=2),encoding='utf-8')
    summary = '# Author-requested posthoc exploratory RRF ablation\n\n'
    summary += 'This single ablation was requested after inspecting the primary results. It is exploratory, uses all five frozen conditions and keeps equal weights/k=60. No primary data, protocol, code, settings or results were replaced. It reuses validated cached scores; no model inference or query-latency benchmark was performed. Human linguistic validation remains unperformed.\n\n'
    summary += '## Effectiveness across all conditions\n\n| Condition | Original full-rank RRF MRR@10 | Positive-only lexical RRF MRR@10 | E5 MRR@10 | Difference vs original RRF |\n| --- | ---: | ---: | ---: | ---: |\n'
    for condition in sorted(queries['condition'].unique()):
        table = aggregates[aggregates['condition']==condition].set_index('model')
        delta = table.loc[MODEL,'mrr_at_10']-table.loc['hybrid_rrf','mrr_at_10']
        summary += f"| {condition} | {table.loc['hybrid_rrf','mrr_at_10']:.6f} | {table.loc[MODEL,'mrr_at_10']:.6f} | {table.loc['e5_small','mrr_at_10']:.6f} | {delta:+.6f} |\n"
    indexed = overall.set_index('model')
    summary += f"\nAcross all {len(query_ids)} queries (equal condition sizes;405 source groups), mean MRR@10 is {indexed.loc[MODEL,'mrr_at_10']:.6f} for the ablation, {indexed.loc['hybrid_rrf','mrr_at_10']:.6f} for original RRF and {indexed.loc['e5_small','mrr_at_10']:.6f} for E5. All six effectiveness metrics and query-level improvements/ties/harms are in the CSVs. No statistical-significance or population-level causal claim is made here.\n\n"
    summary += '## Empty branches and score ties\n\n'
    summary += f"Exactly {len(ru_empty)} of405 Russian queries have no positive BM25 score. The ablation preserves the full E5 ranking exactly for all {len(ru_empty)}, and for every empty lexical branch across all conditions. `query_diagnostics.csv` verifies all405 ranks, not only top10; `branch_and_tie_summary.csv` reports positive-branch sizes and tied-score document counts for every condition. Original full-rank RRF scores were exactly reconstructed from the same caches before comparison. The mechanistic effect applies to this declared rank-fusion rule and frozen pilot data; it does not establish effectiveness for all customer-support traffic.\n\n"
    summary += '## Reproducibility and boundaries\n\n`config.json` records the posthoc status, date, unchanged input hashes and source hashes. `validation.json` reports executed meaningful tests, empty-branch identity and unchanged primary snapshots. `raw/scores.npz` and `raw/rankings.csv` contain actual calculated outputs. `metrics.csv` has five condition rows and six effectiveness metrics; comparisons and all2025 query-level values are retained. Independent auditing/statistical interpretation remains the statistician\'s task.\n'
    (out / 'SUMMARY.md').write_text(summary,encoding='utf-8')
    logging.info('Completed: %s query rows, five condition aggregates; Russian empty branches=%s, exact E5 identity=%s; primary unchanged',len(per_query),len(ru_empty),empty_identity['russian_empty_full_ranking_equals_e5'])
    print(json.dumps(validation,indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
