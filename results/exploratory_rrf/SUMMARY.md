# Author-requested posthoc exploratory RRF ablation

This single ablation was requested after inspecting the primary results. It is exploratory, uses all five frozen conditions and keeps equal weights/k=60. No primary data, protocol, code, settings or results were replaced. It reuses validated cached scores; no model inference or query-latency benchmark was performed. Human linguistic validation remains unperformed.

## Effectiveness across all conditions

| Condition | Original full-rank RRF MRR@10 | Positive-only lexical RRF MRR@10 | E5 MRR@10 | Difference vs original RRF |
| --- | ---: | ---: | ---: | ---: |
| code_switched | 0.319517 | 0.318535 | 0.339351 | -0.000982 |
| kk | 0.435630 | 0.435111 | 0.411718 | -0.000519 |
| letter_fold | 0.258568 | 0.270418 | 0.288140 | +0.011850 |
| ru | 0.201002 | 0.375346 | 0.413478 | +0.174344 |
| typo | 0.384883 | 0.384112 | 0.354009 | -0.000771 |

Across all 2025 queries (equal condition sizes;405 source groups), mean MRR@10 is 0.356704 for the ablation, 0.319920 for original RRF and 0.361339 for E5. All six effectiveness metrics and query-level improvements/ties/harms are in the CSVs. No statistical-significance or population-level causal claim is made here.

## Empty branches and score ties

Exactly 269 of405 Russian queries have no positive BM25 score. The ablation preserves the full E5 ranking exactly for all 269, and for every empty lexical branch across all conditions. `query_diagnostics.csv` verifies all405 ranks, not only top10; `branch_and_tie_summary.csv` reports positive-branch sizes and tied-score document counts for every condition. Original full-rank RRF scores were exactly reconstructed from the same caches before comparison. The mechanistic effect applies to this declared rank-fusion rule and frozen pilot data; it does not establish effectiveness for all customer-support traffic.

## Reproducibility and boundaries

`config.json` records the posthoc status, date, unchanged input hashes and source hashes. `validation.json` reports executed meaningful tests, empty-branch identity and unchanged primary snapshots. `raw/scores.npz` and `raw/rankings.csv` contain actual calculated outputs. `metrics.csv` has five condition rows and six effectiveness metrics; comparisons and all2025 query-level values are retained. Independent auditing/statistical interpretation remains the statistician's task.
