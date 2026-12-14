# GitHub API budget for extensions that download from GitHub

Use when an extension installs, updates or scans files from GitHub with a user's token (5000 requests/hour; 60 unauthenticated) and a bulk run can exhaust the quota. The same token is usually shared with other tools (gh CLI, Copilot), so measure before blaming the extension.

## Spend fewer calls

- Resolve the ref to a commit once, fetch the repository's recursive git tree once per commit (`git/trees/<sha>?recursive=1`), and derive every directory listing and file list from it. Per-directory Contents API calls cost one request per folder per skill. Download file bodies from `raw.githubusercontent.com` at the commit SHA (assumed outside the REST quota; confirm with a `rate_limit` before/after delta).
- Fall back to the Contents API for a truncated tree, for a directory that contains a symlink (tree mode `120000`; Contents resolves the target), and when the derived listing is empty (git has no empty folders, so empty means an inconsistent snapshot). Compare derived and Contents listings on a real repository before relying on it.
- Commit and tree SHAs are immutable, so a small SHA-keyed cache (a few trees, newest kept) is safe across operations. Tests that reuse fixed fake SHAs with different fixtures must clear that cache per scenario.
- Share one resolver across a bulk run. A repeated check should re-read only the branch head.

## Stop before the quota is gone

- Record `x-ratelimit-remaining/limit/reset` from API responses and expose call counts by endpoint (contents, trees, commits, search) in a diagnostics view; use the numbers to find the consumer.
- Stop bulk installs, update checks and automatic retries when remaining is at or below about 1% of the limit (minimum 10), mark the rest as waiting for the reset, and show the reset time.
- The reading belongs to one credential: drop it when the resolved token changes. A blocked run makes no new request, so ignore a reading older than a few minutes or the next run stays blocked until the reset. Ignore readings whose reset time has passed.
