# Dictionary review

Start with Diagnose and count actual user entries. List returns Reading, Word, PartOfSpeech and a display comment. Review returns rows having a flag. A single row can have several flags. Total the original list separately. Do not echo a whole personal dictionary into logs.

- SameReading groups are alternative outputs. SameWord groups provide alternate input paths. Duplicate source identities (reading, exact text, POS) block automatic changes.
- Variant compares NFKC, case and whitespace for discovery only. Show leading, trailing and repeated spaces visibly, distinguishing nonbreaking and full-width spaces. Keep original Unicode values in the underlying data.
- Tag marks a leading hashtag after whitespace. Keep the shared reading, mentions, sequence and intended separators unless directed otherwise. Never post anything.
- For product naming, verify only public names against the publisher's documentation. Distinguish a rename from a migration. Preserve internal labels and historical wording unless requested. Never submit private entries for verification.
- For merging, verify the surviving spelling, POS and comment, then preview Delete for just the redundant row. Resolve different comments explicitly.

## Excel handoff

Use local spreadsheet facilities if available. The dictionary CLI does not parse Excel. Write a leading #, decision, reading, original word, proposed word, POS and reason. Keep exact underlying text and separate escaped display columns. Format text as literal strings, including formula-like words. Skip private exports unless requested. Avoid macros, external links and formulas in the input.

For a returned sheet, compare the raw source fields with a fresh dictionary snapshot. Ignore row order and display-only spaces. Map only explicitly authorized rows to the JSON requests in operations.md. Reject formula cells, stale or ambiguous rows and any implicit deletion. Compare the preview against those decisions before applying. If lossless extraction is unavailable, use JSON. CSV export escapes formula prefixes with an apostrophe and is for viewing only.
