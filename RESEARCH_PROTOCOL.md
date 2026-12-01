# Frozen experimental protocol v1

Freeze date: 2026-12-01, Asia/Qyzylorda. Freeze occurs before any retrieval effectiveness output. Lead approval: computational pilot design approved; all translated/code-switched findings remain provisional pending human validation.

## Scope and research questions

Controlled answer-retrieval pilot on the public mangi-llm/kazakh-customer-support-qa subset. Compare lexical, dense and rank-fusion methods on original Kazakh, Russian translation, controlled code switching, Kazakh-letter folding and deterministic typographical perturbations. This is not a real transcript/deployment study. KazSwitch already studies Kazakh–Russian generation; KazQAD already studies Kazakh QA/retrieval. No claim of first benchmark or broad novelty is authorized.

## Data and relevance

Use the verified 406 public source records at revision c687381ed78d59de46eb9f4640dfb8e85c90a69a, CC BY 4.0, attributed to Mäñgi ÜTM/mangi-llm. Keep raw data unchanged. Deduplicate answers using documented exact normalization. Index only reference answer text; never index questions, intent, IDs, domain labels or generated variants. Reference pairing supplies one relevant answer (or the corresponding exact-answer group); this is incomplete relevance, not expert exhaustive judgments. Record near duplicates, semantic ambiguity, exact question-in-answer overlap and lexical-overlap distributions. Do not exclude difficult questions based on model performance.

Every source yields five query conditions when generation succeeds. Stable source IDs group all variants. No training or fitting on query labels; the entire source-question set is a fixed test benchmark. TF-IDF vocabulary and IDF are fitted only on answers. Translations are frozen agent-generated text with recorded provenance and hashes. Controlled code switching is generated from documented bilingual substitutions; naturalness and semantic equivalence require human review. Original source has curated/templated provenance, not authenticated conversations. Missing or invalid variants must be logged, never silently replaced after scores.

## Fixed methods

- BM25: k1=1.2, b=0.75; Unicode lowercase word tokenization, no stemming or tuned stop list.
- Word TF-IDF: lowercase, word 1-2 grams, L2 normalization, cosine similarity; fixed defaults otherwise.
- Character TF-IDF: char_wb 3-5 grams, lowercase, L2 normalization, cosine similarity.
- intfloat/multilingual-e5-small: pinned public model revision, recommended query/passsage prefixes, attention-mask mean pooling and L2 normalization; maximum512 tokens.
- BAAI/bge-m3: pinned public model revision, dense CLS embedding and L2 normalization, no E5-style instructions; maximum512 tokens for this short-text corpus. Verify no input truncation or report it. Dense mode only, not its learned sparse or multi-vector modes.
- Hybrid: equal-weight reciprocal rank fusion of BM25 and E5; k=60; full corpus ranks. This pair and constant are chosen before results. No data-dependent selection of the better dense model.

Use FP32 by default; if memory requires FP16 record the decision and apply the same precision to both dense systems. Stable descending score ranks with doc_id tie break. Identical corpus, queries and qrels across methods. Record exact dependency/model revisions, random seed20261201, hardware, device, truncation counts and failures. Cache answer embeddings with content/model hashes. A model failure leaves a missing result with logs.

## Metrics and runtime

Compute Recall@1/3/5/10, MRR@10, nDCG@10 against source-pair qrels. With one relevant answer Recall@k equals hit rate and nDCG has one-gain interpretation. Save top10 rankings and per-query metrics and latency calls. Equal macro weighting across source questions within each condition; pooled metrics must be labeled.

Separate download/model loading time, answer indexing time and warm query latency. Primary latency is batch1 end-to-end (tokenization, query encoding, full-corpus scoring, sorting; hybrid includes both branches and fusion), excluding load/index. GPU synchronize before/after timed dense calls. Ten untimed warmups, three passes over all queries in a seeded random order; record each call, median/P95 and number of calls. If runtime constraints require fewer passes, record this explicitly before final evaluation and retain the failed plan. GPU dense vs CPU lexical results are hardware-specific systems measurements, not equal-device algorithm claims. Batched throughput is not query latency.

## Independent audit and statistics

Auditor independently recomputes metrics from raw rankings/qrels, checks leakage and ambiguity, and reproduces selected rankings. Paired/grouped bootstrap resampling by source question (5,000 replicates, fixed seed), preserving conditions and model pairing, gives 95% percentile intervals and absolute paired differences. Primary exploratory MRR contrasts: E5 minus BM25, BGE minus E5, hybrid minus E5 within each of five conditions (15 tests); use paired randomization or an appropriate paired test and Holm correction over the declared family. No automatic significance claims. Domain breakdowns descriptive with sample sizes; report both harm and benefit, no favorable subset selection.

## Gates and publication

Gate1: verified source/license, modest gap, frozen method and integrity safeguards. Gate2 requires real logs/results, independent metric reproduction and no unresolved critical implementation/leakage issue. Gate3 requires scientific and fact reviews with no unresolved Critical/Major issue. Up to3 review cycles; never force PASS. Formatting follows saved official CASJ files; if scientific gates fail produce an explicitly incomplete research report. Required human authorship, conflict/funding declarations, semantic/relevance validation and final responsibility cannot be inferred or fabricated. No submission or payment.
