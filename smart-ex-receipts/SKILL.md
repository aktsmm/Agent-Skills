---
name: smart-ex-receipts
description: "Look up Smart EX (スマートEX) Shinkansen purchase and refund history in Codex, and export and reconcile existing receipts when asked. Use for スマートEX領収書, 新幹線の領収書が足りない, or スマートEXの返金照合 when these refer to an existing Smart EX booking. Keep lookup-only requests read-only. Excludes new bookings, booking changes, refund requests, and expense submission."
argument-hint: "乗車日・区間、照合のみ／PDF取得、必要なら宛名と保存先"
user-invocable: true
license: CC BY-NC-SA 4.0
metadata:
  author: yamapan
---

# Smart EX Receipts

## Establish scope

- Use the requested trip dates and routes and any existing seat slips, receipts, or card statements to identify the target rides. Continue with a resolved scope from the conversation. Ask only for a missing detail that changes the ride, destination, or permission to save.
- For lookup requests, check history and report matching receipts, missing receipts, and unresolved charges. Save or import receipts when the user requests that work. Never create or change a reservation, request a refund, change account settings, or submit an expense under this workflow.

## Check travel and receipt history

1. Use the available Codex browser interaction surface to reach the official Smart EX site and follow its sign-in link. If authentication is required, hand off the existing tab for the user to complete it, then continue in that tab. Do not request or retain credentials, codes, or authenticated URLs.
2. Open **ご利用履歴・領収書の発行**. Filter a purchase-date window around the relevant rides. A ride date can differ from the purchase, amendment, refund, or card posting date. If a broad result has more entries than are visible, narrow the purchase-date window or use pagination before concluding that a receipt is missing.
3. Match riding date, section, train number when available, amount, and reservation reference. Open the receipt to verify the section and purchase date. Treat a **座席のご案内** slip as ride evidence. Keep it linked when the operator's **領収書** becomes available.
4. For refunds, check **ご利用履歴**, expanded older operations if offered, and signed card entries. Match the canceled charge, refund, and valid replacement by reservation reference, dates, issuer, and amount when available. The latest receipt can omit earlier operations. Leave unmatched entries pending with the exact missing record. An existing receipt does not settle a card discrepancy by itself.

## Save and verify

- Read [browser-pdf.md](references/browser-pdf.md) when exporting a receipt or recovering from print preview. Use a recipient the user authorized for the task. If the site accepts a blank recipient and no recipient was given, preserve the blank or ask when a named receipt is needed.
- Open each saved PDF and verify the rendered name when requested, riding date, route, and amount. Keep the operator's PDF unmodified. Store it in the authorized destination and follow that destination's naming and bookkeeping rules. Do not treat browsing an account or printing a web page as successful file storage.
- Link the new PDF to the existing transaction and retain any seat slip as supporting evidence. Update missing-receipt status when the saved PDF and transaction match. Preserve the accounting amount when adding evidence for an already recorded ride.
- Report the verified saved files, dates, and any unresolved refund or missing receipt. Stop and report the exact limit when the necessary history, export capability, or storage destination is unavailable.
