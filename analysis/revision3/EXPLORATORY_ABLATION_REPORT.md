# Independent posthoc filtered-RRF audit and descriptive analysis

Decision: **PASS for computational correctness**, with posthoc/pilot limitations. The new branch is a single author-requested ablation after the original results, not an independently selected or held-out winner. It uses the same 405 answer documents, 405 source groups and 2,025 queries. Data and the original six-system evidence remain unchanged.

I independently rebuilt every one of the 820,125 fused scores from original cached BM25/E5 arrays, every full ordering and all 20,250 top10 rows. Full-score maximum discrepancy is 0; all six per-query/condition metrics match within saved decimal precision (maximum per-query rounding discrepancy 4.5835558e-13). No production evaluation function is imported. Detailed checks are in `ablation_verification.json`; independent rankings/metrics/branch diagnostics are retained alongside it.

| Condition | Original RRF | Filtered RRF | E5 | Filtered-original (95% CI) | Filtered-E5 (95% CI) |
|---|---:|---:|---:|---:|---:|
| Kazakh | 0.4356 | 0.4351 | 0.4117 | -0.0005 [-0.0057, +0.0058] | +0.0234 [-0.0084, +0.0554] |
| Russian | 0.2010 | 0.3753 | 0.4135 | +0.1743 [+0.1409, +0.2095] | -0.0381 [-0.0567, -0.0208] |
| Mixed | 0.3195 | 0.3185 | 0.3394 | -0.0010 [-0.0096, +0.0071] | -0.0208 [-0.0542, +0.0122] |
| Letter folding | 0.2586 | 0.2704 | 0.2881 | +0.0118 [-0.0012, +0.0263] | -0.0177 [-0.0498, +0.0137] |
| Typo | 0.3849 | 0.3841 | 0.3540 | -0.0008 [-0.0061, +0.0042] | +0.0301 [-0.0009, +0.0622] |

All intervals above are pointwise, unadjusted 95% paired source-question percentile intervals, using 5,000 resamples and seed 20261204. The ten descriptive contrasts are outside the original 15-test family, with no added p-tests. Wins/losses/ties and all six effectiveness metrics are retained; unfavorable outcomes are included. The same source indices are used across paired methods and conditions.

There are exactly 269 Russian queries with no positive BM25 score, and all 269 reproduce E5's entire 405-document ranking exactly under the filtered rule. Across conditions all 353 empty lexical branches do so. This follows directly from the declared omission of zero-score lexical contributions: with no lexical contribution the reciprocal dense-rank score is monotone in E5 rank. It does not imply that filtering always improves fusion when positive lexical evidence exists.

For Russian queries the filtered-minus-original MRR difference is +0.1743435234, interval [+0.1409473594, +0.2095368166]. Filtered-minus-E5 is -0.0381324711, interval [-0.0567187439, -0.0207572751]. Thus the intervention recovers some of the original Russian deficit within this frozen pilot, while the filtered method's overall Russian estimate still falls below E5. No universal or population-level causal benefit is established.

No model inference, query latency, throughput, energy or loading benchmark was performed for this ablation. It must not appear as a seventh point in the effectiveness-latency plot or inherit E5/original-RRF latency. Human linguistic/relevance validation remains incomplete; the query and relevance limitations of the original intended-answer pilot continue to apply. The original negative full-rank RRF result and original protocol are retained, not retroactively replaced.
