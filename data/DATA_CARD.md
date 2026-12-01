# Data card: controlled answer-retrieval pilot

## Source, version, license and provenance

The public source is `mangi-llm/kazakh-customer-support-qa`, attributed to Mäñgi ÜTM / mangi-llm community. The downloaded JSONL contains **406 records**, not the separately advertised full collection. Repository revision: `c687381ed78d59de46eb9f4640dfb8e85c90a69a`; API last-modified timestamp: `2026-08-03T03:31:03.000Z`. Retrieval date: 2026-12-01. Raw API response, source README and JSONL are preserved in `data/raw/`; SHA-256 hashes are recorded in `dataset_statistics.json`.

The repository declares **CC BY 4.0** for the public sample. The original attribution, source and license links, and our modification notice are in `ATTRIBUTION.md`. This verifies the repository's license declaration, not the creator's ownership of every possible underlying expression. No paid/private collection or customer database was accessed. Official license terms: https://creativecommons.org/licenses/by/4.0/ ; source: https://huggingface.co/datasets/mangi-llm/kazakh-customer-support-qa .

The source card describes hand-curated, generic support QA and infers that answers are manually written/templated. It does not establish authenticated customer transcripts or fully document whether generative tools were used. Treat the original material as **curated public QA with incomplete creation provenance**, never genuine customer-support logs. Source answer accuracy, including financial/legal assertions, was not independently validated; retrieval relevance does not establish policy correctness.

## Raw schema and quality inspection

Every record has `id`, `lang`, `domain`, `subdomain`, `intent`, `question`, `answer`, and `slots`. An additional 222 rows have `type`, `question_variants`, and `tags`. There are 228 supplied question-variant strings; none is indexed or evaluated. Required fields have no null values or blank strings. Empty slot lists mean no slots, not missing data. All 406 IDs and intent values are distinct. Unicode NFC/casefold/whitespace normalization finds no duplicate original questions or answers. There are 37 distinct subdomain strings and 40 domain/subdomain combinations.

Raw domain counts: banking 141, telecom 75, service_center 58, sales 47, support 69, billing 16. A total of 112 records contain placeholder slots. Placeholders remain intact in the answer corpus; no organization-specific values were invented.

The exhaustive near-duplicate screen uses `difflib.SequenceMatcher` on normalized strings with thresholds 0.80 for questions and 0.85 for answers. It flags 18 question pairs and no answer pairs. These surface similarities include false semantic matches (e.g., different acronym-definition questions), so they do not become relevance judgments. `near_duplicates.csv` preserves the actual pairs. Manual pre-score inspection identifies plausible answer ambiguity for loan-prepayment penalties (42/229), transfer recall (192/234), and diagnostic costs (98/317). `relevance_review_candidates.csv` gives both texts with **PENDING** judgments. Some short source questions depend on unprovided context, such as decision time, refusal, or an unspecified prior problem.

## Pre-score exclusion and final sample

Source `kk-000146` is a greeting, whose entire question is repeated verbatim at the start of its paired answer. The user forbids verbatim evaluation questions inside indexed documents. Before any retrieval score was computed, the lead approved exclusion of this source group **and its answer document**. The raw record is retained. `excluded_sources.csv` records the reason. No answer was rewritten to satisfy the rule, and no exclusion was chosen using model results.

The final benchmark therefore contains **405 source groups**, **405 answer documents**, **2,025 queries**, and **2,025 positive qrels**. Final domain counts are banking 141, telecom 75, service_center 58, sales 47, support 68, billing 16. The exhaustive normalized question-in-any-answer substring scan returns zero matches after exclusion. The scan does not establish absence of semantic overlap or pretraining contamination.

## Corpus and relevance design

`corpus.jsonl` contains only `doc_id` and original answer `text`. No question, question variant, intent label, subdomain or domain is added to indexed text. Document IDs are the first 16 hexadecimal characters of the SHA-256 of normalized answer text, prefixed by `doc-`; collisions are absent in this corpus. Identical normalized answers would be deduplicated, but all retained answers are distinct. `source_documents.csv` retains source-to-document mappings separately.

`qrels.csv` gives each query exactly its source-paired answer with relevance 1. All other documents are **unjudged**, although ordinary single-positive metrics necessarily treat them as nonrelevant. These are source-pair labels, not exhaustive expert relevance judgments. Alternative useful answers can be penalized. For 311 of 405 source questions, at least one other document has greater word-token Jaccard overlap than the paired answer (`lexical_overlap.csv`). This is a descriptive lexical screen, not proof of true alternative relevance or leakage. Original QA co-curation, pretraining exposure and shared wording remain threats to validity.

## Query conditions and artificial provenance

All conditions contain the same 405 source IDs. `query_id` is `source_id__condition`, and all queries have `split=test`. There is no development partition, training or model tuning. Source grouping is retained for paired/grouped analysis.

| Condition | Construction | Changed vs. source | No-op |
|---|---|---:|---:|
| kk | Original public Kazakh question | 0 | 405 |
| ru | Agent-authored Russian translation | 405 | 0 |
| code_switched | Agent-authored controlled Kazakh/Russian mixture | 405 | 0 |
| letter_fold | Replace all listed Kazakh-specific letters | 383 | 22 |
| typo | One seeded adjacent-character transposition | 405 | 0 |

The 406 Russian and 406 mixed strings (including the excluded greeting) are frozen in `agent_variants.tsv`. They were directly authored by the dataset agent in this session, without a translation model, paid API or bilingual human translator. The replay script consumes the exact frozen strings; it does not regenerate them. Mixtures use lexical/clausal replacements, Russian stems with Kazakh suffixes, and 19 short terminology queries with an added Russian discourse request. They do not represent a natural code-switching distribution, and some forms may be linguistically unnatural. Both conditions are **provisional, unvalidated synthetic/translated material**. All query rows have `human_validated=false`; this flag does not imply the original source was human validated for this study. Numeric tokens were preserved across translations. Self-check details appear in `agents/dataset/linguistic_self_check.md`.

Letter mapping (also uppercase): ә→а, ғ→г, қ→к, ң→н, ө→о, ұ→у, ү→у, һ→х, і→и. No keyboard-frequency or natural-error distribution is claimed. Typos use seed `20261201`; an independent per-source seed is derived from the first eight SHA-256 bytes of `20261201:source_id`. One pair of different adjacent letters inside a Cyrillic word of at least four characters is transposed. Operation, position, before/after characters, no-op status and character-change fraction are saved in `perturbation_audit.csv`. Character-change fraction is `1 - SequenceMatcher.ratio`, not an edit-distance error rate. The intervention can accidentally change meaning; it requires human inspection.

## Human validation and intended use

`human_review_sample.csv` selects five source groups from each of six domains, deterministically, and includes all five conditions: 30 groups and 150 rows. Source question, answer, generated text, equivalence and naturalness fields are included. Reviewer identity/date and judgments remain blank or **PENDING**. The domain-balanced sample is deliberately not population-proportional. Human review of this sample, correction rules and expanded relevance judgments are required before strong linguistic or deployment claims.

This small benchmark supports controlled source-pair retrieval comparisons on one curated collection. It cannot establish production readiness, authentic bilingual conversation robustness, safety of financial/legal responses, exhaustive relevance, or generalization to Kazakh-speaking customers.

## Reproduction

Run `python src/prepare_dataset.py --download` to retrieve the exact public revision and rebuild. Omit `--download` for an offline replay using preserved raw data and frozen variants. Only Python standard-library modules are needed for preparation. `dataset_statistics.json`, logs under `agents/dataset/`, and the frozen protocol record the executed preparation and hashes.
