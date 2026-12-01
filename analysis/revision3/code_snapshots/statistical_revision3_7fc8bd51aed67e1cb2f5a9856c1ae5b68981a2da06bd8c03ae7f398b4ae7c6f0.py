"""Independent posthoc revision analyses; never overwrite primary outputs.

Run stages only after reading analysis/revision3/REVISION3_ANALYSIS_PLAN.md.
"""
from __future__ import annotations
import os
for key in ['OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS']: os.environ[key]='1'
import argparse,collections,csv,datetime,hashlib,json,math,pathlib,shutil,time,urllib.request
import numpy as np

ROOT=pathlib.Path(__file__).resolve().parents[1]
OUT=ROOT/'analysis/revision3'
CONDITIONS=['kk','ru','code_switched','letter_fold','typo']
MODELS=['bm25','word_tfidf','char_tfidf','e5_small','bge_m3','hybrid_rrf']
METRICS=['recall_at_1','recall_at_3','recall_at_5','recall_at_10','mrr_at_10','ndcg_at_10']
LABELS={'bm25':'BM25','word_tfidf':'Word TF-IDF','char_tfidf':'Character TF-IDF','e5_small':'E5-small','bge_m3':'BGE-M3 (dense)','hybrid_rrf':'BM25 + E5 RRF'}

def sha(path):
    h=hashlib.sha256()
    with pathlib.Path(path).open('rb') as f:
        while block:=f.read(1024*1024): h.update(block)
    return h.hexdigest()

def read_csv(path):
    with pathlib.Path(path).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))

def write_csv(path,rows,fields=None):
    path=pathlib.Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields or list(rows[0]));w.writeheader();w.writerows(rows)

def save(path,value):pathlib.Path(path).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()

def preservation():
    baseline=json.loads((OUT/'pre_revision_preservation_manifest.json').read_text(encoding='utf-8'))
    checks={p:sha(ROOT/p)==value for p,value in baseline['primary_files_sha256'].items()}
    if not all(checks.values()):raise ValueError(f'Primary artifact changed: {[p for p,v in checks.items() if not v]}')
    if sha(OUT/'REVISION3_ANALYSIS_PLAN.md')!=baseline['plan_sha256']:raise ValueError('Frozen revision plan changed')
    return checks

def begin(stage):
    checks=preservation();code_sha=sha(__file__)
    snapshots=OUT/'code_snapshots';snapshots.mkdir(parents=True,exist_ok=True)
    target=snapshots/f'statistical_revision3_{code_sha}.py'
    if not target.exists():shutil.copyfile(__file__,target)
    return {'stage':stage,'started_utc':now(),'script_sha256':code_sha,'script_snapshot':str(target.relative_to(ROOT)).replace('\\','/'),'plan_sha256':sha(OUT/'REVISION3_ANALYSIS_PLAN.md'),'primary_preserved_before':all(checks.values())}

def finish(record,outputs):
    record.update({'finished_utc':now(),'primary_preserved_after':all(preservation().values()),'outputs_sha256':{str(p.relative_to(ROOT)).replace('\\','/'):sha(p) for p in outputs}})
    save(OUT/f"{record['stage']}_execution_manifest.json",record)
    print(json.dumps(record,indent=2),flush=True)

def primary_rows():
    path=ROOT/'analysis/independently_recomputed_per_query_metrics.csv'
    accepted=json.loads((ROOT/'analysis/figure_report_refresh_manifest.json').read_text(encoding='utf-8'))['numerical_outputs_unchanged_sha256']['independently_recomputed_per_query_metrics.csv']
    if sha(path)!=accepted:raise ValueError('Accepted independent per-query metrics changed')
    rows=read_csv(path)
    assert len(rows)==12150 and {r['model'] for r in rows}==set(MODELS)
    return rows

def holm(pvalues):
    p=np.asarray(pvalues,dtype=float);order=np.argsort(p,kind='stable');adjusted=np.zeros(len(p));running=0.0
    for i,j in enumerate(order):running=max(running,min(1.0,(len(p)-i)*p[j]));adjusted[j]=running
    return adjusted

def primary_pvalues():
    from scipy.stats import binomtest
    record=begin('primary_pvalues_99999');started=time.perf_counter()
    rows=primary_rows();index={(r['model'],r['condition'],r['source_id']):float(r['mrr_at_10']) for r in rows}
    sources=sorted({r['source_id'] for r in rows});assert len(sources)==405
    original={(r['left'],r['right'],r['condition']):r for r in read_csv(ROOT/'analysis/paired_comparisons.csv')}
    rng=np.random.default_rng(20261203);B=99999;results=[];null_arrays=[]
    for left,right in [('e5_small','bm25'),('bge_m3','e5_small'),('hybrid_rrf','e5_small')]:
        for condition in CONDITIONS:
            delta=np.array([index[(left,condition,s)]-index[(right,condition,s)] for s in sources])
            obs=abs(float(delta.mean()));old=original[(left,right,condition)]
            if abs(float(old['absolute_difference'])-float(delta.mean()))>1e-14:raise ValueError('Observed primary contrast changed')
            values=[];extreme=0
            for offset in range(0,B,1000):
                count=min(1000,B-offset)
                signs=rng.integers(0,2,size=(count,len(sources)),dtype=np.int8)*2-1
                stats=np.abs((signs*delta).mean(axis=1))
                values.append(stats);extreme+=int(np.count_nonzero(stats>=obs-1e-15))
            null_arrays.append(np.concatenate(values))
            interval=binomtest(extreme,B).proportion_ci(confidence_level=.95,method='exact')
            p=(extreme+1)/(B+1)
            results.append({'left':left,'right':right,'condition':condition,'metric':'mrr_at_10','absolute_difference_unchanged':float(delta.mean()),'original_ci_low_unchanged':float(old['ci_low']),'original_ci_high_unchanged':float(old['ci_high']),'draws':B,'extreme_draw_count':extreme,'p_mc_add_one':p,'p_holm_15_estimate':'','attainable_raw_minimum':1/(B+1),'at_raw_mc_floor':extreme==0,'mc_tail_q_ci95_low':float(interval.low),'mc_tail_q_ci95_high':float(interval.high),'original_draws':int(old['randomization_replicates']),'original_p_mc':float(old['p_two_sided_monte_carlo']),'original_p_holm_15':float(old['p_holm_15']),'source_groups':len(sources),'seed':20261203,'interpretation':'conditional_randomization; MC_estimate_and_tail_uncertainty; no_population_bound'})
            print(json.dumps({'contrast':f'{left}-{right}/{condition}','extreme':extreme,'draws':B,'raw_add_one_p':p}),flush=True)
    for r,value in zip(results,holm([r['p_mc_add_one'] for r in results])):r['p_holm_15_estimate']=float(value)
    csv_path=OUT/'primary_pvalues_99999.csv';write_csv(csv_path,results)
    raw=OUT/'raw';raw.mkdir(exist_ok=True)
    null_path=raw/'primary_null_absolute_mean_statistics.npz'
    np.savez_compressed(null_path,null_absolute_means=np.array(null_arrays),contrast_ids=np.array([f"{r['left']}-{r['right']}/{r['condition']}" for r in results]))
    russian=next(r for r in results if r['left']=='hybrid_rrf' and r['condition']=='ru')
    text=f'''# Monte Carlo resolution revision of the original 15 contrasts

Executed after author-requested revision, without changing original primary effects or bootstrap intervals. Draw count per contrast:99,999; seed20261203. All15 comparisons remain in the Holm family. Original9,999-draw results are preserved at `analysis/paired_comparisons.csv`; revised values are in `primary_pvalues_99999.csv`.

For Russian original RRF minus E5, observed MRR difference remains {russian['absolute_difference_unchanged']:+.10f}, with original95% paired bootstrap interval [{russian['original_ci_low_unchanged']:+.10f}, {russian['original_ci_high_unchanged']:+.10f}]. There were {russian['extreme_draw_count']} extreme simulated statistics among {B:,} draws. Add-one raw Monte Carlo p is {russian['p_mc_add_one']:.8g}; estimated Holm-adjusted p is {russian['p_holm_15_estimate']:.8g}. Raw attainable minimum is {1/(B+1):.8g}. Its95% exact binomial interval for the conditional simulation tail probability q is [{russian['mc_tail_q_ci95_low']:.8g}, {russian['mc_tail_q_ci95_high']:.8g}]. This is Monte Carlo uncertainty, not an effect interval or a population p-value bound.

The earlier raw p=.0001 and adjusted p=.0015 were finite-simulation estimates at the9,999-draw resolution floor. Replacing them mechanically with p<=.0015 would claim a bound not established by that simulation. The revised values likewise retain finite Monte Carlo resolution; a zero exceedance count does not imply an exactly zero or exactly minimum underlying randomization tail probability. Report estimates with their simulation budget and floor rather than excessive precision. The paired-label exchangeability and source independence assumptions, template dependence and lack of human linguistic validation are unchanged.

The add-one construction follows the randomization convention discussed by [Phipson and Smyth (2010)](https://doi.org/10.2202/1544-6115.1585) and [SciPy documentation](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.permutation_test.html). Exact binomial simulation intervals use [Clopper-Pearson via SciPy](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats._result_classes.BinomTestResult.proportion_ci.html). These intervals apply to raw Monte Carlo tail probabilities, not directly to Holm-adjusted estimates. No transformed adjusted-p confidence bound is asserted.
'''
    report=OUT/'P_VALUE_RESOLUTION_REPORT.md';report.write_text(text,encoding='utf-8')
    record.update({'draws_per_contrast':B,'contrasts':len(results),'seed':20261203,'seconds':time.perf_counter()-started,'russian_rrf_result':russian})
    finish(record,[csv_path,null_path,report])

def revised_figures():
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    record=begin('revised_figures')
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42,'svg.fonttype':'none'})
    cis=read_csv(ROOT/'analysis/confidence_intervals.csv')
    lookup={(r['model'],r['condition'],r['metric']):r for r in cis}
    figdir=OUT/'figures';figdir.mkdir(exist_ok=True)
    colors=['#202020','#737373','#4477AA','#228833','#AA3377','#997000'];markers=['o','s','^','D','v','P']
    fig,ax=plt.subplots(figsize=(7,3.75),layout='constrained')
    for j,model in enumerate(MODELS):
        rows=[lookup[(model,c,'mrr_at_10')] for c in CONDITIONS]
        y=np.array([float(r['estimate']) for r in rows]);low=np.array([float(r['ci_low']) for r in rows]);high=np.array([float(r['ci_high']) for r in rows])
        ax.errorbar(np.arange(5)+(j-2.5)*.065,y,yerr=np.vstack([y-low,high-y]),fmt=markers[j],linestyle='none',color=colors[j],markersize=4,capsize=2,label=LABELS[model])
    ax.set_xticks(range(5),['Kazakh','Russian','Mixed','Letter folding','Typo']);ax.set_ylabel('MRR@10 (intended answer)');ax.set_ylim(0,1);ax.grid(axis='y',alpha=.2)
    ax.legend(loc='upper center',bbox_to_anchor=(.5,1.23),ncol=3,frameon=False)
    fig.text(.02,-.035,'Pointwise 95% source-question bootstrap intervals (5,000 resamples).',fontsize=8)
    for ext in ['png','pdf','svg']:fig.savefig(figdir/f'effectiveness.{ext}',dpi=300,bbox_inches='tight')
    plt.close(fig)
    runtime=read_csv(ROOT/'analysis/runtime_summary.csv')
    assert len(runtime)==6 and {r['model'] for r in runtime}==set(MODELS)
    coords=[{'model':r['model'],'latency_median_ms':float(r['all_call_latency_median_ms']),'equal_condition_mrr_at_10':float(r['equal_condition_mrr_at_10']),'source':'unchanged_original_quiet_benchmark; no_ablation_latency'} for r in runtime]
    coord_path=OUT/'figure2_coordinates.csv';write_csv(coord_path,coords)
    fig,ax=plt.subplots(figsize=(7,3.6),layout='constrained')
    offsets={'bm25':(5,6),'word_tfidf':(5,-14),'char_tfidf':(5,8),'e5_small':(-62,10),'bge_m3':(-86,10),'hybrid_rrf':(7,-14)}
    for r in coords:
        j=MODELS.index(r['model']);x=r['latency_median_ms'];y=r['equal_condition_mrr_at_10']
        ax.plot(x,y,marker=markers[j],color=colors[j],markersize=7,linestyle='none')
        ax.annotate(LABELS[r['model']],(x,y),xytext=offsets[r['model']],textcoords='offset points',fontsize=8)
    ax.set_xscale('log');ax.set_xlabel('Warm batch1 end-to-end median query latency (ms, log scale)');ax.set_ylabel('Equal-condition mean MRR@10');ax.set_ylim(0,1);ax.grid(alpha=.2)
    for ext in ['png','pdf','svg']:fig.savefig(figdir/f'latency_tradeoff.{ext}',dpi=300,bbox_inches='tight')
    plt.close(fig)
    record.update({'figure1_connecting_lines':False,'figure2_original_coordinates_unchanged':True,'figure2_method_count':6,'exploratory_ablation_latency_present':False})
    finish(record,[coord_path]+sorted(figdir.glob('*')))

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--stage',choices=['pvalues','figures'],required=True);args=parser.parse_args()
    if args.stage=='pvalues':primary_pvalues()
    else:revised_figures()

if __name__=='__main__':main()
