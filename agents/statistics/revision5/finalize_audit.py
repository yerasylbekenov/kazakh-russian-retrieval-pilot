"""Persist actual visual inspection and compare independent numeric outputs."""
import csv,datetime,hashlib,json,pathlib
ROOT=pathlib.Path(__file__).resolve().parents[3];OUT=ROOT/'analysis/revision5'
def read(path):
    with path.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def sha(path):return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()
def save(path,value):path.write_text(json.dumps(value,indent=2)+'\n',encoding='utf-8')
metrics=read(OUT/'sensitivity_metrics.csv');idx={(r['subset'],r['model'],r['condition']):r for r in metrics}
blind=read(ROOT/'agents/fact_checker/revision5/blind_sensitivity_metrics.csv')
metric_names=['recall_at_1','recall_at_3','recall_at_5','recall_at_10','mrr_at_10','ndcg_at_10'];errors=[]
for row in blind:
    subset='exclude_flagged_uncertain' if row['subset']=='exclude_flagged_and_uncertain' else row['subset']
    local=idx[(subset,row['model'],row['condition'])]
    assert int(row['n_queries'])==int(local['query_count'])
    errors.extend(abs(float(row[k])-float(local[k])) for k in metric_names)
assert len(errors)==420 and max(errors)<1e-12
baseline=json.loads((OUT/'preservation_before.json').read_text(encoding='utf-8'))['file_sha256']
assert all((ROOT/p).is_file() and sha(ROOT/p)==value for p,value in baseline.items())
numeric=json.loads((OUT/'NUMERIC_AUDIT_MANIFEST.json').read_text(encoding='utf-8'))
figure=json.loads((OUT/'FIGURE_COORDINATE_AUDIT.json').read_text(encoding='utf-8'))
assert numeric['decision']=='PASS' and figure['decision']=='PASS'
assert numeric['script_sha256']==sha(ROOT/'src/statistical_revision5.py')
assert all(sha(ROOT/p)==value for p,value in figure['figure_files_sha256'].items())
visual={'decision':'PASS','actual_reviewer':'Agent4 /root/statistics','inspected_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'method':'Both final PNGs opened through view_image at full resolution and visually inspected; PDF/SVG share the same Matplotlib canvas.','checks':['Full-rank BM25 + E5 RRF appears consistently on both figures','Figure1 has point estimates/vertical intervals and no connecting lines','Source groups note is readable','Figure2 uses Warm batch size 1 end-to-end median query latency (ms, log scale)','The complete long RRF annotation is inside the canvas, with no clipped or overlapping labels','Exactly six original Figure2 coordinates; no invented ablation latency'],'image_sha256':{str(p.relative_to(ROOT)).replace('\\','/'):sha(p) for p in [OUT/'figures/effectiveness.png',OUT/'figures/latency_tradeoff.png']}}
save(OUT/'VISUAL_INSPECTION.json',visual)
final=json.loads((OUT/'FINAL_REVISION5_AUDIT.json').read_text(encoding='utf-8'))
final.update({'decision':'PASS','finalized_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'visual_inspection_status':'PASS_ACTUAL_FULL_IMAGE_VIEW','executed_numeric_code_sha256':numeric['script_sha256'],'current_code_sha256':sha(ROOT/'src/statistical_revision5.py'),'independent_fact_checker_metric_cells_compared':len(errors),'independent_fact_checker_max_absolute_metric_difference':max(errors),'protected_files_unchanged':len(baseline),'default_public_reproduction_command':'python src/statistical_revision5.py','private_manuscript_dependencies':False,'required_public_scientific_guard_manifest':'analysis/revision5/preservation_before.json','new_human_validation':False,'new_hypothesis_tests':False})
for p in [OUT/'sensitivity_metrics.csv',OUT/'key_condition_comparisons.csv',OUT/'method_order_reversals.csv',OUT/'SENSITIVITY_REPORT.md',OUT/'FIGURE_COORDINATE_AUDIT.json',OUT/'VISUAL_INSPECTION.json',OUT/'NUMERIC_AUDIT_MANIFEST.json']:
    final['outputs_sha256'][str(p.relative_to(ROOT)).replace('\\','/')]=sha(p)
save(OUT/'FINAL_REVISION5_AUDIT.json',final)
print(json.dumps({k:v for k,v in final.items() if k not in ['outputs_sha256','pairwise_MRR_order_reversals']},indent=2))
