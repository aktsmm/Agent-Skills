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
5. Wait until upload/processing status shows checks complete (or read the generated `a[href*="youtu.be"]` link) and click `次へ` / `Next`.

## 4. Step 2: Video Elements (`動画の要素`) — Timed `.srt` Subtitles

1. Click `#subtitles-button` -> `追加` / `Add`.
2. In the subtitles modal, click `ファイルをアップロード` / `Upload file`.
3. Keep `タイムコードあり` / `With timing` selected and click `続行` / `Continue` alone to open the file chooser.
4. Call file upload alone with the `.srt` path (lowercase drive letter `c:\` on Windows if required).
5. Wait 2 seconds, verify cues appear in the subtitle timeline region without garbling, and click `完了` / `Done`.
6. Click `次へ` / `Next` through Step 3 (`チェック` / `Checks`).

## 5. Step 4: Visibility (`公開設定`) & Durable Verification

1. Select only the user-approved radio (`非公開` / `限定公開` / `公開`; for `Draft`, close via `保存して終了` without publishing).
2. Click the primary submit button (`保存` / `公開` / `Save` / `Publish`).
3. Wait 3 seconds, then navigate to `https://studio.youtube.com/channel/<channelId>/videos/upload` and read back `ytcp-video-row` entries:
   - `#video-title` text
   - `a#video-title` `href` (`/video/<id>/edit` -> `https://youtu.be/<id>`)
   - `.label-span` visibility label (`公開` / `限定公開` / `非公開`)
   - `.tablecell-date` publish/upload date
4. For multi-video uploads (e.g., Japanese + English pair), repeat steps 2–5 per video and confirm all rows appear in the Content table.
5. Delete temporary Playwright MCP snapshot/console files created during the session so signed-in account data is not left behind in the workspace.
