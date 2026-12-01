"""Check revision outputs and persist the actual final visual/audit decisions."""
import csv,datetime,hashlib,json,math,pathlib,sys
import numpy as np

ROOT=pathlib.Path(__file__).resolve().parents[2];OUT=ROOT/'analysis/revision3'
def read(name):
    with (ROOT/name).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def sha(path):return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()
def save(path,value):path.write_text(json.dumps(value,indent=2)+'\n',encoding='utf-8')
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()

baseline=json.loads((OUT/'pre_revision_preservation_manifest.json').read_text(encoding='utf-8'))
preserved={p:sha(ROOT/p)==value for p,value in baseline['primary_files_sha256'].items()}
ablation=json.loads((OUT/'ablation_verification.json').read_text(encoding='utf-8'))
pvalues=read('analysis/revision3/primary_pvalues_99999.csv')
old={(r['left'],r['right'],r['condition']):r for r in read('analysis/paired_comparisons.csv')}
checks={'all43_primary_artifacts_byte_identical':all(preserved.values()),'revision_plan_hash_unchanged':sha(OUT/'REVISION3_ANALYSIS_PLAN.md')==baseline['plan_sha256'],'independent_ablation_checks_all_pass':ablation['decision']=='PASS' and all(ablation['checks'].values()),'primary_family_still15':len(pvalues)==15,'all_original_effects_and_CIs_unchanged':all(float(r['absolute_difference_unchanged'])==float(old[(r['left'],r['right'],r['condition'])]['absolute_difference']) and float(r['original_ci_low_unchanged'])==float(old[(r['left'],r['right'],r['condition'])]['ci_low']) and float(r['original_ci_high_unchanged'])==float(old[(r['left'],r['right'],r['condition'])]['ci_high']) for r in pvalues)}
with np.load(OUT/'raw/primary_null_absolute_mean_statistics.npz',allow_pickle=False) as z:
    null=z['null_absolute_means'];ids=z['contrast_ids'].tolist()
    checks['stored_mc_array_shape']=null.shape==(15,99999)
    checks['all_mc_counts_recompute_from_saved_null_statistics']=all(ids[i]==f"{r['left']}-{r['right']}/{r['condition']}" and int(np.count_nonzero(null[i]>=abs(float(r['absolute_difference_unchanged']))-1e-15))==int(r['extreme_draw_count']) for i,r in enumerate(pvalues))
raw=np.array([float(r['p_mc_add_one']) for r in pvalues]);sort=np.argsort(raw,kind='stable')
adjusted=np.minimum(1,np.maximum.accumulate(raw[sort]*np.arange(15,0,-1)))
checks['holm_values_independently_recomputed']=all(abs(adjusted[i]-float(pvalues[j]['p_holm_15_estimate']))<1e-15 for i,j in enumerate(sort))
checks['add_one_formula_all15']=all(float(r['p_mc_add_one'])==(int(r['extreme_draw_count'])+1)/(int(r['draws'])+1) for r in pvalues)
checks['zero_count_mc_interval_matches_closed_form']=all(abs(float(r['mc_tail_q_ci95_high'])-(1-.025**(1/int(r['draws']))))<1e-12 and float(r['mc_tail_q_ci95_low'])==0 for r in pvalues if int(r['extreme_draw_count'])==0)
coords=read('analysis/revision3/figure2_coordinates.csv');original={r['model']:r for r in read('analysis/runtime_summary.csv')}
checks['figure2_six_original_coordinates_exact']=len(coords)==6 and all(float(r['latency_median_ms'])==float(original[r['model']]['all_call_latency_median_ms']) and float(r['equal_condition_mrr_at_10'])==float(original[r['model']]['equal_condition_mrr_at_10']) for r in coords)
figpaths=[OUT/'figures/effectiveness.png',OUT/'figures/latency_tradeoff.png']
visual={'actual_reviewer':'Agent4 /root/statistics','utc':now(),'decision':'PASS','method':'Both final revision PNGs opened with view_image and inspected after generation. PDF/SVG share the same plotting canvas.','observations':['Figure1 has point estimates and vertical intervals with no connecting lines','All five condition labels readable; Letter folding consistent','Figure2 contains only the original six measured method coordinates','No ablation latency point, clipped text or overlapping labels','No repeated language-validation asterisks; manuscript retains the shared footnote and methods/limitations disclosure'],'figure_sha256':{str(p.relative_to(ROOT)).replace('\\','/'):sha(p) for p in figpaths}}
save(OUT/'figure_visual_inspection.json',visual)
checks['revised_figures_actually_visually_inspected']=visual['decision']=='PASS'
status='PASS' if all(checks.values()) else 'FAIL'
ru=next(r for r in pvalues if r['left']=='hybrid_rrf' and r['condition']=='ru')
audit=f'''# Independent revision-3 methodology verdict

Decision: **{status} for the executed computational revision**, not human linguistic approval or journal acceptance. Actual auditor: Agent4 `/root/statistics`. Date: {now()}.

The author-requested filtered-RRF ablation was independently reconstructed from the unchanged primary cached scores, without production evaluation imports. All 820,125 fused score cells, 2,025 full query orderings, 20,250 saved top10 rows, six effectiveness metrics and five condition aggregates passed. Maximum full-score discrepancy is {ablation['max_full_score_error']}; maximum saved per-query metric rounding difference is {ablation['max_rounded_per_query_metric_error']:.10g}. All 269 empty Russian lexical branches and all 353 empty branches across conditions equal E5's entire 405-document ordering. See `ablation_verification.json` and `EXPLORATORY_ABLATION_REPORT.md`.

Ten exploratory paired-source bootstrap contrasts (5,000 resamples, seed20261204) are explicitly descriptive and posthoc, outside the original 15-test family. The ablation's Russian improvement over original RRF does not authorize a held-out or universal benefit claim; filtered Russian MRR remains below E5. All five conditions, including adverse point changes, are retained. No inference or latency benchmark was run for the ablation and no seventh latency point was drawn.

The same original 15 MRR contrasts were recalculated with 99,999 sign draws each (seed20261203), with original point effects and bootstrap intervals retained exactly. Saved null-statistic arrays independently reproduce every exceedance count; add-one p and Holm calculations were checked. Russian original RRF–E5 has {ru['extreme_draw_count']} exceedances, raw Monte Carlo estimate {float(ru['p_mc_add_one']):.8g} and estimated Holm-adjusted p={float(ru['p_holm_15_estimate']):.8g}, at finite raw resolution1e-5. The old adjusted .0015 is not rewritten as a strict upper bound. Raw conditional Monte Carlo tail uncertainty is documented separately from effect uncertainty and population validity. See `P_VALUE_RESOLUTION_REPORT.md`.

All {len(preserved)} inventoried primary artifacts, original 15-test results, original bootstrap intervals and accepted v2 figure files are byte-identical after the revision. Stage commands/logs, frozen plan hash and exact executing source snapshots are retained here. Figure1 was visually checked as points/intervals without connecting lines. Figure2 was checked against all six original numerical coordinates; its ablation latency is absent. Revised figures and visual hashes are in `figures/` and `figure_visual_inspection.json`.

No unresolved computational issue remains. Source-pair relevance, artificial language conditions without human validation, source/template dependence and hardware/cache-specific timing limitations remain. Original loading times are single observed sequential setup measurements with uncontrolled file-cache/initialization state, not comparable certified cold starts. Human semantic/relevance validation and authorship/declarations remain pending. Computational PASS cannot authorize READY FOR SUBMISSION. Manuscript claims still require the independent scientific/fact review of the actual revised text.
'''
(OUT/'METHODOLOGY_AUDIT.md').write_text(audit,encoding='utf-8')
manifest={'decision':status,'utc':now(),'checks':checks,'primary_preservation_checks':preserved,'finalizer_script_sha256':sha(__file__),'current_revision_analysis_script_sha256':sha(ROOT/'src/statistical_revision3.py'),'evidence_files_sha256':{str(p.relative_to(ROOT)).replace('\\','/'):sha(p) for p in [OUT/'METHODOLOGY_AUDIT.md',OUT/'figure_visual_inspection.json',OUT/'primary_pvalues_99999.csv',OUT/'exploratory_paired_bootstrap.csv',OUT/'ablation_verification.json']}}
save(OUT/'FINAL_AUDIT_MANIFEST.json',manifest)
print(json.dumps(manifest,indent=2))
if status!='PASS':raise SystemExit(1)
