"""Compare separately rerun inference with frozen rankings and effectiveness."""
from pathlib import Path
import datetime,hashlib,json
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[3]
FRESH=ROOT/'results/revision4/inference_replay'
MODELS=['bm25','word_tfidf','char_tfidf','e5_small','bge_m3','hybrid_rrf']
METRICS=['recall_at_1','recall_at_3','recall_at_5','recall_at_10','mrr_at_10','ndcg_at_10']
checks={};models={}
for model in MODELS:
    original=np.load(ROOT/f'results/raw/{model}_scores.npz',allow_pickle=False)
    fresh=np.load(FRESH/f'raw/{model}_scores.npz',allow_pickle=False)
    assert all(np.array_equal(original[k],fresh[k]) for k in ['query_ids','doc_ids'])
    error=np.abs(original['scores']-fresh['scores'])
    oldrank=pd.read_csv(ROOT/f'results/raw/{model}_rankings.csv')
    newrank=pd.read_csv(FRESH/f'raw/{model}_rankings.csv')
    order=['query_id','rank']
    oldrank=oldrank.sort_values(order).reset_index(drop=True)
    newrank=newrank.sort_values(order).reset_index(drop=True)
    rank_match=oldrank[['query_id','doc_id','rank']].equals(newrank[['query_id','doc_id','rank']])
    meta=json.loads((FRESH/f'raw/{model}_metadata.json').read_text(encoding='utf-8'))
    assert meta['status']=='complete' and meta['passes']==1
    assert meta['timing_context']=='revision4_verification_only' and not meta['latency_valid_for_publication']
    models[model]={'scores':int(error.size),'all_scores_exact':bool(np.array_equal(original['scores'],fresh['scores'])),
        'max_absolute_score_difference':float(error.max()),'all_top10_ranks_match':bool(rank_match),
        'top10_rows':len(newrank),'metadata_sha256':hashlib.sha256((FRESH/f'raw/{model}_metadata.json').read_bytes()).hexdigest()}
    checks[model+'_top10']=bool(rank_match)
old=pd.read_csv(ROOT/'results/metrics.csv').sort_values(['model','condition']).reset_index(drop=True)
new=pd.read_csv(FRESH/'metrics.csv').sort_values(['model','condition']).reset_index(drop=True)
assert old[['model','condition']].equals(new[['model','condition']])
checks['all180_primary_aggregate_metric_cells_match']=bool(np.allclose(old[METRICS],new[METRICS],rtol=0,atol=1e-12))
oldpq=pd.read_csv(ROOT/'results/per_query_metrics.csv').sort_values(['model','query_id']).reset_index(drop=True)
newpq=pd.read_csv(FRESH/'per_query_metrics.csv').sort_values(['model','query_id']).reset_index(drop=True)
checks['all12150_query_metric_rows_match']=bool(np.allclose(oldpq[METRICS],newpq[METRICS],rtol=0,atol=1e-12))
baseline=json.loads((ROOT/'analysis/revision3/pre_revision_preservation_manifest.json').read_text(encoding='utf-8'))['primary_files_sha256']
checks['all43_primary_bytes_unchanged']=all(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==s for p,s in baseline.items())
report={'completed_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
    'decision':'PASS' if all(checks.values()) else 'FAIL','checks':checks,'models':models,
    'fresh_model_calls':12150,'primary_latency_calls_not_replaced':36450,
    'interpretation':'AI-operated computational replay; not human/manual verification. Fresh one-pass timings are verification-only and do not replace the original reported three-pass timings.',
    'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
(ROOT/'agents/lead/revision4/INFERENCE_REPLAY_VERIFICATION.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(report,indent=2))
assert all(checks.values())
