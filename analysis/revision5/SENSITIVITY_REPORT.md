# Revision 5: AI-screen sensitivity and figure audit

**Computational decision: PASS.** These are posthoc diagnostic exclusions using a non-independent AI self-screen, not corrected data, verified translation quality, human validation or a new confirmatory test family. Command: `python src/statistical_revision5.py` from the repository root. No private manuscript is required. The frozen plan is `research/revision5/CHANGE_PROTOCOL.md`, SHA256 0132fa92dc37a0647c04c3e3991d9377f5099372e955a97f42e064383ed93b10.

The 810-row screen has Russian377 no-clear/13 uncertain/15 flagged and Mixed183 no-clear/110 uncertain/112 flagged. Excluding only127 flagged variants retains390 Russian and293 Mixed queries; excluding those plus123 uncertain variants retains377 and183. Original Kazakh, Letter folding and Typo retain405 queries each. All seven methods use exactly the same included query IDs within each condition and the same405-answer corpus. Related method measurements are paired by source question. No answer, other condition or additional source group was removed. All source strings and proposed corrections remain unchanged.

I independently reconstructed14,175 query-model rows and141,750 top10 rows from the original full scores/qrels; the105 aggregate rows contain all six metrics for seven methods, five conditions and three sets including the full baseline. Full-set metrics reproduce saved outputs within 4.954e-13 decimal-rounding error. Included/excluded IDs, domain composition, complete rankings, all method ranks and inputs' hashes are retained. No inference, latency benchmark, p-test or new bootstrap was run.

| Subset | RU / Mixed retained | RU full RRF − E5 | RU positive RRF − E5 | Mixed full RRF − E5 | Mixed positive RRF − E5 |
|---|---:|---:|---:|---:|---:|
| full | 405 / 405 | -0.212476 | -0.038132 | -0.019834 | -0.020816 |
| exclude_flagged | 390 / 293 | -0.214886 | -0.037676 | -0.038637 | -0.038159 |
| exclude_flagged_uncertain | 377 / 183 | -0.219997 | -0.038975 | -0.035140 | -0.034441 |

BGE-M3 retains the highest MRR point estimate in every condition under both fixed exclusions (and the full baseline). The Russian deficits of both fusion rules relative to E5 remain negative. Mixed fusion deficits also remain negative and have larger magnitude than in the full set. This does not mean all method orderings or point changes are invariant. All strict pairwise MRR order reversals are:

- exclude_flagged, Mixed: bm25 minus word_tfidf changes from +0.003724280 to -0.001967875.
- exclude_flagged, Mixed: hybrid_rrf minus hybrid_rrf_positive_only_exploratory changes from +0.000981775 to -0.000478087.
- exclude_flagged_uncertain, Mixed: bm25 minus word_tfidf changes from +0.003724280 to -0.009231069.
- exclude_flagged_uncertain, Mixed: hybrid_rrf minus hybrid_rrf_positive_only_exploratory changes from +0.000981775 to -0.000698239.

In particular, the positive-only-minus-full-RRF Mixed difference reverses from negative in the full set to a small positive value after either exclusion, and word TF-IDF overtakes BM25 in the retained Mixed subsets. These are descriptive outcomes with no significance claim. Diagnostic filtering changes sample composition and does not establish that the retained material is linguistically correct or representative of customer traffic. The source-pair relevance and synthetic-language limitations remain.

The two primary figures are recreated only in `analysis/revision5/figures/`. All primary coordinates and intervals remain unchanged. Both use Full-rank BM25 + E5 RRF, source group terminology, and Figure1 has points/intervals without connecting lines. Figure2 uses the requested batch size1 axis label; the full long RRF annotation and every other method annotation lie within the canvas. Only six measured primary systems appear; no ablation timing was invented. Exact coordinate files, annotation bounds and hashes are in `FIGURE_COORDINATE_AUDIT.json`. Visual inspection is recorded separately after actually opening both images.

All43 original primary artifacts and 122 protected scientific inputs/earlier outputs remain byte-identical, including prior figures and revision3/revision4 outputs. The protocol and AI screen are unchanged. Stage source snapshots and numerical/plot manifests distinguish the actual executing code hashes. No computational discrepancy was found; the result supports only the stated bounded pilot and diagnostic sensitivity interpretation.
