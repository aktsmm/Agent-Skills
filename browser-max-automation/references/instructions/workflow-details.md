# Browser workflow details

## URL checks

- **URL の生存確認は HTTP client で行うが、dead 判定だけはブラウザまでエスカレートする**。確実な消失の証拠は HTTP 404 / 410 だけ。403 は bot ブロック、timeout は一過性、SSL の `unable to get local issuer certificate` は中間 CA を返さないサーバーで起きる（ブラウザと .NET/schannel は AIA で自動補完するが Python `ssl` はしない）。`Invoke-WebRequest -Uri <url> -Method Get` またはブラウザで裏取りしてから結論を出す

## Screenshot batches

Before batching screenshots, verify the first saved image's pixel dimensions, requested scene and visible app language; viewport and locale settings are not proof. Report accepted lower resolutions as captured, without upscaling.

## State and messages

操作前に期待する state と確認方法を決める。成功 toast やボタン押下だけを成功判定にせず、DOM、URL、永続化された一覧行、API の read 結果、screenshot / trace で確認する。
For settings readback, locate the semantic section/group and inspect actual roles before choosing a locator: labels may move from radios to dropdowns, and similar controls may govern unrelated scopes. Read selection from `checked`, `aria-checked`, or the displayed value. A current selection or documented default does not establish the creation-time value; require historical and unchanged-state evidence, otherwise report it unverified.
For replies/messages, exclude the composer and list previews from success checks. Capture POST status and reply/message ID when available; otherwise verify the approved body and sender appear once in the intended thread after a fresh read/reload. Preserve drafts before reload, never discard another person's input, and report unavailable network evidence as unobserved. Stale counts or a retained draft after submission are not grounds to resend.

API と DOM の状態が一時的にずれるケースがある。API が stale / capture failure を返しても、画面上の cell / row の `aria-label` や status text が進展した状態を示しているなら DOM も正本候補として扱う。API 単独で「未完了」と断定しない。

## Recurring tasks

CLI commands alone do not remove per-action reasoning. Save a verified sequence with stable locators, input/target parameters, readback, duplicate-write protection, and resumable per-item results. Store task-specific scripts with their project and generic helpers with the owning skill; record purpose and invocation for discovery. Do not persist secrets or transient snapshot refs. See [repeatable workflows](ui-fallbacks.md#repeatable-workflows-and-playwright-cli).

Virtualized feeds / per-item mutations and handler-count diagnosis: see [UI Fallbacks](ui-fallbacks.md#virtualized-feeds-and-per-item-mutations).
