# Author-requested revision 3: prospective analysis plan

Recorded 2026-12-01 before execution of the new filtered-fusion experiment.

This is an explicitly post-hoc exploratory extension requested after the primary results were reviewed. The original frozen protocol, data, six primary model outputs, 9,999-draw tests and accepted v2 remain unchanged and preserved. None of the new comparisons is represented as preregistered.

1. Reuse the exact saved BM25 and E5 full score matrices, validating query/document identities and hashes. In a new equal-weight RRF variant, retain only BM25 scores strictly greater than zero in its lexical list. Preserve positive-score ordering, dense full rankings, k=60 and deterministic document-ID tie breaking. Empty lexical lists contribute zero, so their fused ranking must equal E5. No threshold/weight/model selection using outcomes.
2. Save all five conditions and all six effectiveness metrics, new full scores/rankings/per-query results and execution provenance in separate paths. This cached-score effectiveness experiment does not measure new end-to-end inference latency.
3. Independently recompute new results. Source-level paired bootstrap intervals for filtered minus original RRF and filtered minus E5 are descriptive exploratory contrasts, not part of the original 15-test family.
4. Refine the original 15-comparison Monte Carlo family to 99,999 draws under a separately fixed seed documented by the statistician. Preserve old estimates and bootstrap intervals. Report add-one estimates, attainable resolution and Monte Carlo uncertainty; do not convert a simulation floor into an unsupported bound on a population p-value.
5. Replace categorical connecting lines in Figure 1 with points and intervals. Keep the primary coordinates, uncertainty values and six methods; use consistent labels. Preserve original figures and document revised file hashes.
6. Rewrite the manuscript as author-facing scientific prose, without internal workspace paths or instructions to human authors. Remove unprovided author/declaration placeholders from the manuscript; retain required missing information in a separate checklist. No name, UDC, funding, conflict declaration or human validation may be invented.
7. Human linguistic validation is explicitly NOT performed, as confirmed by the user in this revision. The user's reported numerical cross-check covers Table 3 differences, Figure 2 means and domain-weighted BGE-M3 MRR only. It does not validate translations, relevance or every numerical claim.
8. Prepare human review forms for all 810 translated/mixed queries, and a new explicitly labeled 150-row language-only sample. These forms do not modify benchmark data or count as completed review.
9. Verify requested journal references and DOI identities against primary evidence; append the naturalistic code-switching study if relevant. Add the unchanged S1 metric table as an article appendix and one actual five-condition query group selected without reference to method performance.
10. Prepare a clean public code/data release excluding credentials, local environments, model weights, internal conversations and unrelated source full texts. Publish only through available authorized accounts and real metadata. Never invent a repository URL, Zenodo record or DOI.

Human author details, declarations, linguistic/relevance review and publication metadata remain outstanding until actually supplied. Journal submission and payment remain prohibited.
