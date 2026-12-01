# Author-requested posthoc revision: frozen analysis plan

Date: 2026-12-01 (Asia/Qyzylorda). Actual independent auditor: Agent 4, `/root/statistics`. This plan is written before new revision calculations. It is a posthoc revision, not a retroactive preregistration.

## Preservation and scope

Preserve all six primary result sets, original metrics, original 15-test table, original bootstrap intervals and accepted v2 figures byte-for-byte. Save a baseline SHA-256 inventory in this directory before calculations and compare it after execution. The data, source-pair qrels, model settings and primary latency measurements remain fixed. No new inference or latency benchmark is planned. Human linguistic/relevance validation remains incomplete.

## Exploratory zero-score fusion ablation

The retrieval engineer will supply a separate cached-score RRF ablation. Keep BM25 scores strictly greater than zero, retain their existing positive ranks, and omit contributions from all zero-score documents. Keep E5's full 405-document ranking, equal component weights and k=60. Do not choose a threshold or fusion parameter using the new results. A query with no positive BM25 score must reduce exactly to E5's ordering. This branch was selected after primary results and cannot be called a held-out improvement.

Independently reconstruct every fused score, full ordering, top10 row and six effectiveness metrics from the original BM25/E5 score matrices; compare with the engineer's new files. Explicitly verify the 269 Russian queries with an empty lexical branch and all other empty-branch queries. Preserve the original six methods and report the ablation separately without a fabricated latency coordinate.

Calculate 5,000 paired source-question bootstrap resamples with seed 20261204 for filtered RRF minus original RRF and filtered RRF minus E5 within each of five conditions (10 descriptive contrasts). Resample the same 405 source groups for paired differences. Save pointwise 95% percentile intervals, wins/losses/ties and actual sample sizes. No new p-value family or confirmatory significance claim is introduced. Original bootstrap files will not be overwritten or recalculated.

## Monte Carlo resolution revision of the declared 15-test family

Recalculate the same 15 primary MRR contrasts with 99,999 independent random sign draws per contrast, seed 20261203, retaining all 405 paired source differences and the original two-sided statistic abs(mean difference). Use p_MC=(b+1)/(B+1), where b is the number of simulated statistics at least as extreme as observed (numerical comparison tolerance 1e-15), B=99,999. Apply Holm to the complete 15-test family. Preserve original 9,999-draw estimates alongside the revised values. No contrast is dropped or added according to results.

The revised raw attainable minimum is 1e-5. A zero exceedance count is a Monte Carlo resolution limit, not proof that the exact conditional randomization p equals that minimum or that a population p is bounded by it. Report b, B, estimated raw p and estimated Holm-adjusted p. Report a 95% exact Clopper-Pearson binomial interval for the conditional Monte Carlo tail probability q, as simulation uncertainty only; this interval is not an effect interval or a human/population-validity guarantee. Do not mechanically rewrite p=.0015 as p<=.0015. Holm-transformed binomial bounds will not be presented as exact confidence intervals for adjusted p.

Inference still assumes paired-label exchangeability under the null and independent source groups. Shared-template dependence and unvalidated artificial language conditions remain unresolved. The additional simulation reduces numerical granularity, not these construct limitations.

Primary methodological evidence: [Phipson and Smyth, 2010](https://www.degruyterbrill.com/document/doi/10.2202/1544-6115.1585/html), DOI 10.2202/1544-6115.1585; [SciPy permutation-test documentation](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.permutation_test.html); [SciPy exact binomial proportion interval](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats._result_classes.BinomTestResult.proportion_ci.html). Source snapshots will be retained separately.

## Revised figures and final audit

Save all revised figures only under `analysis/revision3/figures/`. Figure 1 uses point estimates and intervals without connecting lines. Use condition labels Kazakh, Russian, Mixed, Letter folding and Typo. A single shared language-validation footnote in the manuscript is sufficient; do not repeat warning asterisks throughout the figures. Figure 2 retains exactly the six original latency/effectiveness coordinates; never assign latency to the cached-score ablation. Check every revised figure visually and save actual hashes. New numerical evidence and claims must be independently audited before the manuscript revision is accepted.
