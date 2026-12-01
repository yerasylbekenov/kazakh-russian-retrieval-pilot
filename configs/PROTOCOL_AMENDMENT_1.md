# Pre-evaluation protocol amendment 1

2026-12-01, before any retrieval scoring. Original `RESEARCH_PROTOCOL.md` and its hash are retained unchanged.

Agent2 has authored and frozen Russian translations and controlled Kazakh–Russian mixtures in `data/processed/agent_variants.tsv`. The code-switch condition is **agent-authored controlled mixing**, not an automatically applied bilingual dictionary. It includes lexical/clausal substitutions, Russian stems with Kazakh endings, and 19 short terminology questions with a Russian discourse insertion. These are heterogeneous artificial mixtures and do not establish authentic code-switching prevalence, naturalness, or semantic equivalence. All406 Russian and all406 mixed queries differ from source; numerical token preservation is mechanically checked. Human linguistic validation remains outstanding. No retrieved rankings or scores informed generation.

Dataset preparation deterministically replays frozen authored text; it does not recreate the authoring process. Record the text's hash and individual provenance. Research descriptions must follow the actual process. This amendment replaces the dictionary-generation wording of protocol v1 only; methods, evaluation set, hyperparameters, metrics and planned statistics are unchanged.

Decision: accept these conditions as explicitly provisional artificial stress tests. Any semantic defects identified by human review require a versioned dataset correction and rerun; do not silently repair after seeing results. Report the discourse-only subset and no-op rates transparently.
