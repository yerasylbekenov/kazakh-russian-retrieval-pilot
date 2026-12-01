# Recorded model-loading sequence and cache caveat

## Recorded setup measurements

| Ordered dense setup | Checkpoint | Model loading(s) | Fresh document index(s) | Reused document embeddings |
| --- | --- | ---: | ---: | --- |
| e5_small | intfloat/multilingual-e5-small | 12.215430 | 1.896840 | False |
| bge_m3 | BAAI/bge-m3 | 9.461599 | 3.925456 | False |
| hybrid_rrf | intfloat/multilingual-e5-small | 5.049522 | 1.973788 | False |

These values are generated from the original final raw metadata. The execution log orders E5 first, BGE-M3 second, and the original RRF setup third; RRF constructs a new E5 model instance rather than retaining the previous object. Local weights/tokenizers had already been downloaded. Loading measures tokenizer/checkpoint initialization and device transfer, excludes network downloads, and precedes the separately measured fresh answer-index build.

## Required interpretation for the manuscript setup table

The second E5 loading time inside RRF is a repeated load in the same process after prior library/CUDA initialization and earlier access to the same checkpoint files. Model deletion, garbage collection and CUDA empty_cache were called between systems, but the operating-system file cache was not flushed and the process was not restarted. The exact cache state was not controlled. Even the first E5 load cannot be certified as a cold-disk load because its weights had recently been downloaded and verified.

Label these as observed setup times from the recorded ordered run with uncontrolled cache/initialization state. Do not infer that fusion inherently loads faster than standalone E5, or present these single measurements as comparable cold-start benchmarks. Initialization and cache state are plausible contributors to the difference; this run does not isolate their causal contributions. Both standalone and hybrid E5 indexes were rebuilt from answers, so this loading caveat does not mean the hybrid indexing measurement reused cached document embeddings. No new timing experiment was performed for this clarification.

## Provenance

`model_loading_sequence.json` preserves the exact construction log lines, original metadata hashes, checkpoint revisions and source-log hash. Original setup values and primary artifacts remain unchanged.
