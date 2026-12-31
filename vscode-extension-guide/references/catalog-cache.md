# Locally cached catalogs from remote sources

Use when an extension scans remote sources into a local index and also ships a bundled copy of that index.

## Freshness

- A refresh takes the scanned value. Keep the old one only when the scan returned nothing or a placeholder the scanner itself marked; "existing value wins" freezes upstream edits forever. Carry user-added fields (translations, notes) over explicitly.
- Match entries by source and path (plus kind), not by name.
- Do not let the bundled copy overwrite a newer local scan on every load. A source-level date does not prove the data is fresh (partial scans, merged or shared stores): stamp each item when it was actually fetched, and let local scan-derived fields win only when that stamp is newer than the bundled snapshot. Curated fields keep their own precedence.
- An item whose fetch failed stays as it was, without a new stamp.

## Removal

- Stop re-adding bundled-only items for a source only after a complete scan of it (full listing, no failed reads). A partial listing clears that mark.
- Curated groupings with no upstream definition would vanish with that rule: still add one while any of its members exists.

## Unreadable is not missing

- Create a local sidecar or index only when it is absent. When it is unreadable, invalid or not the expected shape, leave it, report it, and block every write path (bootstrap, fallback to the bundled copy, re-read failure, direct save); recheck under the write lock.

## Tests

Upstream edit then refresh; load twice (the second writes nothing); partial fetch; removed item; curated group after remove and re-add; corrupt and locked files.
