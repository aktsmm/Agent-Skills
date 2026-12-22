# Dedicated Windows test profiles

Use only for an explicitly requested authenticated app check. A trusted
operator must approve the test account and synthetic send. Never copy
profiles or secrets, enable sync, automate consent, use a live window,
or start a sign-in flow on the operator's desktop. This CLI is local only.
Use an empty profile even for the CLI route. Keep accounts and output
under operator control. Windows desktop isolation shares the OS account.
No debug port is opened by this driver.

Use the same Python and CLI as [app checks](apps.md). Choose trusted
absolute paths to Code.exe and Tesseract with English data. Close the
dedicated instance before running. Run doctor first.

```powershell
$lab = @('--name','chat-qa','--exe',$code)
$read = @('--allow-capture','--ocr',$ocr)
& $py -I -B $cli lab prepare @lab
& $py -I -B $cli lab check @lab @read --out readiness
& $py -I -B $cli lab ask @lab @read --allow-send --out chat-test
```

Prepare creates a new profile in %LOCALAPPDATA%\DesktopControl\Labs.
For the built-in Chat route the operator launches the printed argument
list once, signs in to GitHub Copilot, leaves sync disabled, opens an
empty Chat, and closes that window. No workspace, documents, third-party
extensions or unrelated conversations. The temporary extension checks
for one GitHub account via getAccounts and invokes VS Code chat commands.
Account presence alone does not establish entitlement. Run ask only after
a successful check and manual review of the empty Chat screenshot.
Direct signed-in Chat is experimental until verified on that installation.

For an independently authorized Copilot CLI, use a separate blank profile
and an installed copilot.exe. The extension runs one prompt via execFile,
showing the query and actual numeric stdout in a VS Code pseudoterminal.
This proves CLI behavior only. Omit --allow-send for a display check.

```powershell
& $py -I -B $cli lab prepare --name cli-qa --exe $code
& $py -I -B $cli lab terminal --name cli-qa --exe $code @read --copilot $copilot --allow-send --out cli-test
```

Each send asks one random arithmetic question. Require dispatch verified,
matching answer and question on the final PNG, correct sum, and cli_answer
for terminal runs. Inspect hashes, separate, closed, exited, samples,
foreground_hits and forced_exits as for app checks. Never auto-retry after
request.json appears. Esc or desktop.py stop cannot recall a sent request.
Stop on a prompt, uncertain dispatch, error or unreadable frame. OCR can
miss prompts and misread digits. Review pixels before making claims.

For other trusted packaged Electron applications first independently
verify that --user-data-dir isolates the app and prevents single-instance
forwarding. Only then opt in. This adapter checks a visible label and
captures the client area. It never sends or clicks. Do not use with private
content, privileged prompts, or startup side effects.

```powershell
$other = @('--name','diagram-qa','--exe',$draw,'--reviewed-electron')
& $py -I -B $cli lab prepare @other
& $py -I -B $cli lab check @other @read --out diagram --expect Diagram
```

Treat screenshots, profile and CLI history as private. When retiring a
profile, have its operator sign out and remove only its dedicated folder.
