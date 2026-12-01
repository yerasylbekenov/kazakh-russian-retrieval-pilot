"""Rebuild the fixed answer-retrieval pilot data; no model or API generation.

The translated and code-switched strings are frozen agent-authored artifacts.
They are not human validated. Rebuilding reuses them, never silently regenerates.
"""
from __future__ import annotations
import argparse, collections, csv, datetime, difflib, hashlib, json, pathlib, random, re, unicodedata, urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1]
DATA = ROOT / 'data'
REVISION = 'c687381ed78d59de46eb9f4640dfb8e85c90a69a'
REPO = 'mangi-llm/kazakh-customer-support-qa'
SOURCE_FILE = 'dataaqparatfullemes.jsonl'
SEED = 20261201
EXCLUDED = {'kk-000146': 'Source greeting question occurs verbatim in its answer; excluded source group and answer document before any scoring, to meet the no-verbatim-query-in-index rule.'}
FOLD = dict(zip('әғқңөұүһіӘҒҚҢӨҰҮҺІ', 'агкноуухиАГКНОУУХИ'))
TOKEN = re.compile(r'[^\W_]+', re.UNICODE)

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def normalize(text):
    return ' '.join(unicodedata.normalize('NFC', text).casefold().split())

def tokens(text):
    return set(TOKEN.findall(normalize(text)))

def write_csv(path, rows, fields=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields or list(rows[0]))
        w.writeheader()
        w.writerows(rows)

def save_json(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

def typo(text, source_id):
    """One non-identical adjacent-letter transposition inside a Cyrillic word."""
    positions=[]
    for match in re.finditer(r'[А-Яа-яЁёӘәҒғҚқҢңӨөҰұҮүҺһІі]{4,}', text):
        positions.extend(i for i in range(match.start(), match.end()-1) if text[i] != text[i+1])
    if not positions:
        return text, {'operation':'none', 'reason':'no_eligible_cyrillic_word'}
    derived = int.from_bytes(hashlib.sha256(f'{SEED}:{source_id}'.encode()).digest()[:8], 'big')
    i=random.Random(derived).choice(positions)
    out=text[:i]+text[i+1]+text[i]+text[i+2:]
    return out, {'operation':'adjacent_transposition', 'position_zero_based':i, 'before':text[i:i+2], 'after':out[i:i+2], 'per_source_seed':derived}

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--download', action='store_true', help='Retrieve only the pinned public source revision.')
    args=parser.parse_args()
    (DATA/'raw').mkdir(parents=True, exist_ok=True)
    (DATA/'processed').mkdir(parents=True, exist_ok=True)
    if args.download:
        for remote, local in [(SOURCE_FILE, SOURCE_FILE),('README.md','README_source.md')]:
            url=f'https://huggingface.co/datasets/{REPO}/resolve/{REVISION}/{remote}'
            (DATA/'raw'/local).write_bytes(urllib.request.urlopen(url).read())
    source_path=DATA/'raw'/SOURCE_FILE
    assert sha(source_path)=='6cf75775366d05da57a2ccf3daafa69947875faea22de455ca089f7d68d88cd2', 'Pinned raw source bytes changed'
    raw_rows=[json.loads(line) for line in source_path.read_text(encoding='utf-8-sig').splitlines() if line.strip()]
    assert len(raw_rows)==406 and len({r['id'] for r in raw_rows})==406
    rows=[r for r in raw_rows if r['id'] not in EXCLUDED]
    write_csv(DATA/'processed'/'excluded_sources.csv',[{'source_id':sid,'reason':reason,'removed_conditions':'kk;ru;code_switched;letter_fold;typo','decision_before_scores':True} for sid,reason in EXCLUDED.items()])
    required=['id','lang','domain','subdomain','intent','question','answer','slots']
    for row in rows:
        assert all(k in row for k in required)
        assert row['question'].strip() and row['answer'].strip()
    with (DATA/'processed'/'agent_variants.tsv').open(encoding='utf-8', newline='') as f:
        generated={r['source_id']:r for r in csv.DictReader(f, delimiter='\t')}
    assert sha(DATA/'processed'/'agent_variants.tsv')=='aed12d42eccd03146a38891af60969f3f6c1556507a220faaf2316ab8a14b420', 'Frozen generated text changed; amend protocol before use'
    assert set(generated)=={r['id'] for r in raw_rows}
    assert all(v['ru'].strip() and v['code_switched'].strip() for v in generated.values())
    corpus, answer_to_doc, source_docs=[],{},{}
    for row in rows:
        key=normalize(row['answer'])
        if key not in answer_to_doc:
            doc_id='doc-'+hashlib.sha256(key.encode()).hexdigest()[:16]
            answer_to_doc[key]=doc_id
            corpus.append({'doc_id':doc_id,'text':row['answer']})
        source_docs[row['id']]=answer_to_doc[key]
    with (DATA/'corpus.jsonl').open('w', encoding='utf-8') as f:
        for doc in corpus:
            f.write(json.dumps(doc, ensure_ascii=False)+'\n')
    assert len({d['doc_id'] for d in corpus})==len(corpus), 'Document hash collision'
    mappings=[{'source_id':r['id'],'doc_id':source_docs[r['id']],'domain':r['domain'],'subdomain':r['subdomain'],'intent':r['intent']} for r in rows]
    write_csv(DATA/'processed'/'source_documents.csv',mappings)
    queries,qrels,perturbations=[],[],[]
    for row in rows:
        sid=row['id']; original=row['question']
        typo_text, edit=typo(original,sid)
        condition_texts=[('kk',original,'original_public_curated_qa'),('ru',generated[sid]['ru'].strip(),'agent_authored_translation_unvalidated'),('code_switched',generated[sid]['code_switched'].strip(),'agent_authored_controlled_mixture_unvalidated'),('letter_fold',original.translate(str.maketrans(FOLD)),'deterministic_full_specific_letter_folding'),('typo',typo_text,'deterministic_single_adjacent_transposition')]
        for condition,text,provenance in condition_texts:
            qid=f'{sid}__{condition}'
            queries.append({'query_id':qid,'source_id':sid,'condition':condition,'text':text,'domain':row['domain'],'split':'test','provenance':provenance,'human_validated':'false'})
            qrels.append({'query_id':qid,'doc_id':source_docs[sid],'relevance':1})
            perturbations.append({'query_id':qid,'source_id':sid,'condition':condition,'changed':text!=original,'char_change_fraction':1-difflib.SequenceMatcher(None,original,text,autojunk=False).ratio(),'edit':json.dumps(edit if condition=='typo' else {},ensure_ascii=False)})
    write_csv(DATA/'queries.csv',queries)
    write_csv(DATA/'qrels.csv',qrels)
    write_csv(DATA/'processed'/'perturbation_audit.csv',perturbations)
    # A domain-balanced sample of 5 source groups per domain, preserving all conditions.
    review_ids=set()
    for domain in sorted({r['domain'] for r in rows}):
        ids=sorted(r['id'] for r in rows if r['domain']==domain)
        rng=random.Random(SEED+sum(ord(c) for c in domain)); rng.shuffle(ids)
        review_ids.update(ids[:5])
    by_id={r['id']:r for r in rows}
    review=[]
    for q in queries:
        if q['source_id'] in review_ids:
            review.append({**q,'original_kk':by_id[q['source_id']]['question'],'reference_answer':by_id[q['source_id']]['answer'],'semantic_equivalence':'PENDING','linguistic_naturalness':'PENDING','reviewer_name':'','review_date':'','notes':''})
    write_csv(DATA/'human_review_sample.csv',review)
    # Exhaustive character-based near-duplicate screen, not a relevance expansion.
    near=[]
    for field,threshold in [('question',0.80),('answer',0.85)]:
        for i,a in enumerate(rows):
            na=normalize(a[field])
            for b in rows[i+1:]:
                nb=normalize(b[field])
                if min(len(na),len(nb))/max(len(na),len(nb)) < threshold/(2-threshold):
                    continue
                matcher=difflib.SequenceMatcher(None,na,nb,autojunk=False)
                if matcher.quick_ratio()<threshold:
                    continue
                similarity=matcher.ratio()
                if similarity>=threshold:
                    near.append({'field':field,'source_id_a':a['id'],'source_id_b':b['id'],'similarity':similarity,'same_domain':a['domain']==b['domain'],'text_a':a[field],'text_b':b[field],'relevance_status':'unjudged_alternative_not_assumed_relevant'})
    write_csv(DATA/'processed'/'near_duplicates.csv',near,['field','source_id_a','source_id_b','similarity','same_domain','text_a','text_b','relevance_status'])
    leaks=[]
    for r in rows:
        question=normalize(r['question'])
        for d in corpus:
            if question in normalize(d['text']):
                leaks.append({'source_id':r['id'],'doc_id':d['doc_id'],'question':r['question'],'answer':d['text'],'source_relevant':d['doc_id']==source_docs[r['id']]})
    write_csv(DATA/'processed'/'question_in_answer.csv',leaks,['source_id','doc_id','question','answer','source_relevant'])
    lexical=[]
    for r in rows:
        qt=tokens(r['question']); at=tokens(r['answer'])
        jaccard=len(qt&at)/len(qt|at)
        alternatives=[(len(qt&tokens(d['text']))/len(qt|tokens(d['text'])),d['doc_id']) for d in corpus if d['doc_id']!=source_docs[r['id']]]
        overlap,other=max(alternatives)
        lexical.append({'source_id':r['id'],'relevant_token_jaccard':jaccard,'max_other_token_jaccard':overlap,'max_other_doc_id':other,'other_exceeds_paired':overlap>jaccard})
    write_csv(DATA/'processed'/'lexical_overlap.csv',lexical)
    candidate_pairs=[('kk-000042','kk-000229','Nearly identical prepayment-penalty questions; answers differ in specificity and legal assertion.'),('kk-000192','kk-000234','Near-equivalent transfer-recall questions; both answers may be useful.'),('kk-000098','kk-000317','Related diagnostic-cost questions with differently qualified price claims.')]
    relevance_review=[]
    for a,b,note in candidate_pairs:
        for sid,alternative in [(a,b),(b,a)]:
            relevance_review.append({'source_id':sid,'original_question':by_id[sid]['question'],'paired_doc_id':source_docs[sid],'paired_answer':by_id[sid]['answer'],'candidate_doc_id':source_docs[alternative],'candidate_answer':by_id[alternative]['answer'],'reason':note,'human_relevance_judgment':'PENDING','label_used_in_qrels':False})
    write_csv(DATA/'processed'/'relevance_review_candidates.csv',relevance_review)
    counts={}
    for condition in ['kk','ru','code_switched','letter_fold','typo']:
        ps=[p for p in perturbations if p['condition']==condition]
        counts[condition]={'n':len(ps),'changed':sum(p['changed'] for p in ps),'no_op':sum(not p['changed'] for p in ps),'mean_character_change_fraction':sum(p['char_change_fraction'] for p in ps)/len(ps)}
    stats={
        'dataset':REPO,'revision':REVISION,'license':'CC-BY-4.0','seed':SEED,
        'source_records':len(raw_rows),'evaluation_source_records':len(rows),'excluded_sources':EXCLUDED,'unique_answers_normalized':len(corpus),'queries':len(queries),'qrels':len(qrels),
        'domains':dict(collections.Counter(r['domain'] for r in rows)),
        'raw_domains':dict(collections.Counter(r['domain'] for r in raw_rows)),
        'subdomains':dict(collections.Counter(r['subdomain'] for r in rows)),
        'domain_subdomain_pairs':len({(r['domain'],r['subdomain']) for r in rows}),
        'unique_intents':len({r['intent'] for r in rows}),
        'field_presence_raw':{f:sum(f in r for r in raw_rows) for f in sorted(set().union(*(r.keys() for r in raw_rows)))},
        'required_null_counts_raw':{f:sum(r.get(f) is None for r in raw_rows) for f in required},
        'required_empty_string_counts_raw':{f:sum(isinstance(r.get(f),str) and not r[f].strip() for r in raw_rows) for f in required},
        'duplicate_counts_normalized':{f:len(rows)-len({normalize(str(r[f])) for r in rows}) for f in ['question','answer','intent']},
        'near_duplicate_pairs':{field:sum(r['field']==field for r in near) for field in ['question','answer']},
        'verbatim_question_in_answer_pairs':len(leaks),'source_relevant_question_in_answer':sum(r['source_relevant'] for r in leaks),
        'questions_with_higher_other_token_overlap':sum(r['other_exceeds_paired'] for r in lexical),
        'records_with_slots':sum(bool(r['slots']) for r in rows),
        'slot_counts':dict(collections.Counter(s for r in rows for s in r['slots'])),
        'source_question_variants_excluded':sum(len(r.get('question_variants',[])) for r in rows),
        'perturbations':counts,'human_review_source_groups':len(review_ids),'human_review_rows':len(review),'human_validation_completed':False,
        'fold_mapping':FOLD,
        'hashes':{str(p.relative_to(ROOT)).replace('\\','/'):sha(p) for p in [source_path,DATA/'raw'/'README_source.md',DATA/'processed'/'agent_variants.tsv',DATA/'queries.csv',DATA/'corpus.jsonl',DATA/'qrels.csv']}
    }
    save_json(DATA/'dataset_statistics.json',stats)
    manifest={'dataset_revision':REVISION,'raw_source_sha256':sha(source_path),'generation':'Agent 2 authored Russian translations and controlled mixed-language variants in this session; exact strings frozen in agent_variants.tsv. No translation API/model used.','language_validation':'No independent human linguistic validation; both conditions provisional. Agent self-check is not human review.','code_switching':'Controlled lexical/clausal replacements and discourse insertions, not sampled authentic code-switching. Kazakh case endings attached to Russian stems may be unnatural.','generated_artifact_sha256':sha(DATA/'processed'/'agent_variants.tsv'),'seed':SEED,'human_validated':False}
    save_json(DATA/'processed'/'generation_manifest.json',manifest)
    print(json.dumps({k:stats[k] for k in ['source_records','unique_answers_normalized','queries','near_duplicate_pairs','verbatim_question_in_answer_pairs','perturbations']},ensure_ascii=False,indent=2))

if __name__=='__main__':
    main()
