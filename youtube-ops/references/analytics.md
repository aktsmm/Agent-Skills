# Channel review and monetization

Use read-only evidence. A dashboard is one view of a saved report. Identify the channel, source, time zone, applied filters, last complete day and retrieval date first. Never change visibility, titles, notifications or scheduled jobs to inspect results.

## Recover trustworthy data

1. Prefer an authorized export or the project's existing read-only report. For fresh UI reads, confirm the right channel, report heading, date range, units and populated rows before extracting. Avoid reusing another task's editor or navigating away from a download. Use a fresh owned tab for a slow view if allowed. Stop on account, permission or period mismatch.
2. Validate expected columns, distinct IDs, full date coverage and source totals at the reported precision. Exclude total rows from detail. Do not infer zero from a blank field, suppressed row, failed parse or absent day. Keep the last verified report intact until its replacement passes. On failure give both the dated fallback and the live gap.
3. For a weekly review use the latest 28 complete days. Compare the last seven with the immediately preceding seven. Give inclusive dates, totals, absolute change and percentage relative to the earlier period. If the baseline is zero, omit the percentage. Differences between overlapping 28-day snapshots are not weekly gains. Keep realtime estimates and incomplete days separate.

### Optional offline check

From the skill folder run `python scripts/weekly.py daily.csv --end YYYY-MM-DD` with the expected final day. Use a private, normalized UTF-8 CSV for **one** channel, metric and filter, one channel total per day. Columns must be `date,views` with ISO dates and plain nonnegative integers. Supply exactly 28 consecutive completed days. Do not feed a video breakdown, an estimate, or a raw localized export. Example input header and one synthetic row:

```csv
date,views
2026-03-01,120
```

The helper validates the series, prints totals and date windows, and never connects to a service. Check the resulting 28-day total against the source. Channel identity, date completeness at the provider and unit conversion remain the caller's responsibility.

## Decide what to improve

- Attribute by stable video ID, then map to a lesson key. Separate old and new revisions, launch dates, formats and traffic sources. Show unmatched items and shared playlist memberships. Do not double-count a video or rank newly published lessons against older ones without comparable exposure.
- Look at reach, eligible impressions, clicks, watch duration and subscriptions together. Compare like sources. Compute rates from compatible totals, never an unweighted mean of rates. If a breakdown is unavailable, say so.
- For a weak opening, inspect the [retention curve](https://support.google.com/youtube/answer/9314415) and the exact first frame, first sentence and first example. A drop suggests a question to test. Seek the moment before blaming pacing. For transitions, separate a working end-screen link from impressions, clicks and subsequent views.
- Lead with the trend and one action. State the observed signal, a competing explanation, the single change to test, comparable videos, metric and review window. A suggestion to change a thumbnail or run an experiment does not apply it.

## Eligibility

Compare the channel's dated Earn screen to [current program requirements](https://support.google.com/youtube/answer/72851) for its country, tier and intended benefit. Record the URL, check date, qualifying format, window, threshold and effective date. Keep announcements, personal targets and current criteria distinct. If sources disagree, show them separately and leave eligibility unresolved.

Use qualified public watch hours or eligible Shorts views in the applicable window, never the dashboard's lifetime watch time. Treat subscriber count separately. To estimate progress subtract aging-out days as new qualifying days enter the window. If the outgoing days or eligible series are unknown, show the gap and a labeled scenario with assumptions instead of promising a date. Account for all applicable requirements and leave final admission to the platform.
