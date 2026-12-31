# YouTube Studio workflow

## 1. Bind the channel and the active editor

Use an authorized Studio session in a dedicated visible browser for interactive uploads. Honor any requirement to work in the background. If the next step needs activation, stop before taking focus. A dedicated profile can be reused when verified. Do not assume a port, extension or specific automation tool. Never attach to another session's editor, copy credentials or launch a second writer.

- Open [Studio](https://studio.youtube.com/) in an owned tab. Check the channel ID and visible channel name before each upload. One account may control several channels. An account switch needs authorization. A browser sync dialog can leave the editor hidden. Resolve it with the user before interacting.
- Leave sign-in, verification and challenges to the user. Inspect only the destination URL after handoff until clear of challenge and recovery screens. Recheck the channel and saved state before resuming.
- The labels and selectors below are examples. Confirm the live view, target ID and enabled control before each action. Serialize edits, preserve unrelated drafts and keep private snapshots out of project files.

## 2. Opening the Upload Dialog & Uploading `.mp4`

- Use Create → Upload videos from the verified channel. If using a saved Studio upload URL, recheck the channel and active upload dialog.
- Trigger the file picker via `ファイルを選択` / `Select files` (`#select-files-button button`), wait for the file chooser modal state, and then call the file upload tool **by itself** (never in parallel with other calls).
- Prefer a supported attachment on the verified input. If a file chooser requires a native app, verify both windows and the selected filename on return. Respect allowed file roots. On timeout inspect the current dialog and active transfers before retrying. Never simulate a submit with page scripts.

## 3. Step 1: Details (`詳細`)

Fill fields **one call at a time** (serial writes prevent contenteditable corruption):

1. **Title** (first `#textbox[contenteditable="true"]` inside `ytcp-uploads-dialog`, max 100 chars): write a clear, viewer-friendly title rather than an internal filename.
2. **Description** (second `#textbox[contenteditable="true"]`): include a concise opening summary, timestamped chapters starting at `0:00` (matching actual video scene starts), key highlights, official reference links, and relevant hashtags.
3. **Audience** — select only the confirmed setting. Check the saved choice and any disclosure required for this content.
4. **Video Language (CRITICAL for `.srt` upload)**:
   - Click `すべて表示` / `Show more` (`詳細設定を表示`).
   - Open `動画の言語` / `Video language` dropdown and pick the exact spoken language (e.g., `日本語`, `英語 (アメリカ合衆国)`).
   - When the subtitle action is disabled, check video language, permissions and processing first.
5. Read the generated `a[href*="youtu.be"]` link to identify the draft, not to prove transfer. Advancing wizard steps is allowed while bytes transfer, but do not close/navigate away until the file-body transfer is explicitly complete; upload completion, processing and checks are separate states.

## 4. Step 2: Video Elements (`動画の要素`) — Timed `.srt` Subtitles

1. Use `追加` / `Add` in Video Elements. For a saved video, match its ID and visibility, then open `字幕` / Subtitles. Check any existing manual track before replacing it.
2. In the correct language editor, choose `ファイルをアップロード` / Upload file. If automatic cues already occupy the editor, look under its `オプション` / Options. Scope the control to subtitles to avoid the thumbnail chooser.
3. Keep `タイムコードあり` / `With timing` selected and click `続行` / `Continue` alone to open the file chooser.
4. Attach the verified timed file once. A selected filename alone does not prove it was saved.
5. Inspect cue text and timing in the timeline, then save. After finishing, reopen the manual track. Compare every cue including line breaks, first and last times and the largest offset. If only samples were available, record the gap.
6. In the wizard, click `次へ` / Next through Checks. On a saved video, verify the subtitle save and video visibility separately. A subtitle publication notice does not establish video visibility.

## 5. Step 4: Visibility (`公開設定`) & Durable Verification

1. After the [release checks](publishing.md), select only the approved visibility or exact scheduled time. For a draft use Save and close after transfer completes. A draft is not a verified release.
2. Read the actual action label and selected state before submitting once. Stop if a public action is shown for a private or draft request.
3. Wait for save confirmation and complete file transfer, then reload `https://studio.youtube.com/channel/<channelId>/videos/upload` and read back `ytcp-video-row` entries:
   - `#video-title` text
   - `a#video-title` `href` (`/video/<id>/edit` -> `https://youtu.be/<id>`)
   - `.label-span` visibility label (`公開` / `限定公開` / `非公開`)
   - `.tablecell-date` publish/upload date; for scheduling, reopen the saved exact date/time and timezone rather than inferring them from a date-only row
4. For a batch, repeat steps 2–5 per video. Before an approved bulk visibility change, match the selected IDs and count to the verified revisions. Reload after completion and check each row. If the subtitle indicator disagrees, reopen the supplied language track and check cues before retrying.
5. Verify [playlists, end screens and incoming links](series.md) separately. Remove only your own temporary browser logs and captures after verification.

## 6. Empty Drafts, Retries and Later Edits

- Closing a large-file upload dialog early previously left a video ID and an "uploaded" row but no usable media. Require completed processing, a real nonzero duration consistent with the local MP4, and playable media. "Processing" is pending, not automatically broken; use bounded waits and report unresolved state.
- When a read-only Data API connection is already authorized, corroborate with `videos.list(part="status,contentDetails,processingDetails")`: require expected privacy/schedule, nonzero `contentDetails.duration`, successful processing and no failure/rejection. `P0D` alone while processing is not a deletion decision. Without API access, record the browser evidence and its limits rather than claiming API verification.
- Before retrying an interrupted upload, reconcile the local file/revision and remote video ID; do not create duplicate uploads from an ambiguous timeout. YouTube does not replace an existing video's body in place. A replacement needs a new upload and explicit approval for retiring/deleting the old one.
- Metadata helpers can overwrite visibility or clear schedules: read both before editing, compare after save/reload, and reassert only the approved state. Repeat final readback after the last title/description/caption change, not only after initial upload.
- Chapters must use actual final-MP4 scene starts, with SRT as an aid only after synchronization is established. Estimated narration duration can drift materially; never label estimated chapters as verified.
- For a multi-video run, keep a per-file revision/video-ID/result ledger and reconcile expected count against completed, pending and failed items. A partially successful batch is not a finished series.
