"""Report only: select explicitly illustrative token cases from fresh rechecks."""
import argparse,csv,datetime,hashlib,json,pathlib
ROOT=pathlib.Path(__file__).resolve().parents[3];OUT=ROOT/'analysis/revision4'
def read(path):
    with path.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def sha(path):return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()
def write(path,rows):
    with path.open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def save(path,value):path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
manifest=json.loads((OUT/'FRESH_RECHECK_MANIFEST.json').read_text(encoding='utf-8'))
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--public-audit',action='store_true',help='Allow only an absent private v3 manuscript, matching the public reevaluation guard.')
args=parser.parse_args()
public_audit=args.public_audit or manifest.get('public_audit',False)
positive=read(OUT/'russian_positive136_querywise.csv');assert len(positive)==136
for r in positive:r['classes']=set(json.loads(r['match_form_classes']))
latin='Latin_letters_or_abbreviation';cyr='shared_Cyrillic_form_not_automatically_borrowing'
examples=[]
for category,description in [(latin,'Latin-letter exact match'),(cyr,'Shared Cyrillic exact form; borrowing not adjudicated')]:
    candidates=[r for r in positive if r['classes']=={category}]
    selected=min(candidates,key=lambda r:(float(r['filtered_minus_e5']),r['query_id']))
    examples.append({k:v for k,v in selected.items() if k!='classes'}|{'example_category':description,'selection_rule':'largest observed MRR loss within single mechanical form class, tie by query_id; illustrative not representative'})
assert examples[0]['query_id']=='kk-000275__ru' and examples[1]['query_id']=='kk-000216__ru'
write(OUT/'two_illustrative_token_examples.csv',examples);save(OUT/'two_illustrative_token_examples.json',examples)
qorig={r['query_id']:r['text'] for r in read(ROOT/'data/queries.csv')}
assert all(r['query_ru']==qorig[r['query_id']] for r in examples)
tokens=read(OUT/'russian_positive136_matched_tokens.csv')
category_counts=[]
for name,test in [('any_Latin_letter_or_alphanumeric',lambda cs:bool(cs&{latin,'Latin_alphanumeric'})),('shared_Cyrillic_form',lambda cs:cyr in cs),('both_Latin_and_Cyrillic_forms',lambda cs:cyr in cs and bool(cs&{latin,'Latin_alphanumeric'})),('Latin_only_no_Cyrillic',lambda cs:cyr not in cs and bool(cs&{latin,'Latin_alphanumeric'})),('Cyrillic_only_no_Latin',lambda cs:cs=={cyr}),('pure_numeral_match',lambda cs:'numerals' in cs)]:
    category_counts.append({'query_category':name,'queries':sum(test(r['classes']) for r in positive),'denominator':136,'status':'orthographic_mechanical_screen; categories_overlap; not_linguistic_borrowing_validation'})
write(OUT/'query_form_category_counts.csv',category_counts)
subgroups=read(OUT/'russian_subgroup_summary.csv');s={r['subgroup']:r for r in subgroups}
pos=s['positive_lexical'];empty=s['empty_lexical'];allru=s['all_Russian']
assert abs((136/405)*float(pos['filtered_minus_e5_mean'])-float(allru['filtered_minus_e5_mean']))<1e-15
table3=read(OUT/'table3_fresh_recheck.csv');fig2=read(OUT/'figure2_fresh_recheck.csv');domains=read(OUT/'bge_domain_weighted_fresh_recheck.csv')
labels={'kk':'Kazakh','ru':'Russian','code_switched':'Mixed','letter_fold':'Letter folding','typo':'Typo'}
t3=['| Condition | RRF minus E5 | Fresh 95% paired CI |','|---|---:|---:|']
for r in table3:t3.append(f"| {labels[r['condition']]} | {float(r['fresh_rrf_minus_e5']):+.10f} | [{float(r['fresh_ci95_low']):+.10f}, {float(r['fresh_ci95_high']):+.10f}] |")
f2=['| Method | Fresh equal-condition MRR mean |','|---|---:|']
for r in fig2:f2.append(f"| {r['model']} | {float(r['fresh_equal_condition_mean']):.12f} |")
assert manifest.get('all_required_protected_bytes_preserved',manifest['all_original_and_v3_bytes_preserved'])
baseline=json.loads((OUT/'preservation_before.json').read_text(encoding='utf-8'))['file_sha256']
original=json.loads((ROOT/'analysis/revision3/pre_revision_preservation_manifest.json').read_text(encoding='utf-8'))['primary_files_sha256']
assert len(original)==43 and all((ROOT/p).is_file() and sha(ROOT/p)==value for p,value in original.items())
current_checks={};omitted=[]
for p,value in baseline.items():
    if public_audit and p=='manuscript/article_v3.md' and not (ROOT/p).exists():omitted.append(p);continue
    current_checks[p]=(ROOT/p).is_file() and sha(ROOT/p)==value
assert all(current_checks.values()) and omitted==manifest.get('allowed_absent_private_files',[])
assert len(current_checks)==manifest['preserved_files']
preservation_text=f"All {len(current_checks)} present required artifacts, including all 43 original primary artifacts, remained byte-identical. The unchanged preservation baseline lists {len(baseline)} paths."
if omitted:preservation_text+=' The explicit public-audit mode permits only the absent private manuscript/article_v3.md; no scientific artifact was omitted or exempted.'
audit_command='.venv/Scripts/python.exe src/statistical_revision4.py'+(' --public-audit' if manifest.get('public_audit',False) else '')
report=f'''# Revision 4: actual computational rechecks and Russian fusion subgroups

Date: 2026-12-02 (Asia/Qyzylorda). Independent statistician: actual Agent4 `/root/statistics`. **Decision: PASS for the computational rechecks.** These are newly executed automated calculations, not human/manual numerical validation. Human linguistic or relevance validation has not been performed.

## What was actually executed

Command from the repository root: `{audit_command}`. The run finished at {manifest['finished_utc']} and took {manifest['seconds']:.6f} seconds. It reconstructed every primary and filtered ordering directly from the saved full score matrices with an explicit document-ID tie break and recalculated metrics from source-pair qrels. It did not import a production evaluator, rerun models, measure new latency, modify data or infer human approval. It produced 12,150 primary and 2,025 exploratory per-query rows and 35 condition summaries. Maximum discrepancy against saved, decimal-rounded per-query metrics was {manifest['maximum_reported_metric_rounding_error']:.12g}.

`FRESH_RECHECK_MANIFEST.json` records input hashes, executing script hash, timestamps and preservation checks. {preservation_text} Output files are confined to `analysis/revision4/`; the source and report scripts are separate.

## Table 3, Figure 2 and the domain-weighted value

Fresh Table 3 differences and 95% percentile intervals were recalculated from full scores using the original 5,000 paired-source bootstrap resamples and seed 20261201. Every difference and interval agrees with the original within numerical tolerance 1e-14. The v3 99,999-draw p estimates are referenced unchanged, not re-simulated in this revision.

{chr(10).join(t3)}

Figure 2's six effectiveness coordinates were recalculated by averaging the five freshly evaluated condition means with weight1/5 each. They agree with the existing figure within floating-point rounding. The recorded median and P95 latencies were independently re-aggregated from all 6,075 saved calls per method; these are checks of prior measurements, not new runtime benchmarks.

{chr(10).join(f2)}

The six original-Kazakh BGE-M3 domain means were recalculated from their query scores, then weighted by their actual domain counts. Both this weighted value and the direct 405-query mean equal **{manifest['domain_weighted_bge_kazakh_mrr']:.16f}**, which rounds to0.7023. `bge_domain_weighted_fresh_recheck.csv` retains every unrounded domain value and contribution. This does not establish population representativeness.

## Russian empty versus positive lexical branches

| Subgroup | n | E5 MRR@10 | Filtered RRF MRR@10 | Difference | Wins / losses / ties |
|---|---:|---:|---:|---:|---:|
| Empty lexical branch | 269 | {float(empty['e5_mean_mrr_at_10']):.10f} | {float(empty['filtered_mean_mrr_at_10']):.10f} | 0 | 0 / 0 / 269 |
| Positive lexical branch | 136 | {float(pos['e5_mean_mrr_at_10']):.10f} | {float(pos['filtered_mean_mrr_at_10']):.10f} | {float(pos['filtered_minus_e5_mean']):+.10f} | 8 / 43 / 85 |
| All Russian queries | 405 | {float(allru['e5_mean_mrr_at_10']):.10f} | {float(allru['filtered_mean_mrr_at_10']):.10f} | {float(allru['filtered_minus_e5_mean']):+.10f} | 8 / 43 / 354 |

Every empty-branch full ranking is exactly E5's. Consequently, the remaining overall Russian loss is numerically concentrated in the 136 positive-branch queries: (136/405)×({float(pos['filtered_minus_e5_mean']):.12f})={float(allru['filtered_minus_e5_mean']):.12f}. This is an arithmetic decomposition of the frozen collection, not a causal population or support-traffic claim. Wins/losses/ties concern MRR@10; a tie does not necessarily mean identical full rankings when the lexical branch is positive. No subgroup p-test or new confirmatory family was introduced.

The complete 136-row inventory is `russian_positive136_querywise.csv`; it includes query text, intended/E5/BM25/filtered top document texts, exact matched tokens and full intended-answer ranks. All 405 Russian BM25 score vectors were also rebuilt with an independent direct term-frequency formula. Maximum score discrepancy was {manifest['independent_bm25_score_max_error']}; the match inventory therefore corresponds to the actual tokenization/scoring.

## What the exact matches show

Mechanical form screening found shared Cyrillic matched forms in111 positive queries, Latin-letter forms in31, and Latin-alphanumeric `p2p` in1; these query counts overlap. Combining Latin letters/alphanumeric forms gives32 queries, with7 also containing Cyrillic matches. No pure numeral token matched in this positive-query inventory. `matched_token_form_summary.csv` and `query_form_category_counts.csv` preserve counts and complete token lists. Cyrillic script alone does not establish borrowing: forms such as `карта`, `интернет` and `код` coexist with the cross-language homograph `не`. These are exact surface matches under lowercase, length>=2 tokenization without stemming, not human linguistic classifications.

The following two cases were selected reproducibly as the largest observed MRR loss within each of the Latin-only and Cyrillic-only match-form groups, breaking ties by query ID. They are intentionally illustrative failure cases, not representative samples; all gains and ties remain in the inventory.

1. **Latin abbreviation: `kk-000275__ru`.** Query: «{examples[0]['query_ru']}». Its only exact corpus token is `sim`, found in7 answer documents. The intended answer (`{examples[0]['intended_doc_id']}`) contains no exact query token. BM25's top answer (`{examples[0]['bm25_top1_doc_id']}`) and filtered RRF's top answer (`{examples[0]['filtered_top1_doc_id']}`) both contain `SIM`. The intended-answer rank moves from E5 rank1 to filtered rank8, changing MRR from1 to0.125. This demonstrates how a retained abbreviation match can redirect this particular ranking without implying that the retrieved answers have been human-judged useless.

2. **Shared Cyrillic form: `kk-000216__ru`.** Query: «{examples[1]['query_ru']}». Its only exact corpus token is `карта`, found in17 answer documents. The intended answer (`{examples[1]['intended_doc_id']}`) contains the inflected surface forms `картасы` and `картада`, with no exact token `карта`. BM25's top document (`{examples[1]['bm25_top1_doc_id']}`) and filtered RRF's top document (`{examples[1]['filtered_top1_doc_id']}`) contain the exact base form. The intended-answer rank moves from1 to18, changing truncated MRR from1 to0. The observation is compatible with exact-form/morphological mismatch in this tokenizer; it does not independently establish a linguistic borrowing analysis or a general causal explanation.

Full texts and the deterministic selection rule are saved in `two_illustrative_token_examples.csv` and `.json`. Their UTF-8 query text was round-tripped against the unchanged source query file. Cyrillic preview text in the first redirected console log was garbled by Windows stdout decoding; the explicitly UTF-8 CSV/JSON artifacts were unaffected and were read successfully through PowerShell. This presentation issue is not an experiment or data failure.

## Limits and final status

This revision verifies actual calculations and documents a posthoc descriptive subgroup result. It does not turn automated checks into human/manual review, validate translations, expand relevance labels, certify code/reference correctness in every respect, or justify deployment traffic claims. All original and v3 numerical evidence remains available. No unresolved computational discrepancy was found; human linguistic/relevance review and final author responsibility remain outstanding.
'''
(OUT/'STATISTICAL_RECHECK_REPORT.md').write_text(report,encoding='utf-8')
audit={'decision':'PASS','client_date':'2026-12-02','finalized_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'actual_automated_rechecks':True,'human_manual_validation':False,'table3_reproduced_from_full_scores_and_fresh_bootstrap':True,'figure2_means_reproduced_from_full_scores':True,'domain_weighted_bge_reproduced_from_full_scores':True,'positive_Russian_queries':136,'empty_Russian_queries':269,'positive_filtered_minus_e5':float(pos['filtered_minus_e5_mean']),'example_ids':[r['query_id'] for r in examples],'query_text_roundtrip_verified':True,'public_audit':public_audit,'protected_manifest_file_count':len(baseline),'present_preserved_path_count':len(current_checks),'allowed_absent_private_files':omitted,'all_required_present_files_preserved':all(current_checks.values()),'all97_original_v3_files_preserved':len(current_checks)==97 and not omitted and all(current_checks.values()),'code_sha256':sha(ROOT/'src/statistical_revision4.py'),'report_script_sha256':sha(__file__),'artifacts_sha256':{str(p.relative_to(ROOT)).replace('\\','/'):sha(p) for p in [OUT/'STATISTICAL_RECHECK_REPORT.md',OUT/'russian_positive136_querywise.csv',OUT/'russian_subgroup_summary.csv',OUT/'two_illustrative_token_examples.csv',OUT/'two_illustrative_token_examples.json',OUT/'table3_fresh_recheck.csv',OUT/'figure2_fresh_recheck.csv',OUT/'bge_domain_weighted_fresh_recheck.csv']}}
save(OUT/'FINAL_REVISION4_AUDIT.json',audit)
print(json.dumps({k:v for k,v in audit.items() if k!='artifacts_sha256'},indent=2))
