# YouTube Studio Upload Workflow & Gotchas

Step-by-step browser procedure and failure-avoidance notes verified against YouTube Studio (JP/EN UI) over CDP / Playwright MCP.

## 1. Dedicated Browser Launch & Auth Handoff

- Launch a headed Chromium/Edge instance with a dedicated persistent profile so future uploads reuse the signed-in session without touching the user's normal browser:
  ```powershell
  msedge.exe --remote-debugging-port=9222 --remote-allow-origins=* --user-data-dir="<local-app-data>\Copilot-YouTube-Edge" --no-first-run --no-default-browser-check https://studio.youtube.com
  ```
- **Sync dialog trap**: On first launch of a new Edge profile, an `edge://sync-confirmation-dialog/` tab can take focus and leave the target tab with `document.visibilityState === "hidden"`, causing clicks to time out. Close that dialog tab before interacting.
- **Sign-in**: If redirected to `accounts.google.com`, enter only the user-provided email, click Next, and immediately pause for the user to complete password/passkey/MFA in the browser window. Do not read challenge screen bodies.
- **Channel verification**: Once on `https://studio.youtube.com/channel/<channelId>`, verify `document.querySelector('#entity-name')?.textContent?.trim()` matches the requested channel. To inspect available Brand Accounts without exposing email addresses, open the top-right Account menu -> Switch account (`アカウントを切り替える`) and inspect account item renderers.

## 2. Opening the Upload Dialog & Uploading `.mp4`

- Navigate directly to `https://studio.youtube.com/channel/<channelId>/videos/upload?d=ud` to open the upload modal cleanly without menu overlays.
- Trigger the file picker via `ファイルを選択` / `Select files` (`#select-files-button button`), wait for the file chooser modal state, and then call the file upload tool **by itself** (never in parallel with other calls).
- **Windows drive-letter case gotcha**: Playwright MCP `browser_file_upload` checks allowed workspace roots with case-sensitive path prefixes on Windows. If `C:\...` fails with `outside allowed roots (c:\...)`, pass the same path with a lowercase drive letter (`c:\...`).
- **Hidden/minimized window click timeout**: If the browser window loses visibility (`document.visibilityState === "hidden"`), regular click actions time out waiting for visible/stable state. Triggering `document.querySelector('#select-files-button button').click()` via page evaluation opens the file chooser without stealing OS foreground focus.

## 3. Step 1: Details (`詳細`)

Fill fields **one call at a time** (serial writes prevent contenteditable corruption):

1. **Title** (first `#textbox[contenteditable="true"]` inside `ytcp-uploads-dialog`, max 100 chars): write a clear, viewer-friendly title rather than an internal filename.
2. **Description** (second `#textbox[contenteditable="true"]`): include a concise opening summary, timestamped chapters starting at `0:00` (matching actual video scene starts), key highlights, official reference links, and relevant hashtags.
3. **Audience**: select `tp-yt-paper-radio-button[name="VIDEO_MADE_FOR_KIDS_NOT_MFK"]` (`いいえ、子ども向けではありません` / `No, it's not made for kids`) unless the user explicitly specifies kids content.
4. **Video Language (CRITICAL for `.srt` upload)**:
   - Click `すべて表示` / `Show more` (`詳細設定を表示`).
   - Open `動画の言語` / `Video language` dropdown and pick the exact spoken language (e.g., `日本語`, `英語 (アメリカ合衆国)`).
   - **Why**: If Video Language is left unset, the `字幕` -> `追加` (`Subtitles` -> `Add`) button on Step 2 stays `disabled`.
5. Read the generated `a[href*="youtu.be"]` link to identify the draft, not to prove transfer. Advancing wizard steps is allowed while bytes transfer, but do not close/navigate away until the file-body transfer is explicitly complete; upload completion, processing and checks are separate states.

## 4. Step 2: Video Elements (`動画の要素`) — Timed `.srt` Subtitles

1. Use `追加` / `Add` in Video Elements. For a saved video, match its ID and visibility, then open `字幕` / Subtitles. Check any existing manual track before replacing it.
2. In the correct language editor, choose `ファイルをアップロード` / Upload file. If automatic cues already occupy the editor, look under its `オプション` / Options. Scope the control to subtitles to avoid the thumbnail chooser.
3. Keep `タイムコードあり` / `With timing` selected and click `続行` / `Continue` alone to open the file chooser.
4. Call file upload alone with the `.srt` path (lowercase drive letter `c:\` on Windows if required).
5. Verify cues appear in the subtitle timeline region without garbling, including beginning/end text and timing, then click `完了` / `Done`. Reopen the saved subtitle track after finishing; an auto-generated track is not proof the supplied `.srt` was saved.
6. In the wizard, click `次へ` / Next through Checks. On a saved video, verify the subtitle save and video visibility separately. A subtitle publication notice does not establish video visibility.

## 5. Step 4: Visibility (`公開設定`) & Durable Verification

1. Select only the user-approved radio (`非公開` / `限定公開` / `公開`; for `Draft`, close via `保存して終了` without publishing).
2. Click the primary submit button (`保存` / `公開` / `Save` / `Publish`).
3. Wait for save confirmation and complete file transfer, then reload `https://studio.youtube.com/channel/<channelId>/videos/upload` and read back `ytcp-video-row` entries:
   - `#video-title` text
   - `a#video-title` `href` (`/video/<id>/edit` -> `https://youtu.be/<id>`)
   - `.label-span` visibility label (`公開` / `限定公開` / `非公開`)
   - `.tablecell-date` publish/upload date; for scheduling, reopen the saved exact date/time and timezone rather than inferring them from a date-only row
4. For a batch, repeat steps 2–5 per video. Before an approved bulk visibility change, match the selected IDs and count to the verified revisions. Reload after completion and check each row. If the subtitle indicator disagrees, reopen the supplied language track and check cues before retrying.
5. For an approved playlist switch, capture the original entries including duplicates. After verifying all new videos are public, reload the viewer page and compare every ID in order. Date sorting can override insertion order. Use manual order for an approved fixed sequence. Stop before retiring old videos on any mismatch. Removing a playlist entry and deleting a video require distinct authorization.
6. Check incoming playlist, description and end-screen links. Hold old IDs until repaired or link loss is accepted. Obtain approval for changes outside the series. For authorized end-screen edits, search by ID in the visible picker. Wait for one stable result matching both ID and title. Ignore matches behind the picker. Stop before saving if unsure. Reopen to verify target, timing and neighboring elements.
7. Delete temporary Playwright MCP snapshot/console files created during the session so signed-in account data is not left behind in the workspace.

## 6. Empty Drafts, Retries and Later Edits

- Closing a large-file upload dialog early previously left a video ID and an "uploaded" row but no usable media. Require completed processing, a real nonzero duration consistent with the local MP4, and playable media. "Processing" is pending, not automatically broken; use bounded waits and report unresolved state.
- When a read-only Data API connection is already authorized, corroborate with `videos.list(part="status,contentDetails,processingDetails")`: require expected privacy/schedule, nonzero `contentDetails.duration`, successful processing and no failure/rejection. `P0D` alone while processing is not a deletion decision. Without API access, record the browser evidence and its limits rather than claiming API verification.
- Before retrying an interrupted upload, reconcile the local file/revision and remote video ID; do not create duplicate uploads from an ambiguous timeout. YouTube does not replace an existing video's body in place. A replacement needs a new upload and explicit approval for retiring/deleting the old one.
- Metadata helpers can overwrite visibility or clear schedules: read both before editing, compare after save/reload, and reassert only the approved state. Repeat final readback after the last title/description/caption change, not only after initial upload.
- Chapters must use actual final-MP4 scene starts, with SRT as an aid only after synchronization is established. Estimated narration duration can drift materially; never label estimated chapters as verified.
- For a multi-video run, keep a per-file revision/video-ID/result ledger and reconcile expected count against completed, pending and failed items. A partially successful batch is not a finished series.
