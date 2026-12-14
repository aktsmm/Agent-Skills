# Export Smart EX Receipts from Chrome

Read this when saving a Web receipt, resolving an open print preview, or checking what was actually saved. Use live button labels, visible fields, and the browser capability documentation available in the current session. Use the official [Smart EX receipt guide](https://smart-ex.jp/reservation/reserve_smart/receipt/) to clarify current site behavior.

## Export to PDF

1. Open the correct receipt from **領収書表示**. Confirm **領収書**, **乗車日**, section, and **金額計** on the page.
2. If a recipient is authorized, enter it once in the field for the rendered receipt. The receipt can display two similarly labeled fields. Inspect them before entering the recipient and verify that it appears on one recipient line in the resulting PDF. Account names in the page banner do not establish the receipt recipient.
3. Prefer a supported PDF export before clicking **印刷**. When the authorized Chrome tab exposes the documented, scoped CDP capability and permits **Page.printToPDF**, export the current receipt view with print backgrounds enabled and verify the returned bytes. Do not reach an internal debugger port, change browser security settings, reuse session tokens, or call hidden service endpoints. A successful export response only proves that PDF data exists in the browser session.
4. Move the bytes to the authorized local destination with an available supported artifact output or same-device transfer. If a temporary local transfer is required, scope it to loopback on the same machine, use a one-time bounded session, accept only the intended PDF files, and keep PDF contents out of URLs, logs, and user-facing output. Close the helper and remove confirmed temporary copies once the destination is verified. If transfer is unsupported, use the manual PDF-save fallback.
5. Validate that each file opens and contains the correct recipient, riding date, route, and charged total. Compare it with the saved business evidence and confirm the destination file and memo link exist. Report discrepancies per ride and keep their confirmation status pending.

## Recover from print preview

- Clicking **印刷** can open a Chrome print preview that makes the underlying tab automation unresponsive. If the available browser surface cannot close that preview, hand off the current tab and ask the user to close the preview, then resume on the receipt page. Opening a fresh tab at an authenticated transaction URL is not a reliable recovery.
- If direct PDF export is unavailable, use an available browser save interface. Where the dialog requires manual control, offer a targeted handoff to **PDFに保存** and verify the file afterward. If the user asks the assistant to handle saving, attempt supported automated output first and explain any remaining manual action before handoff.
- Keep an authenticated tab available across a necessary handoff using the supported tab lifecycle procedure. Skip unrelated bookings and pages.
