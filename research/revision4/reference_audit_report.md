# Reference and CASJ source audit - revision 4

Audit date: 2 December 2026, Asia/Qyzylorda. This is an agent-executed network and source-identity check. It is not a claim of human reference review, human linguistic validation or complete reading of every paper.

## All 23 cited references were requested

`reference_link_checks.csv` contains one row for each of the23 references in `manuscript/citation_map_v3.json`, in manuscript order. It records the actual cited URL, HTTP status, final destination, redirect chain, timestamp, available DOI endpoint, content snapshot, SHA256, excerpt and scope. `reference_http_log.json` retains all38 requests, including distinct DOI endpoints and primary alternatives. These are executed requests, not inferred link statuses.

Eighteen cited URLs provided readable primary publication/resource content directly. Four DOI destinations returned403: BM25, misspelling robustness, RRF and nDCG. The TF-IDF DOI returned200 but only an Elsevier redirect stub, so it is not counted as readable source content. Fresh author-hosted papers, an author preprint, publisher pages or Crossref metadata were used as alternatives. At least primary metadata was opened for every reference. No blocked request is represented as a successful full-text reading.

MIRACL's ACL page opened successfully while its separate DOI destination returned403. The citation remains identifiable through the primary ACL page. A fresh nDCG institutional publication record opened, but an attempted repository PDF returned an Anubis challenge page underHTTP200; it was not treated as a PDF. A direct TF-IDF ScienceDirect request returned403. TF-IDF and nDCG therefore retain explicit metadata-level access limitations. Other sources were inspected through accessible abstract/resource pages or author-hosted content; this does not imply that every complete paper was read in this audit.

## KazSwitch author identity and citation

The freshly downloaded official issue is byte-identical to the earlier issue, SHA256 `107b40357b68a591321c02bcfdbf887c4b38253c896a98893150e5fdd6b785b5`. Printed p.65 is PDF p.66. The rendered author block reads **“Assan Ramazan”**. A scan of all KazSwitch pages, printed65-72/PDF66-73, found no ORCID token and no labelled given-name/family-name field. The header and footer do not resolve that name order.

Consequently, **Ramazan A. is not a directly verified abbreviation**. Retain the full literal printed name instead of inferring which token is the surname. The versioned `references_metadata.json` uses `authors: "Assan Ramazan"`; the versioned BibTeX protects the literal author string. This corrects an earlier unsupported name-order assumption, without claiming a different human identity.

Recommended reference wording:

Assan Ramazan. KazSwitch: A Controlled Benchmark for Kazakh-Russian Code-Switching in Multilingual Language Models // Central Asian Scientific Journal.2026. Vol.3. No.2(30). P.65-72. URL:https://cajournal.kz/vol/2026/2%2830%29_3.pdf#page=66.

The [official full text](https://cajournal.kz/vol/2026/2%2830%29_3.pdf#page=66) supplies the title, printed name and pagination. No article-specific DOI is verified. The previous bounded DOI-query evidence remains in revision3. Current general journal DOI policy is not a substitute for an identified article DOI.

## Komekova title and actual corpus

The title contains **“Social-Media Text”** on printed p.50/PDF p.51. The Data section on printed p.53/PDF p.54 identifies the material as **“online reviews”**, specifically a selected KazSAnDRA review corpus. Keep the exact published title in the bibliography and describe the actual register as naturally written online-review text in the discussion. There is no conflict requiring the corpus description to be changed to match the broader title wording.

The source's heuristic candidate selection, borrowing/morphology decisions and limitations are relevant context for separating naturalistic linguistic analysis from our generated mixed queries. It does not validate our mixtures' naturalness or semantic equivalence. No human linguistic validation of our queries has been performed. Printed p.57/PDF p.58 also retains the source's one-coder and register limitations.

Verified citation remains Komekova S., the exact published title, CASJ2026, vol.3,no.2(30),pp.50-58, [official full text](https://cajournal.kz/vol/2026/2%2830%29_3.pdf#page=51). The separately named supervisor is not a coauthor. No target DOI is verified; the later, differently titled Komekova article's DOI must not be reused.

## BM25 original-publication metadata

The DOI endpoint redirects to a migrated Emerald destination and returned403 in this audit. The original publisher-formatted [author-hosted PDF](https://www.staff.city.ac.uk/~sbrp622/papers/foundations_bm25_review.pdf) opened successfully and again shows **3(4),333-389(2009), DOI10.1561/1500000019**. These original publication fields remain the citation evidence; the conflicting migrated metadata is preserved as an audit note.

## Official author block and UDC requirements

The exact official requirements DOCX and sample DOCX were freshly downloaded, opened with python-docx and compared by hash with the earlier copies: both unchanged. The current [author page](https://cajournal.kz/info.php?p=authors) also opened successfully. Requirements table1 specifies a first-line, bold, left-aligned UDC and a right-aligned block for each human author: full name bold, then role/programme, organization, city and country; ORCID when available. Students/master's students require an applicable supervisor/consultant block. The sample's education-specific UDC and sample people are examples, not evidence for this study's author identity or classification.

The source's issue-specific November2026 dates have passed; no new deadline is inferred. This check does not authorize filling the current article with the sample UDC, sample names or assumed affiliations. Required human information remains outstanding.

## Funding, conflict declarations and AI policy

The exact supplied [policy URL](https://cajournal.kz/info.php?p=policies) and its English version were freshly retrieved successfully using urllib, despite the web text tool's challenge page. The policy says: **“AI cannot be an author; the authors are responsible for the content.”** It also says: **“Authors disclose conflicts of interest and sources of funding.”** The policy further requires disclosure of AI assistance and agreement of all human coauthors.

No evidence supplied by the human author establishes funding, absence of funding, conflicts or absence of conflicts. Leave these declarations expressly pending rather than writing “none.” Likewise, no claim of completed human linguistic review or complete human reference checking is authorized. These agent checks may be described accurately with their access limitations. No journal-policy change, editorial acceptance, submission or payment is inferred.

## English wording for the writer

Suggested related-work wording, if an edit is needed: **Komekova examined naturally written Kazakh-Russian online reviews using heuristic candidate selection and explicit decisions about borrowing and attached morphology [3]. This provides linguistic context for distinguishing naturalistic switching from the controlled mixtures evaluated here.**

Suggested source-check disclosure: **Agents requested all23 cited source URLs and checked accessible primary materials or metadata. Some publisher destinations were blocked, and the checks do not constitute completed human reference or linguistic validation.** This statement should accompany the actual AI-assistance description; it must not be expanded into a claim that every full paper was read or every reference was manually verified by a person.

For author-facing pending fields: **UDC: [human confirmation required]**; **Funding: [human-author declaration required]**; **Conflicts of interest: [human-author declaration required]**. The actual human author block must be supplied by the author.

## Artifacts and preservation

- `reference_link_checks.csv` and JSON:23 source-check rows with honest access states.
- `reference_http_log.json`:38 actual reference/DOI/alternative requests.
- `casj_http_log.json`:official policy, author page, issue, requirements, sample and focused alternative-source attempts.
- `casj_page_evidence.json` and `source_snapshots/`:page-specific extracts and rendered KazSwitch/Komekova evidence.
- `references_metadata.json` and `references.bib`:versioned records retaining the literal KazSwitch printed name.
- `link_audit_summary.json`:executed counts and explicit review-scope limits.
- `preserved_input_hashes.json`:hashes of prior inputs; prior files were not edited.

Local source snapshots are evidence for this audit. Copyrighted author/publisher PDFs should not be redistributed in a public package without an established license; verified links and retrieval instructions are sufficient for reference reproduction.
