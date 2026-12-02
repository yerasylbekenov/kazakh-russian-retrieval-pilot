"""Prepare isolated one-pass model verification, preserving every primary byte."""
from pathlib import Path
import datetime,hashlib,json,yaml
ROOT=Path(__file__).resolve().parents[3]
baseline=json.loads((ROOT/'analysis/revision3/pre_revision_preservation_manifest.json').read_text(encoding='utf-8'))['primary_files_sha256']
assert len(baseline)==43
actual={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in baseline}
assert actual==baseline
config=yaml.safe_load((ROOT/'configs/experiment.yaml').read_text(encoding='utf-8'))
config['results_dir']='results/revision4/inference_replay'
config['cache_dir']='results/revision4/inference_replay/cache'
config['runtime']['passes']=1
config['dense']['reuse_index']=False
target=ROOT/'agents/lead/revision4/replay_config.yaml'
target.write_text(yaml.safe_dump(config,allow_unicode=True,sort_keys=False),encoding='utf-8')
plan={
    'recorded_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
    'purpose':'Fresh inference verification against retained scores/ranks, not replacement primary timings or a new tuned evaluation',
    'query_count':2025,'documents':405,'models':config['models'],
    'passes':1,'warmups':10,'precision':'float32','data_unchanged':True,
    'changed_configuration_fields':['results_dir','cache_dir','runtime.passes'],
    'primary_files_before':actual,
    'config_sha256':hashlib.sha256(target.read_bytes()).hexdigest(),
    'command':['.venv/Scripts/python.exe','src/run_experiments.py','--config','agents/lead/revision4/replay_config.yaml','--timing-context','revision4_verification_only']
}
(ROOT/'agents/lead/revision4/INFERENCE_REPLAY_PLAN.json').write_text(json.dumps(plan,indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in plan.items() if k!='primary_files_before'},indent=2))
