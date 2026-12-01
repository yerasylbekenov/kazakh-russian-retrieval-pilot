# Pre-evaluation protocol amendment 2

2026-12-01, before any retrieval scoring. Original protocol and prior amendment are retained.

Agent2's literal contamination scan found source `kk-000146` (a greeting) reproduced verbatim at the beginning of its associated answer. The user explicitly forbids evaluation questions verbatim inside indexed documents. Exclude this source group, all five of its queries, and its answer document. Do not edit the source text to conceal overlap. Preserve all406 raw records and record the single exclusion in `data/processed/excluded_sources.csv`.

The final fixed evaluation set is405 source questions,405 answer documents and2025 query variants, contingent on the completed schema/integrity check. All remaining groups are retained regardless of ambiguity or method performance. No scores have been inspected. Statistics use the actual post-exclusion group count and domain distribution; pre-exclusion diagnostics must be labeled as such. Recompute hashes and literal-contamination checks before evaluation.

Decision: mandatory leakage-prevention exclusion approved. All other fixed methods, hyperparameters, metrics, statistical contrasts and human-validation limitations are unchanged.
