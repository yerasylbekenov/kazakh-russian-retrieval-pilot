# Revision 4: actual computational rechecks and Russian fusion subgroups

Date: 2026-12-02 (Asia/Qyzylorda). Independent statistician: actual Agent4 `/root/statistics`. **Decision: PASS for the computational rechecks.** These are newly executed automated calculations, not human/manual numerical validation. Human linguistic or relevance validation has not been performed.

## What was actually executed

Command from the repository root: `.venv/Scripts/python.exe src/statistical_revision4.py`. The run finished at 2026-12-02T05:48:38.763287+00:00 and took 2.155480 seconds. It reconstructed every primary and filtered ordering directly from the saved full score matrices with an explicit document-ID tie break and recalculated metrics from source-pair qrels. It did not import a production evaluator, rerun models, measure new latency, modify data or infer human approval. It produced 12,150 primary and 2,025 exploratory per-query rows and 35 condition summaries. Maximum discrepancy against saved, decimal-rounded per-query metrics was 4.58355575716e-13.

`FRESH_RECHECK_MANIFEST.json` records input hashes, executing script hash, timestamps and preservation checks. All 97 present required artifacts, including all 43 original primary artifacts, remained byte-identical. The unchanged preservation baseline lists 97 paths. Output files are confined to `analysis/revision4/`; the source and report scripts are separate.

## Table 3, Figure 2 and the domain-weighted value

Fresh Table 3 differences and 95% percentile intervals were recalculated from full scores using the original 5,000 paired-source bootstrap resamples and seed 20261201. Every difference and interval agrees with the original within numerical tolerance 1e-14. The v3 99,999-draw p estimates are referenced unchanged, not re-simulated in this revision.

| Condition | RRF minus E5 | Fresh 95% paired CI |
|---|---:|---:|
| Kazakh | +0.0239124045 | [-0.0089792524, +0.0556750441] |
| Russian | -0.2124759945 | [-0.2507734911, -0.1754675191] |
| Mixed | -0.0198344111 | [-0.0550556535, +0.0132515432] |
| Letter folding | -0.0295718205 | [-0.0633137615, +0.0024281060] |
| Typo | +0.0308739957 | [-0.0005967813, +0.0632489467] |

Figure 2's six effectiveness coordinates were recalculated by averaging the five freshly evaluated condition means with weight1/5 each. They agree with the existing figure within floating-point rounding. The recorded median and P95 latencies were independently re-aggregated from all 6,075 saved calls per method; these are checks of prior measurements, not new runtime benchmarks.

| Method | Fresh equal-condition MRR mean |
|---|---:|
| bm25 | 0.219765040172 |
| word_tfidf | 0.217566333529 |
| char_tfidf | 0.344969625710 |
| e5_small | 0.361339408191 |
| bge_m3 | 0.656357044876 |
| hybrid_rrf | 0.319920242994 |

The six original-Kazakh BGE-M3 domain means were recalculated from their query scores, then weighted by their actual domain counts. Both this weighted value and the direct 405-query mean equal **0.7022692533803645**, which rounds to0.7023. `bge_domain_weighted_fresh_recheck.csv` retains every unrounded domain value and contribution. This does not establish population representativeness.

## Russian empty versus positive lexical branches

| Subgroup | n | E5 MRR@10 | Filtered RRF MRR@10 | Difference | Wins / losses / ties |
|---|---:|---:|---:|---:|---:|
| Empty lexical branch | 269 | 0.3456585236 | 0.3456585236 | 0 | 0 / 0 / 269 |
| Positive lexical branch | 136 | 0.5476219655 | 0.4340657096 | -0.1135562558 | 8 / 43 / 85 |
| All Russian queries | 405 | 0.4134783461 | 0.3753458750 | -0.0381324711 | 8 / 43 / 354 |

Every empty-branch full ranking is exactly E5's. Consequently, the remaining overall Russian loss is numerically concentrated in the 136 positive-branch queries: (136/405)×(-0.113556255836)=-0.038132471095. This is an arithmetic decomposition of the frozen collection, not a causal population or support-traffic claim. Wins/losses/ties concern MRR@10; a tie does not necessarily mean identical full rankings when the lexical branch is positive. No subgroup p-test or new confirmatory family was introduced.

The complete 136-row inventory is `russian_positive136_querywise.csv`; it includes query text, intended/E5/BM25/filtered top document texts, exact matched tokens and full intended-answer ranks. All 405 Russian BM25 score vectors were also rebuilt with an independent direct term-frequency formula. Maximum score discrepancy was 0.0; the match inventory therefore corresponds to the actual tokenization/scoring.

## What the exact matches show

Mechanical form screening found shared Cyrillic matched forms in111 positive queries, Latin-letter forms in31, and Latin-alphanumeric `p2p` in1; these query counts overlap. Combining Latin letters/alphanumeric forms gives32 queries, with7 also containing Cyrillic matches. No pure numeral token matched in this positive-query inventory. `matched_token_form_summary.csv` and `query_form_category_counts.csv` preserve counts and complete token lists. Cyrillic script alone does not establish borrowing: forms such as `карта`, `интернет` and `код` coexist with the cross-language homograph `не`. These are exact surface matches under lowercase, length>=2 tokenization without stemming, not human linguistic classifications.

The following two cases were selected reproducibly as the largest observed MRR loss within each of the Latin-only and Cyrillic-only match-form groups, breaking ties by query ID. They are intentionally illustrative failure cases, not representative samples; all gains and ties remain in the inventory.

1. **Latin abbreviation: `kk-000275__ru`.** Query: «Если я возьму SIM-карту ребёнку, могу ли ограничить его расходы?». Its only exact corpus token is `sim`, found in7 answer documents. The intended answer (`doc-46d8faca9c141feb`) contains no exact query token. BM25's top answer (`doc-c53e2e520f5c38f0`) and filtered RRF's top answer (`doc-abfb687858fcee78`) both contain `SIM`. The intended-answer rank moves from E5 rank1 to filtered rank8, changing MRR from1 to0.125. This demonstrates how a retained abbreviation match can redirect this particular ranking without implying that the retrieved answers have been human-judged useless.

2. **Shared Cyrillic form: `kk-000216__ru`.** Query: «Есть ли карта для моего ребёнка?». Its only exact corpus token is `карта`, found in17 answer documents. The intended answer (`doc-6deda81aa2e13ef3`) contains the inflected surface forms `картасы` and `картада`, with no exact token `карта`. BM25's top document (`doc-852e36348f1cf313`) and filtered RRF's top document (`doc-ec7f5651eb09c663`) contain the exact base form. The intended-answer rank moves from1 to18, changing truncated MRR from1 to0. The observation is compatible with exact-form/morphological mismatch in this tokenizer; it does not independently establish a linguistic borrowing analysis or a general causal explanation.

Full texts and the deterministic selection rule are saved in `two_illustrative_token_examples.csv` and `.json`. Their UTF-8 query text was round-tripped against the unchanged source query file. Cyrillic preview text in the first redirected console log was garbled by Windows stdout decoding; the explicitly UTF-8 CSV/JSON artifacts were unaffected and were read successfully through PowerShell. This presentation issue is not an experiment or data failure.

## Limits and final status

This revision verifies actual calculations and documents a posthoc descriptive subgroup result. It does not turn automated checks into human/manual review, validate translations, expand relevance labels, certify code/reference correctness in every respect, or justify deployment traffic claims. All original and v3 numerical evidence remains available. No unresolved computational discrepancy was found; human linguistic/relevance review and final author responsibility remain outstanding.
