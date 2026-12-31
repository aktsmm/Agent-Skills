---
name: youtube-ops
description: "Review YouTube performance and monetization, plan improvements, or manage uploads and releases in YouTube Studio or through an authorized API. Use when asked for YouTube分析, 収益化, チャンネル改善, 投稿準備, Studioアップロード, 字幕登録, 公開予約, 説明欄, サムネイル, 再生リスト, 終了画面 or 動画差し替え. Review and drafting are read-only. Excludes making videos, watching an arbitrary URL, live streaming and account administration."
argument-hint: "チャンネル、目的（分析・投稿準備・登録・公開・差し替えなど）。分析は対象期間と集計元、投稿は対象ファイル・字幕・言語・視聴者設定・公開範囲・承認済みの操作。任意で予約日時とタイムゾーン、再生順、旧版の扱い、利用可能な接続"
user-invocable: true
license: CC BY-NC-SA 4.0
metadata:
  author: yamapan (https://github.com/aktsmm)
---

# YouTube operations

## Choose the job

Start with the requested result. Use supplied reports or local media first. For advice, analytics or drafting, stay out of editors. A request to verify saved details can include read-only inspection of the exact item in a clean, authorized session. Stop if opening it could autosave or disturb a draft. None of these requests authorizes an upload or changes.

| User goal | Read as needed | Completion evidence |
|---|---|---|
| 「チャンネルの調子は？」「収益化はいつ？」, weekly review, dashboard, growth plan | [Analytics and eligibility](references/analytics.md) · [Offline daily totals](scripts/weekly.py) | Dated source, comparable periods, gaps and one testable next step |
| Review a thumbnail, write a title, description or chapters, check disclosure | [Release preparation](references/publishing.md) | Draft and evidence from the final cut, unresolved choices identified |
| Upload an MP4 or timed SRT, verify a draft, set visibility or schedule | [Release preparation](references/publishing.md) then the selected route below | Saved video ID, playable media, captions and exact requested state |
| Edit channel presentation or metadata, reorder a playlist, fix an end screen, replace a video | [Links and replacements](references/series.md) | Intended items and neighbors verified after reload, viewer check where applicable |
| Diagnose stalled processing, failed saves or quota limits | The original route and [recovery](#recover-an-interruption) | Known outcome or a pending item with a concrete resumption check |

## Set the boundary

- Bind each operation to the authorized channel ID, local revision or existing video IDs, intended change and visibility. Carry forward explicit approvals within their scope. Ask together for missing consequential decisions. Public release, scheduling, external notifications, deleting media and changing unrelated links each need coverage. An upload can transmit the file immediately.
- Use only authorized connections. Keep credentials, cookies and exports out of shared artifacts. The user handles sign-in and verification in the browser. Do not read challenge screens, change accounts, seek broader scopes or override refusals. On a mismatch stop the affected work.
- For [Studio](references/upload-workflow.md), verify the actual tab, channel and visible controls. For [Data API](references/data-api.md), verify owner, operation, scopes and quota. Prefer a permitted data connection for reads. Use the UI for visual checks. No specific browser controller or companion package is required.
- Respect an explicit route. For approved mixed work assign one writer per operation and ID, for example API for metadata and Studio for subtitles. Never conduct overlapping edits on one video. Keep a dashboard refresh out of an active Studio editing session. A technical limit can justify proposing a different route. It does not authorize switching.

## Recover an interruption

Keep a private record per item with channel, file revision, old and new IDs, intended operation, prior and desired state, route and saved evidence. Mark a write pending **before** dispatch. Capture a returned ID immediately. A selected file, progress link or successful click is only intermediate evidence.

1. Reopen the same item and compare the saved fields and pending processing with both states. Without an ID, search the correct channel's drafts by filename, duration, revision and upload window. Hold ambiguous matches.
2. If already applied, verify and continue. If still processing, wait within a bound. If definitively absent with no in-flight operation, resume only that approved step. For partial or conflicting results stop writes to that item. Changing tools does not reset the attempt.
3. After the last change, reload and reconcile every requested item. Report saved URLs and visibility separately from drafts, scheduled, pending, failed and untested results. Keep verified successes when another item fails. Remove only your own temporary captures and logs after verification.
