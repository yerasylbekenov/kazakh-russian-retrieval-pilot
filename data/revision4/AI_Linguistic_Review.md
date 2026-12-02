# Revision 4: AI linguistic self-review of frozen query variants

**Coverage: COMPLETE AI SCREEN, 810 of 810 rows. Human validation: NOT PERFORMED.**

This report records a machine-only linguistic self-review of the 405 Russian and 405 controlled mixed-language queries. Dataset Agent 2, which also authored the original variants, read the source Kazakh and both variants in six readable batches and wrote an explicit annotation for each source/condition. This is **not an independent reviewer**, a human translator, a native-speaker panel, or a reliability study. No human name, qualification, signature or review date is claimed. The artifact generation timestamp is an actual software timestamp, not evidence of human participation.

## Evidence and method

`ai_linguistic_review.csv` contains the exact original Kazakh question, exact reviewed variant, separate meaning, grammar and naturalness assessments, row-specific AI comment, optional proposed correction, AI reviewer type, and unperformed-human-validation flag. The text snapshots and explicit annotations are retained under `agents/dataset/revision4/`. `batch_coverage.csv` and `batches.json` cover five batches of 70 groups and a final batch of 55 groups: 405 groups and 810 variant rows. Excluded greeting `kk-000146` was not reviewed as an evaluated query.

The review considered action, actor/recipient, negation, modality, technical qualifiers, possession, numerical values and conversational intent. Grammar and naturalness were assessed separately from semantic intent. Context-dependent originals were marked separately rather than assuming every uncertainty was introduced by translation. Source answers were consulted for cases 154, 171, 182, 188, 190, 202, 211, 395 and 401; the exact consulted answer texts are saved in the audit folder. Answer consultation assists interpretation but cannot establish independently adjudicated relevance or factual correctness.

The assembly script does not classify text. It expands the explicit row annotations into the final CSV and checks coverage. The conversational AI agent produced the qualitative assessments after reading the text; the scripts called no additional translation or language-model API. No language detector, mechanical script score or blanket default PASS generated the ratings. Some machine judgments, especially about bilingual colloquial morphology, may themselves be wrong. A form flagged as awkward under a standard-language reading can still occur naturally in bilingual speech; conversely, an interpretable form may be unnatural. These are reasons for review, not demonstrated population-level error rates.

## Machine assessment counts

The combined row statuses are **560 AI_no_clear_issue**, **123 AI_uncertain**, and **127 AI_flag_for_human_review**. These counts describe the AI's annotations, not verified translation accuracy. A no-clear-issue label never means human approved, semantically proven equivalent, or ready for submission.

| Meaning assessment | Russian (405) | Mixed (405) |
|---|---:|---:|
| Intent preserved in AI assessment | 388 | 380 |
| Source context ambiguous | 11 | 12 |
| Meaning uncertain | 2 | 0 |
| Minor meaning shift | 4 | 13 |

| Form/naturalness assessment | Russian | Mixed |
|---|---:|---:|
| Ordinary Russian | 392 | — |
| Plausible controlled mixture | — | 201 |
| Mixed naturalness uncertain | — | 99 |
| Clear grammatical concern in AI assessment | — | 47 |
| Awkward formulation / minor form concern | 13 | 38 |
| Discourse-only Russian insertion | — | 20 |

The 20 discourse-only cases include the 19 previously documented `подскажите` insertions **and `kk-000322` with `объясните`**. Thus, 19 counts only that specific polite phrase, not all discourse-only switching. This is a refinement of the descriptive audit, not a changed query intervention.

There are 107 optional AI rewrite suggestions. They have **not** been applied, validated, re-indexed or evaluated. Suggestions are candidates for a bilingual human editor and can themselves require correction. Where a dependable mixed-language rewrite was not available, the suggestion field remains empty. Adoption would require a documented new data revision and new affected experiments; this review does not authorize substitution into the existing scores.

## Important concrete findings

- **Russian `kk-000154` — callback direction uncertain.** Original: `Маған кері қоңырау шалуға бола ма?` Reviewed: `Можно мне перезвонить?` The Russian can mean that the customer asks permission to call back. The source dative and paired answer, which asks the customer to leave a number and time, support a request for the service to call the customer. Candidate: `Можете мне перезвонить?` This is a material potential actor/recipient error; its effect on retrieval was not measured.
- **Russian `kk-000171` — narrowed approval object.** `Можете обещать, что мне одобрят заявку?` adds an application, while the original approval question and paired answer are generic. The addition is a minor scope shift; it should not be silently treated as equivalent.
- **Mixed `kk-000050` — technical qualifier omitted.** `Годовая эффективная ставка деген не?` omits the explicit remuneration qualifier of the source annual effective remuneration rate. The fuller term is proposed for human review.
- **Russian `kk-000401` — display versus issue ambiguity.** The source verb can be read as showing a bill/account in another currency; `выставить счёт` selects invoicing. The source answer discusses contractual calculation currency, which does not resolve all readings. The mixed variant retains much of the source ambiguity. No definitive mistranslation label is asserted.
- **Both variants `kk-000395` — device/program specificity.** The source refers to a screen-reading device, while variants specify software. This likely targets the same accessibility function, but a hardware-only reading would be narrower/different. The source answer refers broadly to screen-reading technologies. Human terminology judgment is required.
- **Mixed grammar examples.** `kk-000261` combines Russian finite `оценивает` with Kazakh `ете ме`; `kk-000302` combines finite `сломался` with Kazakh conditional `болса`; `kk-000355` uses `назначить етіледі`. These artificial constructions retain an interpretable intention but are flagged as grammatical concerns. Numerous Russian stems with Kazakh suffixes are instead marked uncertain because actual bilingual acceptability cannot be established from this self-review.
- **Source ambiguity examples.** Questions 40/41 lack a decision/refusal antecedent; 161 refers to an unspecified previous problem; 211 has an unclear fee basis. These are retained source limitations, not automatically translation errors. Missing possessive qualifiers and small scope changes are identified separately in the row comments.

## Limits and publication use

This screen is useful for locating specific suspected defects. It does not provide inter-annotator agreement, calibrated quality scores, native-speaker judgments, authentic code-switching validation, independently adjudicated semantic equivalence, or approval of the source answers' legal/financial correctness. Self-review by the generating agent creates confirmation bias. No result establishes that linguistic problems caused, or did not cause, any observed model difference.

The cross-language and mixed-language comparisons must remain **provisional controlled pilot results**. The strong natural-code-switching or fully equivalent-translation interpretation is unsupported. The original benchmark strings and scores remain frozen; the presence of detected issues must be disclosed, with exact rows available for human adjudication. Human review remains outstanding, and the AI screen cannot justify a claim of human linguistic validation or automatic submission readiness.

## Input integrity

Frozen `data/queries.csv` SHA-256 before and after this review:

`6062da77e9421bc13ca7970f13f6ca49a13bbe06f3f64141dba408e5baae4dde`

Only `data/revision4/` and `agents/dataset/revision4/` were written for this task. No experiment was run, no frozen query string was replaced, and no human review form was completed.
