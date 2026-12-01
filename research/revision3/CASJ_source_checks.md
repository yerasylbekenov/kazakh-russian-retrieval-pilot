# CASJ literature and citation checks - revision 3

Checked 2026-12-01. This record documents source verification, not new experiments or human linguistic validation. Original 22-reference records and source snapshots remain unchanged. Revised files in this directory contain 23 references.

## Official issue and stable article locations

The exact supplied [issue43 URL](https://cajournal.kz/issue.php?id=43) was successfully retrieved with Python urllib. A web-tool challenge page was not treated as evidence about the issue. The official page identifies **June 2026, no. 2(30), vol. 3, ISSN3135-3061**. Its contents identify Komekova's article beginning on printed p.50 and KazSwitch beginning on printed p.65.

The page's full-issue link, `https://cajournal.kz/go.php?i=43&k=pdf`, resolves to `https://cajournal.kz/vol/2026/2(30)_3.pdf`. A fresh download is byte-identical to the original saved issue: SHA256 `107b40357b68a591321c02bcfdbf887c4b38253c896a98893150e5fdd6b785b5`. Full texts are therefore verified in the same official publication file. The contents page does not link separate HTML records for these older articles. No separate article landing URL was verified; the official PDF with a page locator is the verified full-text location.

## KazSwitch citation and DOI check

Verified citation using the printed author name:

**Assan Ramazan. KazSwitch: A Controlled Benchmark for Kazakh-Russian Code-Switching in Multilingual Language Models. Central Asian Scientific Journal. 2026. No.2(30), vol.3. Pp.65-72.**

Verified [full-text location](https://cajournal.kz/vol/2026/2%2830%29_3.pdf#page=66): PDF pp.66-73, printed pp.65-72. The primary title block controls author-name transcription; later citations with different abbreviated name order do not override it.

**Article DOI: NOT VERIFIED.** No DOI identifying KazSwitch appears in its official full text or PDF link annotations. A Crossref bibliographic query returned ten unrelated top records. DataCite exact-title and broader KazSwitch searches returned no matches. Zenodo exact-title search returned none; a broader KazSwitch search found two different later publications that mention it. Neither record identifies KazSwitch itself. These are bounded negative checks, not proof that a DOI was never assigned. Do not manufacture a DOI or describe it as definitively absent.

## Komekova citation and DOI check

Verified citation:

**Komekova, Saida. Testing Classic Code-Switching Constraints on Kazakh-Russian Social-Media Text: An Insertional Corpus Study. Central Asian Scientific Journal. 2026. No.2(30), vol.3. Pp.50-58.**

The title block prints **Komekova Saida**. The separately named scientific supervisor is not presented as a coauthor. Verified [full-text location](https://cajournal.kz/vol/2026/2%2830%29_3.pdf#page=51): PDF pp.51-59, printed pp.50-58. All nine pages were extracted and read; first-page author/title and printed pagination were checked in a render.

**Article DOI: NOT VERIFIED.** Its PDF contains DOIs for references, which must not be mistaken for the article's identifier. Exact-title DataCite and Zenodo queries returned no matches. The initial Crossref request was rate-limited; a separately saved successful title query returned five unrelated top records. The later [article35](https://cajournal.kz/article.php?id=35&lang=en) and its Zenodo DOI **10.5281/zenodo.23758464** concern **Do Unhappy Reviewers Mix in More Russian?**, a different October2026 paper. That DOI must not be assigned to the June constraints study. The later paper corroborates the June article's page range in its references, but the June official PDF remains the primary citation evidence.

## What the naturalistic corpus study supports

Komekova analyzes naturally written online reviews selected using linguistic heuristics, distinguishes operational borrowing decisions from switch coding, and examines inserted stems and attached morphology. The reported insertional pattern concerns that selected written register. The paper acknowledges one-author manual validation and an unresolved need for independent coder reliability. It provides relevant naturalistic linguistic context; it neither validates the pilot's generated mixes nor establishes their grammaticality, naturalness, semantic equivalence or distributional realism. Our human linguistic validation remains **not performed**. No numerical result from Komekova is presented as independently reproduced by our experiment.

## Robertson and Zaragoza: resolved original publication fields

Verified complete citation:

**Robertson, Stephen, and Hugo Zaragoza. The Probabilistic Relevance Framework: BM25 and Beyond. Foundations and Trends in Information Retrieval. 2009. Vol.3, no.4. Pp.333-389. DOI[10.1561/1500000019](https://doi.org/10.1561/1500000019).**

The original publisher-formatted [PDF on Robertson's institutional site](https://www.staff.city.ac.uk/~sbrp622/papers/foundations_bm25_review.pdf), PDF pp.1 and3, explicitly prints the authors, title, year, volume, issue, page range and DOI. The [author's publication list](https://www.staff.city.ac.uk/~sbrp622/pubs.html), entry54, independently corroborates these fields. The rendered PDF title page was visually checked. These primary publication/author records resolve the citation in favor of **3(4):333-389** over the conflicting migrated Crossref/Emerald **4(1-2):1-174** fields. The conflicting earlier metadata remains preserved for audit. The revised bibliography now includes the complete original publication fields.

Direct nowpublishers/Emerald requests returned403, recorded in the retrieval log; they were not silently represented as successful retrievals. The accessible author-hosted original publication is the basis of the correction.

## Current journal AI policy and supplied links

The exact supplied [publication-policy URL](https://cajournal.kz/info.php?p=policies) and [author-guidance URL](https://cajournal.kz/info.php?p=authors), plus their English versions, were successfully retrieved. The policy requires disclosure of AI assistance in manuscript preparation, excludes AI from authorship and retains human-author responsibility. It also requires human authorship agreement and funding/conflict disclosure. This check does not supply any missing author identity, declaration, approval or linguistic review.

The general policy says that articles receive DOIs and Zenodo deposits. That policy alone cannot establish a particular older article's identifier. No policy change is asserted, no editorial assurance is inferred, and no submission, message or payment was made.

## Reusable evidence and preservation

- `references.bib`, `references_metadata.json`, `source_verification.csv`: revised23-reference records; `komekova2026` is the addition.
- `literature_review.md`, `research_gap.md`: cautious naturalistic-switching context and corrected BM25 metadata.
- `previous_v2/`: unchanged copies of the original22-reference records and literature files.
- `v2_preservation_manifest.json`: hashes of the original files and source snapshots; the validation script reports no changes.
- `source_snapshots/`: official issue/current-policy HTML, fresh issue PDF, original BM25 author PDF, publication-list HTML, DOI-query JSON, extraction text, page renders, successful retrievals and recorded failures.
- `revision_validation.json`: executed checks, counts and preservation outcome.

The downloaded BM25 paper is local verification evidence; no redistribution license was established. A public reproducibility archive should provide its verified URL and retrieval instructions rather than redistribute that paper or its page renders. This does not affect inclusion of our own code, results and citation metadata.
