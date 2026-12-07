# Power Automate UI Gotchas

Gotchas about Teams thread replies, Forms dynamic content, and Flow Checker scope are in SKILL.md; this file only adds the rest.

## Copilot Drafts Are Starting Points

Power Automate Copilot can draft a skeleton, but it may choose **Post message in a chat or channel** for a thread reply, invent short dynamic-content paths such as `body/answers/登壇者`, or add comments instead of changing action parameters. Inspect action parameters and run Flow Checker.

## Teams Reply Action

`Microsoft Teams -> チャネル内のメッセージで応答します`; required parameters commonly: `投稿先` (channel), `メッセージ ID` (parent top-level message ID), `チーム`, `チャネル`, `メッセージ`.

## Dynamic Content

In code/expression view, answer fields appear as internal keys like `body/r...`. Insert tokens from the picker once, then reuse those exact keys in expressions.

## Message Editor

- Full action code view may be read-only; the rich text editor has an HTML code view.
- Pasting long HTML is more reliable than typing it. Run Flow Checker after pasting HTML or expressions.
- Replace newlines with `<br>` in expressions when line breaks matter.

## Verification

Flow Checker does not prove the parent Teams message exists, the Team/channel ID is correct, the connector account has access, the Forms link is usable by recipients, or the Teams message is readable. Verify with an actual test response after explicit approval.

## Failure Handling

For production flows, consider a failure branch after the Teams post/reply (run after: has failed / timed out / skipped) that sends an owner-only alert with the Response ID and run link. If adding it is risky in the UI, record it as a residual operational risk.
