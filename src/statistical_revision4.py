"""Fresh score/qrel reevaluation and descriptive Russian fusion subgroup audit.

Writes only analysis/revision4/. No production retriever/evaluator imports,
model inference, benchmark timing or data modification.
"""
from __future__ import annotations
import os
for key in ['OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS']:os.environ[key]='1'
import argparse,collections,csv,datetime,hashlib,json,math,pathlib,re,time
import numpy as np

ROOT=pathlib.Path(__file__).resolve().parents[1];OUT=ROOT/'analysis/revision4'
CONDITIONS=['kk','ru','code_switched','letter_fold','typo']
MODELS=['bm25','word_tfidf','char_tfidf','e5_small','bge_m3','hybrid_rrf']
NEW='hybrid_rrf_positive_only_exploratory'
METRICS=['recall_at_1','recall_at_3','recall_at_5','recall_at_10','mrr_at_10','ndcg_at_10']
TOKEN=re.compile(r'(?u)\b\w\w+\b')
OPTIONAL_PRIVATE_MANUSCRIPT='manuscript/article_v3.md'

def sha(path):
    h=hashlib.sha256()
    with pathlib.Path(path).open('rb') as f:
        while block:=f.read(1024*1024):h.update(block)
    return h.hexdigest()
def csv_read(path):
    with pathlib.Path(path).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def csv_write(path,rows):
    with pathlib.Path(path).open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def save(path,value):pathlib.Path(path).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def terms(text):return TOKEN.findall(text.lower())

def snapshot(public_audit=False):
    old=json.loads((ROOT/'analysis/revision3/pre_revision_preservation_manifest.json').read_text(encoding='utf-8'))['primary_files_sha256']
    if len(old)!=43:raise ValueError('Expected the unchanged 43-artifact primary guard')
    if not all((ROOT/p).is_file() and sha(ROOT/p)==value for p,value in old.items()):raise ValueError('Original primary artifact missing or changed')
    path=OUT/'preservation_before.json'
    if path.exists():
        before=json.loads(path.read_text(encoding='utf-8'))['file_sha256']
        if not set(old)<=set(before) or any(before[p]!=value for p,value in old.items()):raise ValueError('Primary guard differs from original preservation baseline')
        if OPTIONAL_PRIVATE_MANUSCRIPT not in before:raise ValueError('Preservation baseline must retain the explicit private manuscript entry')
    else:
        if public_audit:raise ValueError('Public audit requires the shipped unchanged preservation_before.json baseline')
        if not (ROOT/OPTIONAL_PRIVATE_MANUSCRIPT).is_file():raise ValueError('Private v3 manuscript is required for the default local audit')
        files=sorted((ROOT/'analysis/revision3').rglob('*'))+sorted((ROOT/'results/exploratory_rrf').rglob('*'))+[ROOT/OPTIONAL_PRIVATE_MANUSCRIPT,ROOT/'src/statistical_revision3.py']
        before={str(p.relative_to(ROOT)).replace('\\','/'):sha(p) for p in files if p.is_file()};before.update(old)
        save(path,{'started_utc':now(),'client_date':'2026-12-02','original_primary_count':len(old),'preserved_file_count':len(before),'file_sha256':before})
    protected={};omitted=[]
    for p,value in before.items():
        target=ROOT/p
        if public_audit and p==OPTIONAL_PRIVATE_MANUSCRIPT and not target.exists():
            omitted.append(p);continue
        if not target.is_file() or sha(target)!=value:raise ValueError(f'Previously snapshotted artifact missing or changed: {p}')
        protected[p]=value
    return protected,omitted,len(before)

def metrics(order,positive):
    position=next(i+1 for i,did in enumerate(order) if did==positive)
    result={f'recall_at_{k}':int(position<=k) for k in [1,3,5,10]}
    result['mrr_at_10']=1/position if position<=10 else 0.0
    result['ndcg_at_10']=1/math.log2(position+1) if position<=10 else 0.0
    return position,result

def token_class(token):
    latin=bool(re.search('[a-z]',token));cyrillic=bool(re.search('[а-яёәғқңөұүһі]',token));digit=any(c.isdigit() for c in token)
    if token.isdecimal():return 'numerals'
    if latin and cyrillic:return 'mixed_Latin_Cyrillic_form'
    if latin:return 'Latin_alphanumeric' if digit else 'Latin_letters_or_abbreviation'
    if cyrillic:return 'Cyrillic_alphanumeric' if digit else 'shared_Cyrillic_form_not_automatically_borrowing'
    return 'other_word_token'

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--public-audit',action='store_true',help='Allow only the omitted private manuscript/article_v3.md to be absent; all scientific/primary guards remain strict.')
    args=parser.parse_args()
    started=time.perf_counter();OUT.mkdir(parents=True,exist_ok=True);before,optional_omissions,baseline_count=snapshot(args.public_audit)
    queries=csv_read(ROOT/'data/queries.csv');qmap={r['query_id']:r for r in queries}
    corpus=[json.loads(line) for line in (ROOT/'data/corpus.jsonl').read_text(encoding='utf-8').splitlines() if line.strip()]
    docs={r['doc_id']:r['text'] for r in corpus};dids=sorted(docs);ids=np.array(dids)
    relevant={r['query_id']:r['doc_id'] for r in csv_read(ROOT/'data/qrels.csv') if float(r['relevance'])>0}
    assert len(qmap)==len(relevant)==2025 and len(docs)==405
    paths={m:ROOT/f'results/raw/{m}_scores.npz' for m in MODELS};paths[NEW]=ROOT/'results/exploratory_rrf/raw/scores.npz'
    scores={};orders={};fresh=[]
    for model,path in paths.items():
        with np.load(path,allow_pickle=False) as z:
            assert z['query_ids'].tolist()==[q['query_id'] for q in queries] and z['doc_ids'].tolist()==dids
            scores[model]=z['scores'].copy()
        assert scores[model].shape==(2025,405)
        model_orders=[]
        for i,q in enumerate(queries):
            order=np.lexsort((ids,-scores[model][i]));model_orders.append(order)
            rank,values=metrics([dids[int(j)] for j in order],relevant[q['query_id']])
            fresh.append({'model':model,'query_id':q['query_id'],'source_id':q['source_id'],'condition':q['condition'],'domain':q['domain'],'intended_full_rank':rank,**values})
        orders[model]=np.array(model_orders)
    lookup={(r['model'],r['query_id']):r for r in fresh}
    reported=csv_read(ROOT/'results/per_query_metrics.csv')+csv_read(ROOT/'results/exploratory_rrf/per_query_metrics.csv')
    maximum_metric_error=max(abs(float(r[key])-lookup[(r['model'],r['query_id'])][key]) for r in reported for key in METRICS)
    assert maximum_metric_error<5e-10
    csv_write(OUT/'fresh_per_query_metrics.csv',fresh)
    aggregates=[]
    for model in MODELS+[NEW]:
        for condition in CONDITIONS:
            rows=[r for r in fresh if r['model']==model and r['condition']==condition]
            aggregates.append({'model':model,'condition':condition,'query_count':len(rows),**{key:float(np.mean([r[key] for r in rows])) for key in METRICS}})
    csv_write(OUT/'fresh_condition_metrics.csv',aggregates)
    sources=sorted({q['source_id'] for q in queries});rng=np.random.default_rng(20261201);sample=rng.integers(0,405,size=(5000,405))
    old_contrasts={(r['left'],r['right'],r['condition']):r for r in csv_read(ROOT/'analysis/paired_comparisons.csv')}
    revised_p={(r['left'],r['right'],r['condition']):r for r in csv_read(ROOT/'analysis/revision3/primary_pvalues_99999.csv')}
    table3=[]
    for condition in CONDITIONS:
        delta=np.array([lookup[('hybrid_rrf',f'{s}__{condition}')]['mrr_at_10']-lookup[('e5_small',f'{s}__{condition}')]['mrr_at_10'] for s in sources])
        lo,hi=np.quantile(delta[sample].mean(axis=1),[.025,.975]);old=old_contrasts[('hybrid_rrf','e5_small',condition)]
        assert max(abs(float(delta.mean())-float(old['absolute_difference'])),abs(lo-float(old['ci_low'])),abs(hi-float(old['ci_high'])))<1e-14
        table3.append({'condition':condition,'fresh_rrf_minus_e5':float(delta.mean()),'fresh_ci95_low':float(lo),'fresh_ci95_high':float(hi),'bootstrap_replicates':5000,'seed':20261201,'unchanged_v3_holm_p_estimate':float(revised_p[('hybrid_rrf','e5_small',condition)]['p_holm_15_estimate']),'p_provenance':'v3_99999_draws_reused; no_new_p_test'})
    csv_write(OUT/'table3_fresh_recheck.csv',table3)
    figure2=[];original_runtime={r['model']:r for r in csv_read(ROOT/'analysis/runtime_summary.csv')}
    for model in MODELS:
        means=[next(r['mrr_at_10'] for r in aggregates if r['model']==model and r['condition']==c) for c in CONDITIONS]
        calls=csv_read(ROOT/f'results/raw/{model}_latency.csv');lat=[float(r['latency_ms']) for r in calls]
        mean=float(np.mean(means));median=float(np.median(lat));p95=float(np.quantile(lat,.95))
        assert abs(mean-float(original_runtime[model]['equal_condition_mrr_at_10']))<1e-14 and median==float(original_runtime[model]['all_call_latency_median_ms'])
        figure2.append({'model':model,**{c:means[i] for i,c in enumerate(CONDITIONS)},'fresh_equal_condition_mean':mean,'saved_call_latency_median_ms':median,'saved_call_latency_p95_ms':p95,'latency_calls':len(calls),'new_benchmark_performed':False})
    csv_write(OUT/'figure2_fresh_recheck.csv',figure2)
    bge=[r for r in fresh if r['model']=='bge_m3' and r['condition']=='kk'];domains=[]
    for domain in sorted({r['domain'] for r in bge}):
        group=[r for r in bge if r['domain']==domain];mean=float(np.mean([r['mrr_at_10'] for r in group]))
        domains.append({'domain':domain,'n':len(group),'fresh_bge_kazakh_mrr':mean,'weighted_contribution':len(group)*mean/405})
    weighted=sum(r['weighted_contribution'] for r in domains);direct=float(np.mean([r['mrr_at_10'] for r in bge]));assert abs(weighted-direct)<1e-14
    csv_write(OUT/'bge_domain_weighted_fresh_recheck.csv',domains)
    # Exact token overlaps are mechanical evidence, not linguistic adjudication.
    counters=[collections.Counter(terms(docs[d])) for d in dids];dtokens=[set(c) for c in counters];vocab=set().union(*dtokens)
    df=collections.Counter(t for c in counters for t in c);length=np.array([sum(c.values()) for c in counters]);avg=float(length.mean())
    ru=[];token_rows=[];max_bm25_error=0.0
    for i,q in enumerate(queries):
        if q['condition']!='ru':continue
        positive_count=int(np.count_nonzero(scores['bm25'][i]>0));empty=positive_count==0
        ef=lookup[('e5_small',q['query_id'])];nf=lookup[(NEW,q['query_id'])]
        bo=orders['bm25'][i];eo=orders['e5_small'][i];no=orders[NEW][i];pi=dids.index(relevant[q['query_id']])
        qt=collections.Counter(terms(q['text']));matched=sorted(set(qt)&vocab)
        reconstructed=np.array([sum(qtf*math.log1p((405-df[t]+.5)/(df[t]+.5))*dc[t]*2.2/(dc[t]+1.2*(.25+.75*length[j]/avg)) for t,qtf in qt.items() if dc[t]) for j,dc in enumerate(counters)])
        bmerr=float(np.max(np.abs(reconstructed-scores['bm25'][i])));max_bm25_error=max(max_bm25_error,bmerr)
        assert bmerr<1e-12 and empty==(not matched)
        if empty:assert np.array_equal(no,eo) and nf['mrr_at_10']==ef['mrr_at_10']
        top_b=int(bo[0]);top_e=int(eo[0]);top_n=int(no[0])
        row={'query_id':q['query_id'],'source_id':q['source_id'],'domain':q['domain'],'query_ru':q['text'],'subgroup':'empty_lexical' if empty else 'positive_lexical','positive_bm25_documents':positive_count,'e5_mrr_at_10':ef['mrr_at_10'],'filtered_rrf_mrr_at_10':nf['mrr_at_10'],'filtered_minus_e5':nf['mrr_at_10']-ef['mrr_at_10'],'e5_intended_rank':ef['intended_full_rank'],'filtered_intended_rank':nf['intended_full_rank'],'all_exact_corpus_matches':json.dumps(matched,ensure_ascii=False),'match_form_classes':json.dumps(sorted({token_class(t) for t in matched}),ensure_ascii=False),'intended_doc_id':dids[pi],'intended_answer':docs[dids[pi]],'intended_matched_tokens':json.dumps(sorted(set(qt)&dtokens[pi]),ensure_ascii=False),'bm25_top1_doc_id':dids[top_b],'bm25_top1_answer':docs[dids[top_b]],'bm25_top1_matched_tokens':json.dumps(sorted(set(qt)&dtokens[top_b]),ensure_ascii=False),'e5_top1_doc_id':dids[top_e],'e5_top1_answer':docs[dids[top_e]],'e5_top1_matched_tokens':json.dumps(sorted(set(qt)&dtokens[top_e]),ensure_ascii=False),'filtered_top1_doc_id':dids[top_n],'filtered_top1_answer':docs[dids[top_n]],'filtered_top1_matched_tokens':json.dumps(sorted(set(qt)&dtokens[top_n]),ensure_ascii=False),'max_independent_bm25_score_error':bmerr}
        ru.append(row)
        if not empty:
            for t in matched:token_rows.append({'query_id':q['query_id'],'source_id':q['source_id'],'token':t,'orthographic_class':token_class(t),'matching_documents':df[t],'matches_intended_answer':t in dtokens[pi],'matches_bm25_top1':t in dtokens[top_b],'matches_e5_top1':t in dtokens[top_e],'matches_filtered_top1':t in dtokens[top_n],'linguistic_status':'mechanical_surface_form_only; borrowing_not_human_adjudicated'})
    positive=[r for r in ru if r['subgroup']=='positive_lexical'];empty=[r for r in ru if r['subgroup']=='empty_lexical'];assert len(positive)==136 and len(empty)==269
    csv_write(OUT/'russian_all405_querywise.csv',ru);csv_write(OUT/'russian_positive136_querywise.csv',positive);csv_write(OUT/'russian_positive136_matched_tokens.csv',token_rows)
    subgroups=[]
    for label,group in [('empty_lexical',empty),('positive_lexical',positive),('all_Russian',ru)]:
        differences=[r['filtered_minus_e5'] for r in group]
        subgroups.append({'subgroup':label,'n':len(group),'e5_mean_mrr_at_10':float(np.mean([r['e5_mrr_at_10'] for r in group])),'filtered_mean_mrr_at_10':float(np.mean([r['filtered_rrf_mrr_at_10'] for r in group])),'filtered_minus_e5_mean':float(np.mean(differences)),'wins':sum(d>0 for d in differences),'losses':sum(d<0 for d in differences),'ties':sum(d==0 for d in differences)})
    csv_write(OUT/'russian_subgroup_summary.csv',subgroups)
    classes=[]
    for category in sorted({r['orthographic_class'] for r in token_rows}):
        group=[r for r in token_rows if r['orthographic_class']==category]
        classes.append({'orthographic_class':category,'query_token_match_rows':len(group),'distinct_tokens':len({r['token'] for r in group}),'queries_with_this_class':len({r['query_id'] for r in group}),'tokens':json.dumps(sorted({r['token'] for r in group}),ensure_ascii=False),'note':'classes_overlap_across_queries; orthography_does_not_establish_borrowing_or_language_identity'})
    csv_write(OUT/'matched_token_form_summary.csv',classes)
    final_protected,final_omissions,_=snapshot(args.public_audit)
    assert final_protected==before and final_omissions==optional_omissions
    unchanged={p:sha(ROOT/p)==value for p,value in before.items()};assert all(unchanged.values())
    manifest={'decision':'PASS','started_from_full_scores_and_qrels':True,'human_or_manual_validation':False,'client_date':'2026-12-02','finished_utc':now(),'seconds':time.perf_counter()-started,'script_sha256':sha(__file__),'fresh_primary_query_rows':12150,'fresh_exploratory_query_rows':2025,'public_audit':args.public_audit,'allowed_absent_private_files':optional_omissions,'protected_manifest_file_count':baseline_count,'all_required_protected_bytes_preserved':True,'all_original_and_v3_bytes_preserved':not optional_omissions,'preserved_files':len(before),'maximum_reported_metric_rounding_error':maximum_metric_error,'independent_bm25_score_max_error':max_bm25_error,'table3_bootstrap_recomputed':True,'table3_seed':20261201,'table3_bootstrap_replicates':5000,'domain_weighted_bge_kazakh_mrr':weighted,'direct_bge_kazakh_mrr':direct,'russian_subgroups':subgroups,'source_paths_sha256':{str(p.relative_to(ROOT)).replace('\\','/'):sha(p) for p in list(paths.values())+[ROOT/'data/qrels.csv',ROOT/'data/queries.csv',ROOT/'data/corpus.jsonl']},'preservation_checks':unchanged}
    save(OUT/'FRESH_RECHECK_MANIFEST.json',manifest)
    print(json.dumps({k:v for k,v in manifest.items() if k not in ['preservation_checks','source_paths_sha256']},ensure_ascii=False,indent=2))
    print('Largest positive-branch losses (illustrative candidates, not automatic linguistic judgments):')
    for r in sorted(positive,key=lambda r:(r['filtered_minus_e5'],r['query_id']))[:12]:
        print(json.dumps({k:r[k] for k in ['query_id','query_ru','filtered_minus_e5','e5_intended_rank','filtered_intended_rank','all_exact_corpus_matches','intended_matched_tokens','bm25_top1_matched_tokens','filtered_top1_matched_tokens']},ensure_ascii=False))

if __name__=='__main__':main()
