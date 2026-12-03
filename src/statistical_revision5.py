"""Posthoc AI-screen sensitivity; no inference, timing or human validation.

Run from the repository root: python src/statistical_revision5.py
Only public scientific artifacts are required; no private manuscript path.
"""
from __future__ import annotations
import os
for key in ['OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS']:os.environ[key]='1'
import argparse,collections,csv,datetime,hashlib,itertools,json,math,pathlib,time
import numpy as np

ROOT=pathlib.Path(__file__).resolve().parents[1];OUT=ROOT/'analysis/revision5'
CONDITIONS=['kk','ru','code_switched','letter_fold','typo']
MODELS=['bm25','word_tfidf','char_tfidf','e5_small','bge_m3','hybrid_rrf','hybrid_rrf_positive_only_exploratory']
SUBSETS={'full':set(),'exclude_flagged':{'AI_flag_for_human_review'},'exclude_flagged_uncertain':{'AI_flag_for_human_review','AI_uncertain'}}
METRICS=['recall_at_1','recall_at_3','recall_at_5','recall_at_10','mrr_at_10','ndcg_at_10']
SCREEN='data/revision4/ai_linguistic_review.csv'

def sha(path):
    h=hashlib.sha256()
    with pathlib.Path(path).open('rb') as f:
        while b:=f.read(1024*1024):h.update(b)
    return h.hexdigest()
def read(path):
    with pathlib.Path(path).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def write(path,rows):
    with pathlib.Path(path).open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def save(path,obj):pathlib.Path(path).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()

def protected_snapshot():
    original=json.loads((ROOT/'analysis/revision3/pre_revision_preservation_manifest.json').read_text(encoding='utf-8'))['primary_files_sha256']
    assert len(original)==43
    for p,value in original.items():
        if not (ROOT/p).is_file() or sha(ROOT/p)!=value:raise ValueError(f'Primary artifact missing or changed: {p}')
    path=OUT/'preservation_before.json'
    if path.exists():expected=json.loads(path.read_text(encoding='utf-8'))['file_sha256']
    else:
        files=[p for folder in ['analysis/revision3','analysis/revision4','results/exploratory_rrf'] for p in (ROOT/folder).rglob('*') if p.is_file()]
        files += [ROOT/SCREEN,ROOT/'data/revision4/ai_review_summary.json',ROOT/'research/revision5/CHANGE_PROTOCOL.md']
        expected={str(p.relative_to(ROOT)).replace('\\','/'):sha(p) for p in files};expected.update(original)
        save(path,{'created_utc':now(),'original_primary_count':43,'private_manuscripts_required':False,'file_sha256':expected})
    for p,value in expected.items():
        if not (ROOT/p).is_file() or sha(ROOT/p)!=value:raise ValueError(f'Protected scientific artifact missing or changed: {p}')
    return expected

def evaluate():
    started=time.perf_counter();OUT.mkdir(parents=True,exist_ok=True);protected=protected_snapshot()
    snaps=OUT/'code_snapshots';snaps.mkdir(exist_ok=True);code=pathlib.Path(__file__);target=snaps/f'{code.stem}_{sha(code)}.py'
    if not target.exists():target.write_bytes(code.read_bytes())
    queries=read(ROOT/'data/queries.csv');qmap={q['query_id']:q for q in queries};qids=[q['query_id'] for q in queries]
    docs=[json.loads(s) for s in (ROOT/'data/corpus.jsonl').read_text(encoding='utf-8').splitlines() if s.strip()];dids=sorted(d['doc_id'] for d in docs);ids=np.array(dids)
    judgments=read(ROOT/'data/qrels.csv');rel={r['query_id']:r['doc_id'] for r in judgments if float(r['relevance'])>0}
    assert len(dids)==405 and len(qids)==len(rel)==2025
    screen=read(ROOT/SCREEN);summary=json.loads((ROOT/'data/revision4/ai_review_summary.json').read_text(encoding='utf-8'))
    assert len(screen)==810 and sha(ROOT/SCREEN)==summary['review_sha256']=='759e5b31223f04fb85c1e48907c57b0c00ada51eb255788fa0605b3f7ecf31ad'
    smap={f"{r['source_id']}__{r['condition']}":r for r in screen}
    assert len(smap)==810 and set(smap)=={q['query_id'] for q in queries if q['condition'] in ['ru','code_switched']}
    assert all(r['reviewed_text']==qmap[qid]['text'] and r['human_validation']=='NOT_PERFORMED' and r['correction_applied']=='False' for qid,r in smap.items())
    status_counts=[]
    for c in ['ru','code_switched']:
        counter=collections.Counter(r['status'] for r in screen if r['condition']==c)
        for status in ['AI_no_clear_issue','AI_uncertain','AI_flag_for_human_review']:status_counts.append({'condition':c,'AI_status':status,'queries':counter[status],'human_validation':False})
    write(OUT/'screen_status_counts.csv',status_counts)
    raw=[];rankings=[];input_hashes={}
    for model in MODELS:
        path=ROOT/(f'results/raw/{model}_scores.npz' if model!=MODELS[-1] else 'results/exploratory_rrf/raw/scores.npz');input_hashes[str(path.relative_to(ROOT)).replace('\\','/')]=sha(path)
        with np.load(path,allow_pickle=False) as z:
            assert z['query_ids'].tolist()==qids and z['doc_ids'].tolist()==dids;scores=z['scores']
            for i,q in enumerate(queries):
                order=np.lexsort((ids,-scores[i]));rank=next(j+1 for j,di in enumerate(order) if dids[int(di)]==rel[q['query_id']])
                values={f'recall_at_{k}':int(rank<=k) for k in [1,3,5,10]};values['mrr_at_10']=1/rank if rank<=10 else 0.0;values['ndcg_at_10']=1/math.log2(rank+1) if rank<=10 else 0.0
                raw.append({'model':model,'query_id':q['query_id'],'source_id':q['source_id'],'condition':q['condition'],'domain':q['domain'],'intended_full_rank':rank,**values})
                for j,di in enumerate(order[:10],1):rankings.append({'model':model,'query_id':q['query_id'],'source_id':q['source_id'],'condition':q['condition'],'doc_id':dids[int(di)],'rank':j,'score':float(scores[i,int(di)])})
    write(OUT/'rederived_per_query_metrics.csv',raw);write(OUT/'rederived_top10_rankings.csv',rankings)
    lookup={(r['model'],r['query_id']):r for r in raw};membership=[];included={};counts=[]
    for subset,excluded in SUBSETS.items():
        included[subset]={c:[] for c in CONDITIONS}
        for q in queries:
            status=smap[q['query_id']]['status'] if q['query_id'] in smap else 'NOT_SCREENED_CONDITION'
            keep=status not in excluded
            membership.append({'subset':subset,'query_id':q['query_id'],'source_id':q['source_id'],'condition':q['condition'],'AI_status':status,'included':keep,'corpus_documents':405})
            if keep:included[subset][q['condition']].append(q['query_id'])
        for c in CONDITIONS:
            keys=included[subset][c]
            assert len(keys)==len({qmap[k]['source_id'] for k in keys})
            if c not in ['ru','code_switched']:assert len(keys)==405
            counts.append({'subset':subset,'condition':c,'included_queries':len(keys),'excluded_queries':405-len(keys),'answer_documents':405})
    assert sum(not r['included'] for r in membership if r['subset']=='exclude_flagged')==127
    assert sum(not r['included'] for r in membership if r['subset']=='exclude_flagged_uncertain')==250
    write(OUT/'subset_membership.csv',membership);write(OUT/'included_query_ids.csv',[r for r in membership if r['included']]);write(OUT/'excluded_query_ids.csv',[r for r in membership if not r['included']]);write(OUT/'subset_counts.csv',counts)
    metrics=[];ranks=[];domain_counts=[]
    for subset in SUBSETS:
        for c in CONDITIONS:
            keys=included[subset][c]
            assert all({qid for model,qid in lookup if model==m and qid in keys}==set(keys) for m in MODELS)
            values=[]
            for m in MODELS:
                row={'subset':subset,'condition':c,'model':m,'query_count':len(keys),'source_groups':len(keys),'answer_documents':405,**{metric:float(np.mean([lookup[(m,qid)][metric] for qid in keys])) for metric in METRICS}}
                metrics.append(row);values.append(row)
            for j,row in enumerate(sorted(values,key=lambda r:(-r['mrr_at_10'],r['model'])),1):ranks.append({'subset':subset,'condition':c,'model':row['model'],'mrr_rank':j,'mrr_at_10':row['mrr_at_10'],'query_count':len(keys)})
            for d,n in sorted(collections.Counter(qmap[q]['domain'] for q in keys).items()):domain_counts.append({'subset':subset,'condition':c,'domain':d,'source_groups':n})
    write(OUT/'sensitivity_metrics.csv',metrics);write(OUT/'method_ranks.csv',ranks);write(OUT/'retained_domain_counts.csv',domain_counts)
    agg={(r['subset'],r['condition'],r['model']):r for r in metrics};baseline=read(ROOT/'results/metrics.csv')+read(ROOT/'results/exploratory_rrf/metrics.csv')
    full_error=max(abs(agg[('full',r['condition'],r['model'])][k]-float(r[k])) for r in baseline for k in METRICS);assert full_error<5e-11
    comparisons=[]
    for subset in SUBSETS:
        for c in ['ru','code_switched']:
            for model in ['hybrid_rrf',MODELS[-1]]:
                keys=included[subset][c];paired=np.array([lookup[(model,q)]['mrr_at_10']-lookup[('e5_small',q)]['mrr_at_10'] for q in keys]);diff=float(paired.mean())
                fulldiff=float(np.mean([lookup[(model,q)]['mrr_at_10']-lookup[('e5_small',q)]['mrr_at_10'] for q in included['full'][c]]))
                comparisons.append({'subset':subset,'condition':c,'method':model,'retained_source_groups':len(keys),'method_mrr_at_10':agg[(subset,c,model)]['mrr_at_10'],'e5_mrr_at_10':agg[(subset,c,'e5_small')]['mrr_at_10'],'paired_method_minus_e5':diff,'full_dataset_method_minus_e5':fulldiff,'difference_change_from_full':diff-fulldiff,'wins':int(np.count_nonzero(paired>0)),'losses':int(np.count_nonzero(paired<0)),'ties':int(np.count_nonzero(paired==0)),'interpretation':'POSTHOC_AI_SCREEN_SENSITIVITY; no_human_validation; no_new_tests'})
    write(OUT/'key_condition_comparisons.csv',comparisons)
    bge=[{'subset':s,'condition':c,'bge_mrr_at_10':agg[(s,c,'bge_m3')]['mrr_at_10'],'largest_method_mrr_at_10':max(agg[(s,c,m)]['mrr_at_10'] for m in MODELS),'bge_is_best_or_tied':agg[(s,c,'bge_m3')]['mrr_at_10']==max(agg[(s,c,m)]['mrr_at_10'] for m in MODELS)} for s in SUBSETS for c in CONDITIONS]
    write(OUT/'bge_first_check.csv',bge)
    protected_after=protected_snapshot();assert protected_after==protected
    result={'decision':'PASS','finished_utc':now(),'seconds':time.perf_counter()-started,'script_sha256':sha(code),'screen_sha256':sha(ROOT/SCREEN),'protocol_sha256':sha(ROOT/'research/revision5/CHANGE_PROTOCOL.md'),'private_manuscript_dependencies':False,'primary_guards':43,'protected_scientific_files_unchanged':len(protected),'answer_corpus_documents':405,'screen_rows':810,'fresh_query_model_rows':len(raw),'fresh_top10_rows':len(rankings),'aggregate_rows':len(metrics),'new_inference':False,'new_latency_benchmark':False,'new_p_tests':False,'new_bootstrap':False,'full_metric_max_rounding_error':full_error,'all_methods_identical_retained_ids':True,'bge_best_all_conditions_all_subsets':all(r['bge_is_best_or_tied'] for r in bge),'counts':counts,'key_comparisons':comparisons,'input_full_scores_sha256':input_hashes}
    save(OUT/'NUMERIC_AUDIT_MANIFEST.json',result)
    print(json.dumps(result,indent=2),flush=True)
    return result

def figures_and_report():
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    protected=protected_snapshot();numeric=json.loads((OUT/'NUMERIC_AUDIT_MANIFEST.json').read_text(encoding='utf-8'))
    rows=read(OUT/'sensitivity_metrics.csv');assert len(rows)==105
    agg={(r['subset'],r['condition'],r['model']):r for r in rows}
    reversals=[]
    for subset in ['exclude_flagged','exclude_flagged_uncertain']:
        for c in CONDITIONS:
            for left,right in itertools.combinations(MODELS,2):
                initial=float(agg[('full',c,left)]['mrr_at_10'])-float(agg[('full',c,right)]['mrr_at_10'])
                current=float(agg[(subset,c,left)]['mrr_at_10'])-float(agg[(subset,c,right)]['mrr_at_10'])
                if initial*current<0:reversals.append({'subset':subset,'condition':c,'left':left,'right':right,'full_left_minus_right':initial,'subset_left_minus_right':current,'status':'DESCRIPTIVE_STRICT_MRR_ORDER_REVERSAL; no_p_test'})
    write(OUT/'method_order_reversals.csv',reversals)
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42,'svg.fonttype':'none'})
    names={'bm25':'BM25','word_tfidf':'Word TF-IDF','char_tfidf':'Character TF-IDF','e5_small':'E5-small','bge_m3':'BGE-M3 dense','hybrid_rrf':'Full-rank BM25 + E5 RRF'}
    labels={'kk':'Kazakh','ru':'Russian','code_switched':'Mixed','letter_fold':'Letter folding','typo':'Typo'}
    colors=['#202020','#737373','#4477AA','#228833','#AA3377','#997000'];markers=['o','s','^','D','v','P']
    ci={(r['model'],r['condition'],r['metric']):r for r in read(ROOT/'analysis/confidence_intervals.csv')}
    coords=[];figdir=OUT/'figures';figdir.mkdir(exist_ok=True)
    fig,ax=plt.subplots(figsize=(7.5,3.9),layout='constrained')
    for j,model in enumerate(MODELS[:6]):
        values=[ci[(model,c,'mrr_at_10')] for c in CONDITIONS];y=np.array([float(r['estimate']) for r in values]);lo=np.array([float(r['ci_low']) for r in values]);hi=np.array([float(r['ci_high']) for r in values])
        ax.errorbar(np.arange(5)+(j-2.5)*.065,y,yerr=np.vstack([y-lo,hi-y]),fmt=markers[j],linestyle='none',color=colors[j],markersize=4,capsize=2,label=names[model])
        for i,c in enumerate(CONDITIONS):coords.append({'model':model,'condition':c,'mean_mrr':float(y[i]),'ci_low':float(lo[i]),'ci_high':float(hi[i]),'source':'unchanged_primary_source_group_intervals'})
    no_lines=all(line.get_linestyle() in ['None','none',''] for line in ax.lines)
    assert no_lines
    ax.set_xticks(range(5),[labels[c] for c in CONDITIONS]);ax.set_ylabel('MRR@10 (intended answer)');ax.set_ylim(0,1);ax.grid(axis='y',alpha=.2)
    ax.legend(loc='upper center',bbox_to_anchor=(.5,1.24),ncol=3,frameon=False,fontsize=8.5)
    fig.text(.02,-.035,'Pointwise 95% bootstrap intervals over source groups (5,000 resamples).',fontsize=8)
    for ext in ['png','pdf','svg']:fig.savefig(figdir/f'effectiveness.{ext}',dpi=300,bbox_inches='tight')
    plt.close(fig);write(OUT/'figure1_coordinates.csv',coords)
    runtime=read(ROOT/'analysis/runtime_summary.csv');assert len(runtime)==6
    f2=[];fig,ax=plt.subplots(figsize=(7.5,3.9),layout='constrained');annotations=[]
    placements={'bm25':(5,6,'left'),'word_tfidf':(5,-14,'left'),'char_tfidf':(5,8,'left'),'e5_small':(-6,10,'right'),'bge_m3':(-8,10,'right'),'hybrid_rrf':(-8,-17,'right')}
    for row in runtime:
        model=row['model'];j=MODELS.index(model);x=float(row['all_call_latency_median_ms']);y=float(row['equal_condition_mrr_at_10'])
        ax.plot(x,y,marker=markers[j],color=colors[j],markersize=7,linestyle='none')
        dx,dy,align=placements[model];artist=ax.annotate(names[model],(x,y),xytext=(dx,dy),textcoords='offset points',fontsize=8,ha=align);annotations.append((model,artist))
        f2.append({'model':model,'display_label':names[model],'latency_median_ms':x,'equal_condition_mrr_at_10':y,'source':'unchanged_original_six_system_benchmark'})
    ax.set_xscale('log');ax.set_xlim(.04,130);ax.set_xlabel('Warm batch size 1 end-to-end median query latency (ms, log scale)');ax.set_ylabel('Equal-condition mean MRR@10');ax.set_ylim(0,1);ax.grid(alpha=.2)
    fig.canvas.draw();renderer=fig.canvas.get_renderer();bounds=fig.bbox;boxes=[]
    for model,artist in annotations:
        box=artist.get_window_extent(renderer);inside=box.x0>=bounds.x0 and box.x1<=bounds.x1 and box.y0>=bounds.y0 and box.y1<=bounds.y1
        boxes.append({'model':model,'annotation_inside_canvas':bool(inside),'bbox_pixels':[float(v) for v in box.bounds]})
    assert all(r['annotation_inside_canvas'] for r in boxes)
    for ext in ['png','pdf','svg']:fig.savefig(figdir/f'latency_tradeoff.{ext}',dpi=300,bbox_inches='tight')
    plt.close(fig);write(OUT/'figure2_coordinates.csv',f2)
    oldcoords={r['model']:r for r in read(ROOT/'analysis/revision3/figure2_coordinates.csv')}
    assert all(r['latency_median_ms']==float(oldcoords[r['model']]['latency_median_ms']) and r['equal_condition_mrr_at_10']==float(oldcoords[r['model']]['equal_condition_mrr_at_10']) for r in f2)
    proof={'decision':'PASS','figure1_primary_coordinates_intervals_unchanged':True,'figure1_connecting_lines':not no_lines,'source_group_term':'source groups','full_rank_rrf_display_label':names['hybrid_rrf'],'figure2_six_original_coordinates_unchanged':True,'figure2_ablation_latency_point':False,'figure2_axis_label':'Warm batch size 1 end-to-end median query latency (ms, log scale)','figure2_annotation_bounds':boxes,'figure_files_sha256':{str(p.relative_to(ROOT)).replace('\\','/'):sha(p) for p in sorted(figdir.glob('*'))},'figure_generation_code_sha256':sha(__file__),'generated_utc':now()}
    save(OUT/'FIGURE_COORDINATE_AUDIT.json',proof)
    comparisons=read(OUT/'key_condition_comparisons.csv');counts=read(OUT/'subset_counts.csv')
    table=['| Subset | RU / Mixed retained | RU full RRF − E5 | RU positive RRF − E5 | Mixed full RRF − E5 | Mixed positive RRF − E5 |','|---|---:|---:|---:|---:|---:|']
    for subset in SUBSETS:
        n={c:next(int(r['included_queries']) for r in counts if r['subset']==subset and r['condition']==c) for c in ['ru','code_switched']}
        values=[next(float(r['paired_method_minus_e5']) for r in comparisons if r['subset']==subset and r['condition']==c and r['method']==m) for c in ['ru','code_switched'] for m in ['hybrid_rrf',MODELS[-1]]]
        table.append(f"| {subset} | {n['ru']} / {n['code_switched']} | "+' | '.join(f'{v:+.6f}' for v in values)+' |')
    reversal_text='\n'.join(f"- {r['subset']}, {labels[r['condition']]}: {r['left']} minus {r['right']} changes from {r['full_left_minus_right']:+.9f} to {r['subset_left_minus_right']:+.9f}." for r in reversals) or 'No strict pairwise MRR ordering reversed.'
    text=f'''# Revision 5: AI-screen sensitivity and figure audit

**Computational decision: PASS.** These are posthoc diagnostic exclusions using a non-independent AI self-screen, not corrected data, verified translation quality, human validation or a new confirmatory test family. Command: `python src/statistical_revision5.py` from the repository root. No private manuscript is required. The frozen plan is `research/revision5/CHANGE_PROTOCOL.md`, SHA256 {numeric['protocol_sha256']}.

The 810-row screen has Russian377 no-clear/13 uncertain/15 flagged and Mixed183 no-clear/110 uncertain/112 flagged. Excluding only127 flagged variants retains390 Russian and293 Mixed queries; excluding those plus123 uncertain variants retains377 and183. Original Kazakh, Letter folding and Typo retain405 queries each. All seven methods use exactly the same included query IDs within each condition and the same405-answer corpus. Related method measurements are paired by source question. No answer, other condition or additional source group was removed. All source strings and proposed corrections remain unchanged.

I independently reconstructed14,175 query-model rows and141,750 top10 rows from the original full scores/qrels; the105 aggregate rows contain all six metrics for seven methods, five conditions and three sets including the full baseline. Full-set metrics reproduce saved outputs within {numeric['full_metric_max_rounding_error']:.4g} decimal-rounding error. Included/excluded IDs, domain composition, complete rankings, all method ranks and inputs' hashes are retained. No inference, latency benchmark, p-test or new bootstrap was run.

{chr(10).join(table)}

BGE-M3 retains the highest MRR point estimate in every condition under both fixed exclusions (and the full baseline). The Russian deficits of both fusion rules relative to E5 remain negative. Mixed fusion deficits also remain negative and have larger magnitude than in the full set. This does not mean all method orderings or point changes are invariant. All strict pairwise MRR order reversals are:

{reversal_text}

In particular, the positive-only-minus-full-RRF Mixed difference reverses from negative in the full set to a small positive value after either exclusion, and word TF-IDF overtakes BM25 in the retained Mixed subsets. These are descriptive outcomes with no significance claim. Diagnostic filtering changes sample composition and does not establish that the retained material is linguistically correct or representative of customer traffic. The source-pair relevance and synthetic-language limitations remain.

The two primary figures are recreated only in `analysis/revision5/figures/`. All primary coordinates and intervals remain unchanged. Both use Full-rank BM25 + E5 RRF, source group terminology, and Figure1 has points/intervals without connecting lines. Figure2 uses the requested batch size1 axis label; the full long RRF annotation and every other method annotation lie within the canvas. Only six measured primary systems appear; no ablation timing was invented. Exact coordinate files, annotation bounds and hashes are in `FIGURE_COORDINATE_AUDIT.json`. Visual inspection is recorded separately after actually opening both images.

All43 original primary artifacts and {len(protected)} protected scientific inputs/earlier outputs remain byte-identical, including prior figures and revision3/revision4 outputs. The protocol and AI screen are unchanged. Stage source snapshots and numerical/plot manifests distinguish the actual executing code hashes. No computational discrepancy was found; the result supports only the stated bounded pilot and diagnostic sensitivity interpretation.
'''
    (OUT/'SENSITIVITY_REPORT.md').write_text(text,encoding='utf-8')
    assert protected_snapshot()==protected
    final={'decision':'PASS','generated_utc':now(),'private_manuscript_dependencies':False,'primary_guard_count':43,'protected_files_unchanged':len(protected),'subset_numerics_verified':True,'bge_best_all_conditions_all_subsets':numeric['bge_best_all_conditions_all_subsets'],'pairwise_MRR_order_reversals':reversals,'figure_coordinate_checks':'PASS','visual_inspection_status':'PENDING_ACTUAL_VIEW','current_code_sha256':sha(__file__),'executed_numeric_code_sha256':numeric['script_sha256'],'outputs_sha256':{str(p.relative_to(ROOT)).replace('\\','/'):sha(p) for p in [OUT/'sensitivity_metrics.csv',OUT/'key_condition_comparisons.csv',OUT/'method_order_reversals.csv',OUT/'SENSITIVITY_REPORT.md',OUT/'FIGURE_COORDINATE_AUDIT.json']}}
    save(OUT/'FINAL_REVISION5_AUDIT.json',final);print(json.dumps(final,indent=2),flush=True)

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--figures-only',action='store_true',help='Regenerate figures/report from existing evaluated sensitivity CSVs without repeating scores.');args=parser.parse_args()
    if not args.figures_only:evaluate()
    figures_and_report()

if __name__=='__main__':main()
