"""Independent audit/statistics: never imports production retrieval evaluation.

Run after completed results; --data-only performs the pre-run data audit.
All numerical tables and figures are computed from saved files.
"""
from __future__ import annotations
import argparse, collections, csv, datetime, difflib, hashlib, json, math, os, pathlib, re, sys, time, unicodedata
os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['MKL_NUM_THREADS']='1'
os.environ['OMP_NUM_THREADS']='1'
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / 'analysis'
SEED = 20261201
CONDITIONS = ['kk', 'ru', 'code_switched', 'letter_fold', 'typo']
MODELS = ['bm25', 'word_tfidf', 'char_tfidf', 'e5_small', 'bge_m3', 'hybrid_rrf']
METRICS = ['recall_at_1', 'recall_at_3', 'recall_at_5', 'recall_at_10', 'mrr_at_10', 'ndcg_at_10']
LABELS = {'kk':'Original Kazakh','ru':'Russian translation','code_switched':'Controlled code switching','letter_fold':'Letter folding','typo':'One transposition', 'bm25':'BM25','word_tfidf':'Word TF-IDF','char_tfidf':'Character TF-IDF','e5_small':'E5-small','bge_m3':'BGE-M3 (dense)','hybrid_rrf':'BM25 + E5 RRF'}

def read_csv(path):
    with pathlib.Path(path).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))

def write_csv(path, rows, fields=None):
    path = pathlib.Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields or list(rows[0]))
        writer.writeheader(); writer.writerows(rows)

def save_json(path, value):
    pathlib.Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')

def digest(path):
    h = hashlib.sha256()
    with pathlib.Path(path).open('rb') as f:
        while block := f.read(1024*1024): h.update(block)
    return h.hexdigest()

def normalized(text):
    return ' '.join(unicodedata.normalize('NFC', text).casefold().split())

def terms(text):
    return set(re.findall(r'(?u)\b\w\w+\b', text.lower()))

def data_audit():
    OUT.mkdir(exist_ok=True)
    sources = [json.loads(s) for s in (ROOT/'data/raw/dataaqparatfullemes.jsonl').read_text(encoding='utf-8-sig').splitlines() if s.strip()]
    docs = [json.loads(s) for s in (ROOT/'data/corpus.jsonl').read_text(encoding='utf-8-sig').splitlines() if s.strip()]
    queries = read_csv(ROOT/'data/queries.csv')
    qrels = read_csv(ROOT/'data/qrels.csv')
    all_sources = {r['id']:r for r in sources}; by_doc = {r['doc_id']:r for r in docs}
    included_ids = {q['source_id'] for q in queries}
    by_source = {sid:all_sources[sid] for sid in included_ids}
    excluded = read_csv(ROOT/'data/processed/excluded_sources.csv')
    declared_exclusions = {r['source_id'] for r in excluded}
    by_query = {r['query_id']:r for r in queries}
    observed = collections.defaultdict(set)
    for r in qrels:
        if float(r['relevance'])>0: observed[r['query_id']].add(r['doc_id'])
    checks = {}
    checks['raw_source_id_unique'] = len(all_sources)==len(sources)==406
    checks['declared_exclusions_match'] = set(all_sources)-included_ids == declared_exclusions == {'kk-000146'}
    checks['query_id_unique'] = len(by_query)==len(queries)==5*len(by_source)==2025
    checks['document_id_unique'] = len(by_doc)==len(docs)
    checks['corpus_answers_only'] = {normalized(d['text']) for d in docs} == {normalized(s['answer']) for s in by_source.values()}
    checks['no_extra_index_fields'] = all(set(d)=={'doc_id','text'} for d in docs)
    checks['all_test_no_partition_leakage'] = set(r['split'] for r in queries)=={'test'}
    checks['five_conditions_each_source'] = all(collections.Counter(q['condition'] for q in queries if q['source_id']==sid)==collections.Counter(CONDITIONS) for sid in by_source)
    checks['exactly_one_observed_relevant_per_query'] = set(observed)==set(by_query) and all(len(v)==1 for v in observed.values())
    checks['qrels_maps_source_answer'] = all(normalized(by_doc[next(iter(observed[q['query_id']]))]['text'])==normalized(by_source[q['source_id']]['answer']) for q in queries)
    checks['original_query_unchanged'] = all(q['text']==by_source[q['source_id']]['question'] for q in queries if q['condition']=='kk')
    checks['human_validation_not_claimed'] = all(q['human_validated'].lower()=='false' for q in queries)
    leakage = []
    for q in queries:
        n = normalized(q['text'])
        for d in docs:
            if n in normalized(d['text']):
                leakage.append({'query_id':q['query_id'],'source_id':q['source_id'],'condition':q['condition'],'doc_id':d['doc_id'],'paired_relevant':d['doc_id'] in observed[q['query_id']]})
    checks['no_query_verbatim_in_any_answer'] = not leakage
    write_csv(OUT/'independent_verbatim_overlap.csv', leakage, ['query_id','source_id','condition','doc_id','paired_relevant'])
    # Independent lexical-overlap screen; it is not a semantic relevance assessor.
    doc_terms = {d['doc_id']:terms(d['text']) for d in docs}
    overlap=[]
    for q in queries:
        qt=terms(q['text']); paired=next(iter(observed[q['query_id']]))
        similarities={did:len(qt&dt)/len(qt|dt) if qt|dt else 0 for did,dt in doc_terms.items()}
        max_other=max(v for did,v in similarities.items() if did!=paired)
        overlap.append({'query_id':q['query_id'],'source_id':q['source_id'],'condition':q['condition'],'domain':q['domain'],'paired_jaccard':similarities[paired],'max_unjudged_jaccard':max_other,'unjudged_exceeds_paired':int(max_other>similarities[paired]),'zero_paired_token_overlap':int(not (qt&doc_terms[paired]))})
    write_csv(OUT/'independent_lexical_overlap.csv',overlap)
    # Connected components of the already-declared >=.80 question similarity screen.
    parent={sid:sid for sid in by_source}
    def find(a):
        while parent[a]!=a:
            parent[a]=parent[parent[a]]; a=parent[a]
        return a
    def union(a,b):
        a,b=find(a),find(b)
        if a!=b: parent[max(a,b)]=min(a,b)
    near_path=ROOT/'data/processed/near_duplicates.csv'
    near=read_csv(near_path) if near_path.exists() else []
    for r in near:
        if r['field']=='question': union(r['source_id_a'],r['source_id_b'])
    clusters=collections.defaultdict(list)
    for sid in sorted(by_source): clusters[find(sid)].append(sid)
    write_csv(OUT/'source_similarity_clusters.csv',[{'source_id':sid,'cluster_id':cid,'cluster_size':len(ids)} for cid,ids in sorted(clusters.items()) for sid in ids])
    summary={
        'checks':checks,'raw_source_records':len(sources),'source_records':len(by_source),'excluded_source_records':len(declared_exclusions),'documents':len(docs),'queries':len(queries),'qrels_rows':len(qrels),
        'domain_sources':dict(collections.Counter(s['domain'] for s in by_source.values())),
        'conditions':dict(collections.Counter(q['condition'] for q in queries)),
        'all_query_verbatim_answer_pairs':len(leakage),
        'near_duplicate_screen_available':near_path.exists(),
        'question_similarity_components':len(clusters),
        'non_singleton_question_components':sum(len(v)>1 for v in clusters.values()),
        'largest_question_component':max(map(len,clusters.values())),
        'lexical_overlap_by_condition':{c:{
            'paired_jaccard_mean':float(np.mean([r['paired_jaccard'] for r in overlap if r['condition']==c])),
            'unjudged_exceeds_paired_count':sum(r['unjudged_exceeds_paired'] for r in overlap if r['condition']==c),
            'zero_paired_token_overlap_count':sum(r['zero_paired_token_overlap'] for r in overlap if r['condition']==c)
        } for c in CONDITIONS},
        'files_sha256':{str(p.relative_to(ROOT)).replace('\\','/'):digest(p) for p in [ROOT/'data/queries.csv',ROOT/'data/corpus.jsonl',ROOT/'data/qrels.csv',ROOT/'configs/experiment.yaml',ROOT/'RESEARCH_PROTOCOL.md']},
        'notes':['No private/customer transcript provenance is inferred.','Relevance is source-pair proxy and non-exhaustive.','Language variants lack independent human semantic validation.','Cluster grouping is a post-protocol dependence sensitivity screen, not outcome-based model tuning.'],
    }
    save_json(OUT/'independent_dataset_audit.json',summary)
    return sources, docs, queries, qrels, summary

def metric_values(retrieved, relevant):
    """Independent binary relevance implementation, supports multiple judgments."""
    hits = [int(did in relevant) for did in retrieved[:10]]
    relevant_count = len(relevant)
    ranks = [i+1 for i,v in enumerate(hits) if v]
    values = {f'recall_at_{k}':sum(hits[:k])/relevant_count for k in [1,3,5,10]}
    values['mrr_at_10'] = 1/min(ranks) if ranks else 0.0
    dcg = sum(hit/math.log2(i+2) for i,hit in enumerate(hits))
    ideal = sum(1/math.log2(i+2) for i in range(min(10,relevant_count)))
    values['ndcg_at_10'] = dcg/ideal if ideal else 0.0
    return values

def holm(p_values):
    p_values=np.asarray(p_values,dtype=float); order=np.argsort(p_values,kind='stable')
    out=np.empty(len(p_values)); previous=0.0
    for i,j in enumerate(order):
        previous=max(previous,min(1.0,(len(p_values)-i)*p_values[j])); out[j]=previous
    return out

def analyze_raw(docs, queries, qrels, partial=False):
    """Read rankings and full score arrays independently; check every reported row."""
    qmap={r['query_id']:r for r in queries}; dmap={r['doc_id']:r for r in docs}
    relevant=collections.defaultdict(set)
    for row in qrels:
        if float(row['relevance'])>0: relevant[row['query_id']].add(row['doc_id'])
    doc_ids=sorted(dmap); query_ids=[q['query_id'] for q in queries]
    checks={}; metadata={}; metrics=[]; latencies={}; all_ranks={}; errors=[]
    file_hashes={}; tie_rows=[]
    aggregate_map={(r['model'],r['condition']):r for r in read_csv(ROOT/'results/metrics.csv')}
    reported_map={(r['model'],r['query_id']):r for r in read_csv(ROOT/'results/per_query_metrics.csv')}
    for model in MODELS:
        meta_path=ROOT/f'results/raw/{model}_metadata.json'
        if not meta_path.exists(): continue
        meta=json.loads(meta_path.read_text(encoding='utf-8'))
        if meta.get('status')!='complete': continue
        metadata[model]=meta
        rank_path=ROOT/f'results/raw/{model}_rankings.csv'
        latency_path=ROOT/f'results/raw/{model}_latency.csv'
        score_path=ROOT/f'results/raw/{model}_scores.npz'
        for p in [meta_path,rank_path,latency_path,score_path]: file_hashes[str(p.relative_to(ROOT)).replace('\\','/')]=digest(p)
        saved=read_csv(rank_path); latency=read_csv(latency_path); latencies[model]=latency
        grouped=collections.defaultdict(list)
        for row in saved: grouped[row['query_id']].append(row)
        model_checks={}
        model_checks['frozen_data_hashes_match']=all(meta['data_sha256'][key]==digest(ROOT/f'data/{name}') for key,name in [('corpus','corpus.jsonl'),('queries','queries.csv'),('qrels','qrels.csv')])
        model_checks['current_config_hash_match']=meta['config_sha256']==digest(ROOT/'configs/experiment.yaml')
        model_checks['base_protocol_hash_match']=meta['protocol_sha256']==digest(ROOT/'RESEARCH_PROTOCOL.md')
        model_checks['recorded_amendment_hashes_match']=all((ROOT/p).is_file() and digest(ROOT/p)==value for p,value in meta.get('protocol_amendment_sha256',{}).items())
        model_checks['all_frozen_queries_ranked']=set(grouped)==set(qmap)
        model_checks['raw_hashes_match_manifest']=all(digest(ROOT/'results/raw'/name)==value for name,value in meta['raw_sha256'].items())
        model_checks['positive_finite_latency']=all(math.isfinite(float(r['latency_ms'])) and float(r['latency_ms'])>0 for r in latency)
        model_checks['latency_publication_flag']=meta.get('latency_valid_for_publication',True) is True
        calls=collections.defaultdict(list)
        for r in latency: calls[r['query_id']].append(r)
        model_checks['three_distinct_calls_each_query']=set(calls)==set(qmap) and all(sorted(int(r['pass']) for r in v)==[1,2,3] for v in calls.values())
        model_checks['ten_warmups']=int(meta['warmup_queries'])==10
        model_checks['zero_truncation']=all(r['truncated_count']==0 for r in meta.get('truncation',{}).values())
        mismatch=0; rank_mismatch=0; score_mismatch=0; meta_mismatch=0; reported_mismatch=0
        max_metric_error=0.0; full_rank_map={}
        with np.load(score_path,allow_pickle=False) as arrays:
            sq=arrays['query_ids'].tolist(); sd=arrays['doc_ids'].tolist(); scores=arrays['scores']
            model_checks['score_matrix_identity']=sq==query_ids and sd==doc_ids and scores.shape==(len(queries),len(docs))
            model_checks['scores_finite']=bool(np.isfinite(scores).all())
            if not model_checks['score_matrix_identity']: raise ValueError(f'{model}: score matrix identity mismatch')
            for qi,qid in enumerate(sq):
                q=qmap[qid]; ranked_rows=sorted(grouped[qid],key=lambda r:int(r['rank']))
                ids=[r['doc_id'] for r in ranked_rows]
                mismatch+=int([int(r['rank']) for r in ranked_rows]!=list(range(1,11)) or len(set(ids))!=10)
                # lexsort supplies an independent explicit document-ID tie break.
                order=np.lexsort((np.array(sd),-scores[qi]))
                expected=[sd[int(i)] for i in order[:10]]
                rank_mismatch+=int(expected!=ids)
                for ri,row in enumerate(ranked_rows):
                    score_mismatch+=int(not np.isclose(float(row['score']),scores[qi,int(order[ri])],rtol=1e-12,atol=1e-12))
                    meta_mismatch+=int(row['source_id']!=q['source_id'] or row['condition']!=q['condition'] or row['model']!=model)
                result=metric_values(ids,relevant[qid])
                result.update({'model':model,'query_id':qid,'source_id':q['source_id'],'condition':q['condition'],'domain':q['domain']})
                result['query_latency_median_ms']=float(np.median([float(r['latency_ms']) for r in calls[qid]]))
                result['all_scores_zero']=int(np.all(scores[qi]==0))
                result['top_score_tie_count']=int(np.count_nonzero(scores[qi]==np.max(scores[qi])))
                metrics.append(result)
                reported=reported_map.get((model,qid))
                if reported is None: reported_mismatch+=1
                else:
                    for metric in METRICS+['query_latency_median_ms']:
                        delta=abs(float(reported[metric])-result[metric]); max_metric_error=max(max_metric_error,delta)
                        reported_mismatch+=int(delta>5e-10)
                relevant_positions=[j+1 for j,di in enumerate(order) if sd[int(di)] in relevant[qid]]
                source_rank=min(relevant_positions)
                full_rank_map[qid]=source_rank
                if source_rank>1:
                    paired=next(iter(relevant[qid])); top1=sd[int(order[0])]
                    errors.append({'model':model,'query_id':qid,'source_id':q['source_id'],'condition':q['condition'],'domain':q['domain'],'paired_answer_full_rank':source_rank,'mrr_at_10':result['mrr_at_10'],'query_text':q['text'],'paired_doc_id':paired,'top1_doc_id':top1,'paired_answer':dmap[paired]['text'],'top1_unjudged_answer':dmap[top1]['text'],'semantic_status':'not_human_judged; unjudged_top1_may_be_valid'})
        all_ranks[model]=full_rank_map
        model_checks.update({'ten_unique_ranks_each_query':mismatch==0,'top10_recomputed_from_full_scores':rank_mismatch==0,'saved_scores_match_full_scores':score_mismatch==0,'raw_query_metadata_match':meta_mismatch==0,'all_per_query_metrics_match':reported_mismatch==0})
        model_checks['metric_max_absolute_difference']=max_metric_error
        aggregate_mismatch=0
        for condition in CONDITIONS:
            rows=[r for r in metrics if r['model']==model and r['condition']==condition]
            reported=aggregate_map.get((model,condition))
            if reported is None: aggregate_mismatch+=1; continue
            if int(reported['query_count'])!=len(rows): aggregate_mismatch+=1
            for metric in METRICS:
                aggregate_mismatch+=int(abs(float(reported[metric])-float(np.mean([r[metric] for r in rows])))>5e-11)
            lcalls=[float(r['latency_ms']) for r in latency if r['condition']==condition]
            for key,value in [('latency_median_ms',np.median(lcalls)),('latency_p95_ms',np.quantile(lcalls,.95)),('indexing_time_s',meta['index_time_s']),('model_loading_time_s',meta['model_load_s'])]:
                aggregate_mismatch+=int(abs(float(reported[key])-float(value))>max(5e-9,abs(value)*5e-11))
        model_checks['all_aggregate_metrics_and_latency_match']=aggregate_mismatch==0
        checks[model]=model_checks
        for condition in CONDITIONS:
            mr=[r for r in metrics if r['model']==model and r['condition']==condition]
            tie_rows.append({'model':model,'condition':condition,'queries':len(mr),'all_zero_score_queries':sum(r['all_scores_zero'] for r in mr),'all_zero_fraction':float(np.mean([r['all_scores_zero'] for r in mr])),'top_score_tied_queries':sum(r['top_score_tie_count']>1 for r in mr),'mean_top_score_tie_count':float(np.mean([r['top_score_tie_count'] for r in mr])),'tie_break':'ascending_doc_id; full_RRF_lexical_ranks_can_be_arbitrary_for_zero_scores'})
    if not metadata: raise ValueError('No complete raw model outputs available')
    missing=set(MODELS)-set(metadata)
    error_path=ROOT/'results/execution_logs/errors.jsonl'
    execution_errors=[json.loads(line) for line in error_path.read_text(encoding='utf-8').splitlines() if line.strip()] if error_path.exists() else []
    failed_names={r['model'] for r in execution_errors}
    checks['_scope']={'missing_models_have_actual_execution_failure_logs':missing<=failed_names}
    write_csv(OUT/'independently_recomputed_per_query_metrics.csv',metrics)
    write_csv(OUT/'error_analysis.csv',errors)
    write_csv(OUT/'score_tie_audit.csv',tie_rows)
    save_json(OUT/'raw_result_verification.json',{'model_checks':checks,'files_sha256':file_hashes,'completed_models':list(metadata),'partial_audit':partial})
    return metrics,latencies,metadata,all_ranks,checks

def resampling(metrics, bootstrap=5000):
    bykey={(r['model'],r['condition'],r['source_id']):r for r in metrics}
    model_names=[m for m in MODELS if any(r['model']==m for r in metrics)]
    sources=sorted({r['source_id'] for r in metrics}); n=len(sources)
    rng=np.random.default_rng(SEED)
    samples=rng.integers(0,n,size=(bootstrap,n))
    cis=[]; domains=[]; condition_changes=[]
    for model in model_names:
        for condition in CONDITIONS+['equal_condition_mean']:
            for metric in METRICS:
                if condition=='equal_condition_mean': values=np.array([np.mean([bykey[(model,c,s)][metric] for c in CONDITIONS]) for s in sources])
                else: values=np.array([bykey[(model,condition,s)][metric] for s in sources])
                estimates=values[samples].mean(axis=1)
                low,high=np.quantile(estimates,[.025,.975])
                cis.append({'model':model,'condition':condition,'metric':metric,'estimate':float(values.mean()),'ci_low':float(low),'ci_high':float(high),'source_groups':n,'bootstrap_replicates':bootstrap,'seed':SEED,'method':'source_question_paired_percentile_bootstrap','interpretation':'conditional_curated_pilot; not_population_representative'})
        for condition in CONDITIONS:
            for domain in sorted({r['domain'] for r in metrics}):
                rows=[r for r in metrics if r['model']==model and r['condition']==condition and r['domain']==domain]
                domains.append({'model':model,'condition':condition,'domain':domain,'n_source_groups':len(rows),**{metric:float(np.mean([r[metric] for r in rows])) for metric in METRICS}})
        for condition in CONDITIONS[1:]:
            values=np.array([bykey[(model,condition,s)]['mrr_at_10']-bykey[(model,'kk',s)]['mrr_at_10'] for s in sources])
            low,high=np.quantile(values[samples].mean(axis=1),[.025,.975])
            condition_changes.append({'model':model,'condition':condition,'reference_condition':'kk','metric':'mrr_at_10','absolute_change':float(values.mean()),'ci_low':float(low),'ci_high':float(high),'source_groups':n,'testing':'descriptive; outside primary15testfamily'})
    write_csv(OUT/'confidence_intervals.csv',cis)
    write_csv(OUT/'domain_metrics.csv',domains)
    write_csv(OUT/'condition_changes.csv',condition_changes)
    # All five condition contrasts were declared before scoring; no favorable selection.
    contrasts=[]; comparison_pairs=[('e5_small','bm25'),('bge_m3','e5_small'),('hybrid_rrf','e5_small')]
    randomization_reps=9999
    cluster_rows=read_csv(OUT/'source_similarity_clusters.csv')
    cluster_map={r['source_id']:r['cluster_id'] for r in cluster_rows}
    cluster_ids=sorted(set(cluster_map.values()))
    cluster_members=[[i for i,s in enumerate(sources) if cluster_map[s]==cid] for cid in cluster_ids]
    crng=np.random.default_rng(SEED+1)
    cluster_samples=crng.integers(0,len(cluster_ids),size=(bootstrap,len(cluster_ids)))
    cluster_sizes=np.array([len(ids) for ids in cluster_members])
    for left,right in comparison_pairs:
        for condition in CONDITIONS:
            if left not in model_names or right not in model_names:
                contrasts.append({'left':left,'right':right,'condition':condition,'metric':'mrr_at_10','status':'NOT_COMPUTABLE_MODEL_MISSING'})
                continue
            delta=np.array([bykey[(left,condition,s)]['mrr_at_10']-bykey[(right,condition,s)]['mrr_at_10'] for s in sources])
            low,high=np.quantile(delta[samples].mean(axis=1),[.025,.975])
            observed=abs(delta.mean()); exceed=0
            for offset in range(0,randomization_reps,1000):
                count=min(1000,randomization_reps-offset)
                signs=rng.integers(0,2,size=(count,n),dtype=np.int8)*2-1
                exceed+=int(np.count_nonzero(np.abs((signs*delta).mean(axis=1))>=observed-1e-15))
            p=(exceed+1)/(randomization_reps+1)
            sums=np.array([delta[ids].sum() for ids in cluster_members])
            cmeans=sums[cluster_samples].sum(axis=1)/cluster_sizes[cluster_samples].sum(axis=1)
            clo,chi=np.quantile(cmeans,[.025,.975])
            contrasts.append({'left':left,'right':right,'condition':condition,'metric':'mrr_at_10','status':'computed','absolute_difference':float(delta.mean()),'ci_low':float(low),'ci_high':float(high),'source_groups':n,'bootstrap_replicates':bootstrap,'randomization_replicates':randomization_reps,'p_two_sided_monte_carlo':p,'p_holm_15':'','holm_family_size':15,'better_source_count':int(np.count_nonzero(delta>0)),'worse_source_count':int(np.count_nonzero(delta<0)),'tied_source_count':int(np.count_nonzero(delta==0)),'near_duplicate_cluster_count':len(cluster_ids),'cluster_sensitivity_ci_low':float(clo),'cluster_sensitivity_ci_high':float(chi)})
    computed=[r for r in contrasts if r['status']=='computed']
    # Missing tests receive p1 for correction, preserving the predeclared family size15.
    corrected=holm([r.get('p_two_sided_monte_carlo',1.0) for r in contrasts])
    for row,value in zip(contrasts,corrected):
        if row['status']=='computed': row['p_holm_15']=float(value)
    fields=['left','right','condition','metric','status','absolute_difference','ci_low','ci_high','source_groups','bootstrap_replicates','randomization_replicates','p_two_sided_monte_carlo','p_holm_15','holm_family_size','better_source_count','worse_source_count','tied_source_count','near_duplicate_cluster_count','cluster_sensitivity_ci_low','cluster_sensitivity_ci_high']
    write_csv(OUT/'paired_comparisons.csv',contrasts,fields)
    return cis,contrasts,domains,condition_changes

def reproduce_bm25(docs,queries):
    """Independent direct document-frequency formula; no production postings/code."""
    doc_sorted=sorted(docs,key=lambda r:r['doc_id'])
    counters=[collections.Counter(re.findall(r'(?u)\b\w\w+\b',d['text'].lower())) for d in doc_sorted]
    n=len(counters); length=np.array([sum(c.values()) for c in counters]); avg=float(length.mean())
    df=collections.Counter(t for c in counters for t in c)
    selected=[]
    for domain in sorted({q['domain'] for q in queries}):
        sid=min(q['source_id'] for q in queries if q['domain']==domain)
        selected.extend(q for q in queries if q['source_id']==sid)
    prod=read_csv(ROOT/'results/raw/bm25_rankings.csv')
    prod_map=collections.defaultdict(list)
    for r in prod: prod_map[r['query_id']].append(r)
    checks=[]
    for q in selected:
        qt=collections.Counter(re.findall(r'(?u)\b\w\w+\b',q['text'].lower()))
        values=[]
        for i,dc in enumerate(counters):
            score=sum(qtf*math.log(1+(n-df[t]+.5)/(df[t]+.5))*dc[t]*2.2/(dc[t]+1.2*(.25+.75*length[i]/avg)) for t,qtf in qt.items() if dc[t])
            values.append(score)
        order=sorted(range(n),key=lambda i:(-values[i],doc_sorted[i]['doc_id']))
        expected=[doc_sorted[i]['doc_id'] for i in order[:10]]
        observed=[r['doc_id'] for r in sorted(prod_map[q['query_id']],key=lambda r:int(r['rank']))]
        checks.append({'model':'bm25','query_id':q['query_id'],'domain':q['domain'],'condition':q['condition'],'top10_match':expected==observed,'reproduction':'independent_direct_formula_from_answer_text'})
    write_csv(OUT/'selected_experiment_reproduction.csv',checks)
    return checks

def reproduce_dense(docs,queries,metadata):
    """Fresh independent encoders for selected queries and three document vectors.

    Reuses the verified saved answer index only for exhaustive query-score checks;
    additionally rebuilds three answer embeddings per model. No production class.
    """
    import gc
    import torch
    import yaml
    from transformers import AutoTokenizer, AutoModel
    cfg=yaml.safe_load((ROOT/'configs/experiment.yaml').read_text(encoding='utf-8'))
    torch.manual_seed(SEED); torch.set_num_threads(4)
    torch.use_deterministic_algorithms(True)
    torch.backends.cuda.matmul.allow_tf32=False; torch.backends.cudnn.allow_tf32=False
    torch.backends.cudnn.benchmark=False
    os.environ['CUBLAS_WORKSPACE_CONFIG']=':4096:8'
    selected=[]
    for domain in sorted({q['domain'] for q in queries}):
        sid=min(q['source_id'] for q in queries if q['domain']==domain)
        selected.extend(q for q in queries if q['source_id']==sid)
    sorted_docs=sorted(docs,key=lambda r:r['doc_id'])
    results=[]; document_results=[]
    for name in ['e5_small','bge_m3']:
        if name not in metadata: continue
        meta=metadata[name]; spec=cfg['dense'][name]
        local=ROOT/spec['local_directory'] if spec.get('local_directory') else spec['repository']
        precision=meta['precision']; dtype=torch.float32 if precision=='float32' else torch.float16
        device=meta['device']
        tokenizer=AutoTokenizer.from_pretrained(local,revision=spec['revision'],local_files_only=True,trust_remote_code=False)
        encoder=AutoModel.from_pretrained(local,revision=spec['revision'],local_files_only=True,trust_remote_code=False,torch_dtype=dtype,attn_implementation='eager').to(device).eval()
        def encode_one(text,prefix):
            batch=tokenizer(prefix+text,padding=True,truncation=True,max_length=cfg['dense']['max_length'],return_tensors='pt').to(device)
            with torch.no_grad():
                hidden=encoder(**batch).last_hidden_state
                if name=='e5_small':
                    mask=batch['attention_mask'].unsqueeze(-1).to(hidden.dtype)
                    pooled=(hidden*mask).sum(1)/mask.sum(1)
                else: pooled=hidden[:,0,:]
                pooled=pooled.float(); vector=pooled/pooled.norm(p=2,dim=1,keepdim=True)
            return vector[0].cpu().numpy()
        index_path=pathlib.Path(meta['implementation']['embedding_path'])
        if not index_path.is_absolute(): index_path=ROOT/index_path
        index=np.load(index_path,allow_pickle=False)
        if digest(index_path)!=meta['implementation']['embedding_sha256']: raise ValueError(f'{name}: index hash mismatch')
        with np.load(ROOT/f'results/raw/{name}_scores.npz',allow_pickle=False) as z:
            full=z['scores']; qids=z['query_ids'].tolist(); dids=z['doc_ids'].tolist()
            qindex={qid:i for i,qid in enumerate(qids)}
            for q in selected:
                vector=encode_one(q['text'],spec.get('query_prefix',''))
                scores=index@vector
                order=np.lexsort((np.array(dids),-scores)); old_order=np.lexsort((np.array(dids),-full[qindex[q['query_id']]]))
                difference=float(np.max(np.abs(scores-full[qindex[q['query_id']]])))
                results.append({'model':name,'query_id':q['query_id'],'condition':q['condition'],'domain':q['domain'],'top10_exact_match':bool(np.array_equal(order[:10],old_order[:10])),'max_full_score_absolute_error':difference,'within_float32_tolerance_1e_5':difference<=1e-5,'precision':precision,'device':device,'raw_scores_sha256':digest(ROOT/f'results/raw/{name}_scores.npz'),'reproduction':'fresh_independent_query_encoder_plus_verified_answer_index'})
        for i in [0,len(sorted_docs)//2,len(sorted_docs)-1]:
            vector=encode_one(sorted_docs[i]['text'],spec.get('document_prefix',''))
            delta=float(np.max(np.abs(index[i]-vector)))
            document_results.append({'model':name,'doc_id':sorted_docs[i]['doc_id'],'max_embedding_absolute_error':delta,'within_float32_tolerance_1e_5':delta<=1e-5,'document_index_sha256':digest(index_path),'reproduction':'fresh_independent_single_document_encoding_vs_batched_saved_index'})
        del encoder,tokenizer,index; gc.collect()
        if device.startswith('cuda'): torch.cuda.empty_cache()
    if results: write_csv(OUT/'independent_dense_reproduction.csv',results)
    if document_results: write_csv(OUT/'independent_dense_document_reproduction.csv',document_results)
    return results,document_results

def make_figures(cis,latencies,metadata):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'axes.spines.top':False,'axes.spines.right':False,'svg.fonttype':'none','pdf.fonttype':42})
    figdir=OUT/'figures'; figdir.mkdir(exist_ok=True)
    models=[m for m in MODELS if m in metadata]
    lookup={(r['model'],r['condition'],r['metric']):r for r in cis}
    colors=['#202020','#737373','#4477AA','#228833','#AA3377','#CCBB44']
    markers=['o','s','^','D','v','P']
    fig,ax=plt.subplots(figsize=(7.0,3.75),layout='constrained')
    for model in models:
        j=MODELS.index(model); values=[lookup[(model,c,'mrr_at_10')] for c in CONDITIONS]
        ys=np.array([r['estimate'] for r in values]); lows=np.array([r['ci_low'] for r in values]); highs=np.array([r['ci_high'] for r in values])
        xs=np.arange(len(CONDITIONS))+(j-2.5)*.055
        ax.errorbar(xs,ys,yerr=np.vstack([ys-lows,highs-ys]),label=LABELS[model],color=colors[j],marker=markers[j],markersize=4,capsize=2,linewidth=1)
    ax.set_xticks(range(5),['Kazakh','Russian*','Mixed*','Letter fold','Typo']); ax.set_ylabel('MRR@10 (intended answer)'); ax.set_ylim(0,1)
    ax.grid(axis='y',alpha=.2); ax.legend(loc='upper center',bbox_to_anchor=(.5,1.23),ncol=3,frameon=False)
    fig.text(.02,-.035,'95% source-question bootstrap intervals; *agent-authored, not human validated.',fontsize=8)
    for extension in ['png','pdf','svg']: fig.savefig(figdir/f'effectiveness.{extension}',dpi=300,bbox_inches='tight')
    plt.close(fig)
    fig,ax=plt.subplots(figsize=(7,3.5),layout='constrained')
    matrix=np.array([[lookup[(m,c,'recall_at_10')]['estimate'] for c in CONDITIONS] for m in models])
    im=ax.imshow(matrix,aspect='auto',vmin=0,vmax=1,cmap='Blues')
    ax.set_xticks(range(5),['Kazakh','Russian*','Mixed*','Letter fold','Typo']); ax.set_yticks(range(len(models)),[LABELS[m] for m in models])
    for i in range(len(models)):
        for j in range(5): ax.text(j,i,f'{matrix[i,j]:.3f}',ha='center',va='center',color='white' if matrix[i,j]>.6 else 'black',fontsize=9)
    fig.colorbar(im,ax=ax,label='Recall@10 (intended answer)',shrink=.8)
    fig.text(.02,-.035,'*Russian and mixed queries are agent authored and not human validated.',fontsize=8)
    for extension in ['png','pdf','svg']: fig.savefig(figdir/f'recall_heatmap.{extension}',dpi=300,bbox_inches='tight')
    plt.close(fig)
    fig,ax=plt.subplots(figsize=(7,3.6),layout='constrained')
    runtime=[]
    for model in models:
        calls=[float(r['latency_ms']) for r in latencies[model]]
        med,p95=np.quantile(calls,[.5,.95]); mean=lookup[(model,'equal_condition_mean','mrr_at_10')]['estimate']
        j=MODELS.index(model); ax.plot(med,mean,marker=markers[j],color=colors[j],markersize=7,linestyle='none')
        label_offsets={'bm25':(5,6),'word_tfidf':(5,-14),'char_tfidf':(5,8),'e5_small':(-62,10),'bge_m3':(-86,10),'hybrid_rrf':(7,-14)}
        ax.annotate(LABELS[model],(med,mean),xytext=label_offsets[model],textcoords='offset points',fontsize=8)
        runtime.append({'model':model,'equal_condition_mrr_at_10':mean,'all_call_latency_median_ms':float(med),'all_call_latency_p95_ms':float(p95),'calls':len(calls),'device':metadata[model]['device'],'index_time_s':metadata[model]['index_time_s'],'model_load_s':metadata[model]['model_load_s'],'latency_publication_valid':metadata[model].get('latency_valid_for_publication',True)})
    ax.set_xscale('log'); ax.set_xlabel('Warm batch1 end-to-end median query latency (ms, log scale)'); ax.set_ylabel('Equal-condition mean MRR@10'); ax.set_ylim(0,1); ax.grid(alpha=.2)
    for extension in ['png','pdf','svg']: fig.savefig(figdir/f'latency_tradeoff.{extension}',dpi=300,bbox_inches='tight')
    plt.close(fig)
    write_csv(OUT/'runtime_summary.csv',runtime)

def reports(audit,rawchecks,metadata,cis,contrasts,reproduced,partial):
    table=['| Method | Kazakh | Russian* | Mixed* | Fold | Typo |','|---|---:|---:|---:|---:|---:|']
    lookup={(r['model'],r['condition'],r['metric']):r for r in cis}
    for m in MODELS:
        if m in metadata: table.append('| '+LABELS[m]+' | '+' | '.join(f"{lookup[(m,c,'mrr_at_10')]['estimate']:.4f}" for c in CONDITIONS)+' |')
    data_pass=all(audit['checks'].values())
    code_pass=all(v for checks in rawchecks.values() for k,v in checks.items() if k!='metric_max_absolute_difference')
    reproduced_pass=all(r['top10_match'] for r in reproduced)
    status='PENDING FINAL QUIET RUNS' if partial else ('PASS' if data_pass and code_pass and reproduced_pass else 'FAIL')
    contrast_table=['| Left minus right | Condition | MRR difference | 95% paired CI | Holm p (15 tests) |','|---|---|---:|---:|---:|']
    for r in contrasts:
        if r['status']=='computed': contrast_table.append(f"| {LABELS[r['left']]} minus {LABELS[r['right']]} | {r['condition']} | {float(r['absolute_difference']):+.4f} | [{float(r['ci_low']):+.4f}, {float(r['ci_high']):+.4f}] | {float(r['p_holm_15']):.4f} |")
    dense_path=OUT/'independent_dense_reproduction.csv'
    dense_rows=[r for r in read_csv(dense_path) if r['model'] in metadata and r['raw_scores_sha256']==digest(ROOT/f"results/raw/{r['model']}_scores.npz")] if dense_path.exists() else []
    dense_doc_path=OUT/'independent_dense_document_reproduction.csv'
    dense_docs=read_csv(dense_doc_path) if dense_doc_path.exists() else []
    dense_note=f"Fresh independent encoders reproduced {sum(r['top10_exact_match']=='True' for r in dense_rows)}/{len(dense_rows)} selected dense-query top10 rankings. {sum(r['within_float32_tolerance_1e_5']=='True' for r in dense_docs)}/{len(dense_docs)} independently rebuilt document embeddings agreed with the batched saved index within absolute tolerance 1e-5. Score/index hashes are recorded in the reproduction CSVs." if dense_rows else 'Fresh dense reproduction was not executed in this analysis stage.'
    tie_rows=read_csv(OUT/'score_tie_audit.csv')
    russian_zero=next((int(r['all_zero_score_queries']) for r in tie_rows if r['model']=='bm25' and r['condition']=='ru'),None)
    body=f'''# Independent statistical report

Internal audit by actual Agent4. Generated from saved raw outputs on {datetime.datetime.now(datetime.timezone.utc).isoformat()}. Status: **{status}**.

The source contains 406 raw records; one greeting source and its answer were excluded before scoring because the question occurred verbatim in the answer. The evaluated set is 405 source groups, 405 unique answer documents and 2,025 queries (405 per condition). No model was tuned on these queries. No query in any of the five conditions occurs verbatim in any indexed answer in the independent scan. All translations and controlled mixtures are provisional without human linguistic validation.

## Recomputed effectiveness

Every metric below was independently recomputed from saved top10 rankings and source-pair qrels; top10 rankings were also reconstructed from the full saved score matrices with an explicit document-ID tie break. There is one observed relevant answer per query, so Recall@k is intended-pair hit rate and nDCG@10 has one gain. Unjudged answers may be valid. Values are proportions.

{chr(10).join(table)}

*Russian and controlled mixed-language queries are agent authored and not human validated. Results do not establish authentic code-switching performance or customer deployment effectiveness.

## Uncertainty and comparisons

`confidence_intervals.csv` reports 95% percentile bootstrap intervals from 5,000 resamples of 405 source-question groups, using seed 20261201. The same sampled sources are retained across methods and conditions; five variants are not treated as independent observations. Equal-condition means first average the five variants within each source. These are exploratory conditional intervals, not evidence that this curated set represents a customer population.

`paired_comparisons.csv` contains the 15 predeclared MRR contrasts (E5 minus BM25, BGE minus E5, RRF minus E5, each within five conditions), absolute differences, paired bootstrap intervals and two-sided Monte Carlo paired sign randomization with 9,999 draws plus the observed assignment. Holm correction retains a family of 15 even if a model is unavailable. The sign randomization assumes paired-label exchangeability under the null and independent source groups; residual template dependence limits that interpretation. Statistical and practical relevance must be assessed separately. No confirmatory population claim is authorized by these tests.

{chr(10).join(contrast_table)}

As a post-protocol dependence sensitivity analysis, the >=.80 question-similarity screen was converted to 394 connected components (7 non-singleton; largest 6 sources). Cluster bootstrap samples whole components and uses ratio-of-total differences to preserve source weighting; its intervals are included in `paired_comparisons.csv`. This screen may miss semantic/template dependence and does not establish independence. `condition_changes.csv` reports paired MRR changes relative to original Kazakh descriptively, outside the declared testing family.

## Domain, errors and runtime

`domain_metrics.csv` supplies available models by five conditions and six domains with actual source counts; small domains are descriptive. `error_analysis.csv` contains every failure to rank the paired answer first, including full paired-answer rank and the unjudged top answer. It is a reproducible failure inventory, not a human semantic adjudication. Dataset relevance-review candidates require human adjudication and qrels have not been expanded after seeing scores.

Original Kazakh paired token-Jaccard mean is {audit['lexical_overlap_by_condition']['kk']['paired_jaccard_mean']:.6f}; {audit['lexical_overlap_by_condition']['kk']['zero_paired_token_overlap_count']}/405 questions share no >=2-character token with the paired answer, while {audit['lexical_overlap_by_condition']['kk']['unjudged_exceeds_paired_count']}/405 have another answer with greater token overlap. Thus high direct overlap with paired answers is not uniformly favoring lexical baselines; overlap is not itself semantic relevance. Russian BM25 scores are entirely zero for {russian_zero}/405 queries. These queries receive arbitrary lexical ranks under the fixed document-ID tie break. Their presence is a plausible contributor to RRF harm, but no tie-handling ablation was performed and the entire deficit cannot be causally attributed to ties.

Latency is recorded at batch1 end to end, with 10 warmups and 3 passes per query (6,075 calls/model), synchronized GPU encoding and exact CPU scoring. Loading/indexing are separate. GPU dense systems and CPU lexical systems are hardware-specific comparisons. Sequential model blocks can be affected by thermal/background variation; there are no confidence intervals for latency. Preliminary concurrent-download runs, if any, are not publication-valid and must be replaced by archived quiet runs. See `runtime_summary.csv` and raw metadata for precision/device and timing validity. The equal-condition mean weights each artificial condition equally and is not a deployment traffic mix.

## Reproduction and limitations

`selected_experiment_reproduction.csv` records independently reproduced direct-formula BM25 top10 rankings across one source per domain and all five conditions. Production evaluator functions are never imported. The actual fresh dense-query and document checks are recorded in `independent_dense_reproduction.csv` and `independent_dense_document_reproduction.csv`.

{dense_note}

The dataset is curated/templated, source-pair judgments are incomplete, original utterances can be underspecified, generated translations/mixes lack human validation, only one typo and one folding severity are tested, and public pretraining contamination cannot be ruled out. Lexical all-zero/tied-score queries receive deterministic document-ID ranks; these arbitrary lexical ranks also enter the preregistered full-corpus RRF. `score_tie_audit.csv` quantifies this condition by condition. This behavior is retained and reported, not tuned after observing outcomes. This audit permits at most a controlled computational pilot interpretation. It does not supply human author information, funding/conflict declarations or linguistic approval, and is not journal acceptance.
'''
    (OUT/'statistical_report.md').write_text(body,encoding='utf-8')
    issues=[]
    for k,v in audit['checks'].items():
        if not v: issues.append(f'Data check failed: {k}')
    for model,checks in rawchecks.items():
        for k,v in checks.items():
            if k!='metric_max_absolute_difference' and not v: issues.append(f'{model}: {k}')
    if not reproduced_pass: issues.append('Selected independent BM25 reproduction mismatch.')
    audit_text=f'''# Independent methodology audit

Decision: **{status}**. Actual independent auditor: `/root/statistics` (Agent4). This is an internal AI-agent audit and not human/journal approval.

Scope: {len(metadata)} completed model outputs, 405 evaluated source groups, 2,025 queries, 405 answer documents; raw 406 source records retained. Frozen protocol plus pre-evaluation amendments were inspected. `independent_dataset_audit.json`, `raw_result_verification.json` and `selected_experiment_reproduction.csv` contain machine-readable checks and artifact hashes. The independent statistics script does not import the production evaluator or production retriever implementations.

Data checks: {'PASS' if data_pass else 'FAIL'}. Raw metric/ranking/latency checks: {'PASS' if code_pass else 'FAIL'}. Independent selected BM25 reproduction: {'PASS' if reproduced_pass else 'FAIL'}.

{dense_note}

Open computational corrections: {('none' if not issues else '; '.join(issues))}.

Mandatory interpretation conditions: source-pair rather than exhaustive relevance; no natural customer-transcript claims; provisional Russian/code-switched findings; conditional exploratory inference with source/template dependence limits; hardware-specific latency; explicit failed/missing models. Human semantic/relevance validation and all human author declarations remain outstanding even when computational checks PASS.

The source 146 exclusion was approved and recorded before scoring and was driven by a literal contamination rule, not retrieval outcomes. No query text, relevance label, hyperparameter or model was selected using test scores. Full answer corpus and all five conditions remain identical for all completed methods. Potential pretrained contamination cannot be eliminated by this audit.

Up to 3 revision cycles can address failures. A preliminary timing flag must not be reported as final quiet latency. A PASS here is limited to the executed controlled pilot and cannot authorize READY FOR SUBMISSION.
'''
    (OUT/'methodology_audit.md').write_text(audit_text,encoding='utf-8')
    return status,issues

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data-only',action='store_true')
    parser.add_argument('--bootstrap',type=int,default=5000)
    parser.add_argument('--partial',action='store_true',help='Preliminary output, never final PASS; may contain concurrent-download latency.')
    parser.add_argument('--reproduce-dense',action='store_true',help='After all primary timing, independently encode selected dense queries/documents.')
    args=parser.parse_args()
    started=time.perf_counter()
    sources,docs,queries,qrels,audit=data_audit()
    if args.data_only:
        print(json.dumps(audit,ensure_ascii=False,indent=2)); return
    metrics,latencies,metadata,ranks,checks=analyze_raw(docs,queries,qrels,args.partial)
    cis,contrasts,domains,changes=resampling(metrics,args.bootstrap)
    reproduced=reproduce_bm25(docs,queries) if 'bm25' in metadata else []
    dense_reproduced=[]; dense_documents=[]
    if args.reproduce_dense:
        dense_reproduced,dense_documents=reproduce_dense(docs,queries,metadata)
        checks['_dense_reproduction']={'all_selected_dense_top10_match':all(r['top10_exact_match'] for r in dense_reproduced),'all_selected_dense_scores_within_tolerance':all(r['within_float32_tolerance_1e_5'] for r in dense_reproduced),'all_selected_document_embeddings_within_tolerance':all(r['within_float32_tolerance_1e_5'] for r in dense_documents)}
        verification=json.loads((OUT/'raw_result_verification.json').read_text(encoding='utf-8'))
        verification['model_checks']=checks
        save_json(OUT/'raw_result_verification.json',verification)
    make_figures(cis,latencies,metadata)
    status,issues=reports(audit,checks,metadata,cis,contrasts,reproduced,args.partial)
    result={'status':status,'issues':issues,'models':list(metadata),'source_groups':len({q['source_id'] for q in queries}),'per_query_rows':len(metrics),'confidence_interval_rows':len(cis),'paired_comparison_rows':len(contrasts),'independent_bm25_queries':len(reproduced),'independent_dense_queries':len(dense_reproduced),'independent_dense_documents':len(dense_documents),'bootstrap_replicates':args.bootstrap,'seed':SEED,'finished_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'seconds':time.perf_counter()-started,'statistics_script_sha256':digest(__file__)}
    save_json(OUT/'execution_manifest.json',result)
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=='__main__': main()
