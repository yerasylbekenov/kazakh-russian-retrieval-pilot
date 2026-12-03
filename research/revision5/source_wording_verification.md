# Narrow source-wording verification - revision 5

Checked 3 December2026, Asia/Qyzylorda. This check covers Komekova's corpus register, the specified dataset-card wording and the requested Ref.2 display. It does not repeat or enlarge the revision4 audit of all23 references.

## Komekova: published title and actual corpus

The official [issue PDF](https://cajournal.kz/vol/2026/2%2830%29_3.pdf) opened successfully in the web tool today; a targeted search also returned its Data section. A separate urllib download attempt timed out and is recorded honestly in `source_retrieval_log.json`. For local extraction and visual inspection, the earlier verified official PDF was copied explicitly from revision4, SHA256 `107b40357b68a591321c02bcfdbf887c4b38253c896a98893150e5fdd6b785b5`. No fresh local download is claimed.

The title on printed p.50/PDF p.51 retains **Social-Media Text**. Data§3 on printed p.53/PDF p.54 identifies **Kazakh online reviews** from KazSAnDRA and describes product, service and media reviews. The broader published title and the more specific corpus register are compatible. Retain the exact title in the reference and retain online-review context in the article. The two pages were extracted and visually inspected again; local proofs are `source_snapshots/title_printed50_pdf51.png` and `source_snapshots/data_printed53_pdf54.png`.

Suggested body wording: **Komekova analyzed naturally written Kazakh-Russian online-review text using heuristic candidate selection and explicit borrowing and morphology decisions [3].** This describes the cited paper; it does not validate our generated mixtures.

## Dataset-card wording

The requested [dataset page](https://huggingface.co/datasets/mangi-llm/kazakh-customer-support-qa) and its raw README both returnedHTTP200. The raw card hash `083ad8f5b417abc785c09f5d692ab42189a210d72b25303600e3bb2730e0e7d3` matches the earlier card. The current snapshot and numbered wording evidence are saved here.

The summary, raw README line43, describes a hand-curated QA collection **“built to represent realistic customer-support conversations”**. Its Source Data section, line194, qualifies the apparent manual/templated origin of answers; that qualified wording must not be converted into an independently proven creation history.

The bounded sentence requested for the manuscript is supported: **The dataset card does not state that the records are real customer conversations [19].** Do not expand this into a general claim that all source provenance was independently authenticated, or that every record has been established to be synthetic.

## Ref.2 display and preservation

The user's explicit stylistic choice **Ramazan A.** is implemented in `reference_display_overrides.json`, versioned metadata and protected BibTeX display. No new primary surname/given-name verification is claimed. The earlier printed-name evidence remains in private audit fields; it need not be repeated in the article.

All23 reference identities, DOI/URL/source fields and existing audit evidence remain unchanged. `display_page_range` uses en dashes, including **65–72** and **50–58**. BibTeX's native double hyphens are retained as encoding where appropriate; the display override is the rendering instruction. No target DOI, human author information, funding declaration or human validation was invented.

The all23-reference access audit remains dated2 December2026. Today's source check is narrower; access dates should not imply all23 references were reopened on3 December. Prior files and the lead's `CHANGE_PROTOCOL.md` were not edited.
