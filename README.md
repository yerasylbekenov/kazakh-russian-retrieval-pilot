# Kazakh–Russian intended-answer retrieval pilot

Code, public data, frozen AI-assisted query variants and measured results for a
controlled customer-support answer-retrieval pilot. The public source has 406 QA
pairs; one literal-overlap greeting was excluded before scoring, leaving 405
answer documents and 2,025 queries across five matched conditions.

## Scope and provenance

Russian translations and controlled mixed queries have NOT received human
linguistic validation. The source is curated QA, not authenticated conversations.
Each query has one intended answer from its source record; relevance judgments
are incomplete. No production usefulness or safety is established.

Dataset attribution: Mäñgi ÜTM / mangi-llm, CC BY 4.0, revision
`c687381ed78d59de46eb9f4640dfb8e85c90a69a`.
Source: https://huggingface.co/datasets/mangi-llm/kazakh-customer-support-qa .
See data/ATTRIBUTION.md and data/DATA_CARD.md for modifications and provenance.

## Reproduction

Use Python 3.12. The exact observed Windows/CUDA dependency closure is in
`results/execution_logs/requirements_actual_complete.txt`. Install it into a
virtual environment. Keep an untouched copy of this release for the archived
evidence checks. There are two separate workflows.

### Audit the archived experiment

On a checkout containing the original published data, scores, timings and
metadata, first verify the retained data, then recompute the post-hoc analyses
from the archived score matrices:

```text
python run_all.py --stage verify
python src/run_exploratory_rrf.py
python src/statistical_revision3.py --stage pvalues
python src/statistical_revision3.py --stage ablation
python src/statistical_revision3.py --stage figures
```

The revision3 stages enforce all 43 original primary byte identities. They do
not rerun inference or latency measurements. Recomputed execution manifests and
figure export metadata may contain new timestamps; the frozen primary evidence
must remain unchanged. Check the public SHA256 manifest before modifying files.

### Run a fresh benchmark

Use a separate copy of the checkout, then run:

```text
python run_all.py
```

This reruns primary retrieval, timings and the original analysis. Fresh timings
and execution metadata are new observations and will not match the archived
byte hashes. Do not subsequently run the original-byte-guarded revision3 stages
on these new primary outputs or replace their preservation manifest to make the
guard pass. The archived-result workflow above reproduces the reported post-hoc
analyses; a new benchmark requires separately versioned inputs and analysis.

Use `python run_all.py --help` for stage selection. Public model weights are
downloaded at pinned revisions and verified against upstream hashes; they and
the virtual environment are excluded here. Primary warm latency measurements
used an i5-12450H, 16 GB RAM and RTX 4050 Laptop GPU with 6 GiB VRAM. No paid inference
API is needed. CPU operation changes runtime and was not the measured dense
device. The cached-score exploratory fusion has no new latency measurement.

## Results

Six fixed primary methods: BM25, word TF-IDF, character TF-IDF, multilingual
E5-small, BGE-M3 dense, and equal-weight full-list RRF(BM25,E5,k60).
Primary results/metrics.csv contains all 30 method-condition rows. Raw ranks,
full scores and individual timing calls are in results/raw/.

An explicitly post-hoc ablation in results/exploratory_rrf/ excludes zero-score
BM25 documents from the lexical fusion list. Russian MRR@10 changes from
0.201002 to 0.375346, below E5's 0.413478; all conditions and unfavorable outcomes
are retained. The original evidence has not been replaced. analysis/revision3/
contains independent reconstruction, descriptive paired intervals, refined
99,999-draw estimates for the original 15-test family and revised figures.

## Licensing and publication status

Original public data and their attributed modifications retain CC BY 4.0.
Project code is licensed under MIT (see LICENSE), as selected by the contributor.
The dataset and derived query/result data remain under CC BY 4.0 with attribution.
Model licenses
are declared MIT by their respective repositories; weights are not bundled.
This is a research-artifact release, not journal acceptance or human linguistic
validation. Real author/declaration metadata and a Zenodo deposit remain separate.


## Revision4 verification evidence

The retained primary data/results are unchanged. New analysis/revision4/
recomputes all primary effectiveness values, Table 3 differences/intervals,
Figure 2 means and domain-weighted BGE MRR from saved scores and qrels. The
Russian filtered-fusion deficit is decomposed into 269 empty and 136 nonempty
lexical branches, with exact matched-token examples. These are exploratory
computational checks, not human/manual validation.

All six retrievers were also rerun with fresh document indexing and one pass
over every query. All 4,920,750 scores and all top10 rankings matched the original
run exactly. results/revision4/inference_replay/ retains the fresh evidence;
its one-pass timings are verification-only and do not replace the reported
three-pass timings. The original 43 primary byte identities remain required.

On an unchanged archived checkout, recompute the subgroup analysis using:

```text
python src/statistical_revision4.py --public-audit
python agents/statistics/revision4/write_report.py
```

The public audit flag permits only the omitted private article_v3.md to be
absent; it does not bypass primary-data/result or other saved-artifact guards.
The public release excludes the unpublished manuscript and private review
conversations. A fresh inference replay belongs in a separate copy, using:

```text
python src/run_experiments.py --config agents/lead/revision4/replay_config.yaml --timing-context revision4_verification_only
python agents/lead/revision4/verify_inference_replay.py
```

See data/revision4/ for the 810-row AI linguistic self-review, proposed changes
and uncertainty. The reviewer is an AI that also drafted the original variants;
it is not independent human validation. No proposed language correction was
silently applied to the frozen benchmark. research/revision4/ records fresh
attempts to open all 23 references, publisher access restrictions and the literal
printed KazSwitch author name. Full reading of every paper is not asserted.

Code remains MIT and attributed research data remain CC BY 4.0. No Zenodo
deposit, project DOI, human linguistic validation or journal submission is
asserted by this release.


## Revision5 sensitivity diagnostics and figures

The original query strings, 405-answer corpus and all 43 primary artifacts remain
unchanged. analysis/revision5/ records two fixed posthoc diagnostics from the
frozen AI self-screen: exclude 127 flagged variants, then exclude all 250 flagged
or uncertain variants. Query exclusions are paired identically across methods
within each condition; answer documents are never removed. Russian/mixed
retained counts are 390/293 and 377/183 respectively; the other three conditions
retain 405 queries each. These exclusions do not correct the inputs or establish
human linguistic validation. All conditions and unfavorable outcomes are saved.

Reproduction uses the unchanged archived results and the new script:

```text
python src/statistical_revision5.py
```

See the script's --help and analysis/revision5/ execution records for optional
stage controls. This is a score/qrel analysis and plot regeneration, not fresh
model inference or latency measurement. Revised primary figures retain every
original point/interval, use consistent Full-rank BM25 + E5 RRF labels, and label
the measured batch size 1. Prior figures are preserved. Updated source audit and
bibliography display choices are recorded under research/revision5/.

Code MIT; attributed data CC BY 4.0. The unpublished manuscript, personal author
metadata, model weights, environments and internal conversations are excluded.
No human validation, journal submission or Zenodo DOI is asserted.
