# Digest-first Flow

Mode for decks whose per-update slides come from a published Azure Update Digest (one JSON per update id, Japanese summary, panels, comparison, notes, sources) instead of being authored from MCP text. MCP is still used for boundary checks and for facts the Digest lacks.

Source: <https://aktsmm.github.io/azure-update-digest/> (API doc: <https://raw.githubusercontent.com/aktsmm/azure-update-digest/main/docs/api.md>). Reused Digest text must credit author, license, modification and source.

## Steps

1. **Window**: start = day after the maximum `created` of the previous inventory (not the meeting date, folder name, or deck date). End = a single UTC `cutoff` taken immediately before collection. Record both in the inventory.
2. **Candidates**: collect Digest candidates for the window. A `BLOCKED` candidate state means discovery or strict matching is unfinished; the list is usable as a candidate list but is not approval to build.
3. **Reconcile with MRC**: list MRC updates for the boundary day and for the day after through the cutoff as separate queries; match Digest candidates by id and `created`; add ids present only in MRC. Fetch by-id originals only for previously deferred ids and for Digest gaps or material date/status differences. Unmatched ranges are recorded as unverified; do not widen to a full by-id re-research.
4. **Classify**: run `scripts/python/digest_first/classify_updates.py` with the customer config (`assets/classify.config.template.json`). Add previously deferred ids through `carryover.json`; deferred items are always listed.
5. **Slides**: fetch the Digest slide JSON for every selected id. A 404 means the slide was not collected, not that the feature is unsupported. Match source slides by stable update id and reuse them unchanged; if none exists, defer the item to the next delivery instead of inventing a slide, unless the user approves a fallback.
6. **Facts**: use the Digest title, summary, panels, comparison, recommendation, notes and sources as the main material. Add official facts only for missing content, material deadline/status differences, or claims needed for a decision. Keep region `scope` / `basis`; never read a service-level region list as a feature-level claim; omit the stamp when evidence is insufficient (see [Region Stamp Definition](region-stamp.md)).
7. **Build, then finalize**: build the deck, then run `finalize_deck.py` before PDF export ([Finalize and Featured](finalize-and-featured.md)).
8. **Check**: export PDF from visible slides only, then verify structure, body text, page mapping and rendered pages ([Validation Rules](validation-rules.md)).

## Deferral ledger

Keep `manifest/deferred-updates.json` per delivery: `{"schemaVersion":1,"meetingDate":"YYYY-MM-DD","items":[{"id","title","created","status":"deferred","reason"}]}`. An empty `items` list is a valid ledger. The next run loads it, carries each item into the new window even if its `created` is old, and blocks until the item is re-fetched by id or the user approves another deferral. Never feed an empty verified list to the next run as its start point.

## Gate level

Default gate: structure, ids and counts, hidden/visible state, body text, links, PDF page mapping and a rendered sample. Strict audit (full previous-delivery reconciliation, all-id MRC/Learn re-research, independent review, five-slide pre-build smoke test) is optional and requested explicitly. Do not record a gate that was not run as PASS.

## Environment guardrails

- Review a local temporary copy of a delivered PPTX; never open the cloud-synced canonical file for review or write back to it.
- If the canonical file is locked or organization-protected, build and verify in a local work folder; replace the canonical pair only after approval and hash verification. Do not strip or bypass protection.
- On timeout, stop only the process you started (matched by PID and start time). Never stop a shared PowerPoint instance or a descendant tree.
- Do not install dependencies on the day of delivery; check the environment beforehand.
