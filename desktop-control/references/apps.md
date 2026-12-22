# Disposable Windows app checks

Use `desktop.py app` only for a trusted, reviewed Windows GUI that can run
as a fresh, disposable instance with synthetic content. Follow SKILL.md and
[local sessions](sessions.md) first. Confirm the executable, startup behavior,
scope, allowed capture and effects. Do not use an app that might forward
to a running instance, restore private data, require sign-in or elevation,
prompt for consent, modify persistent settings, or reach production.
Never attach to a live window or debugging endpoint. A private desktop
does not isolate credentials, files, settings, clipboard, or network.
An empty profile does not guarantee that an app will respect it.

Use a new private output directory on each run. Run doctor first. Esc and
`desktop.py stop` cancel a run. Only one test can hold the lock; if busy,
wait for the existing job to finish and check status. On refusal, failed
assertion, authentication, window change, or an unknown outcome, stop.
No global input or activation fallback. Do not submit chats or share data.

## Choose the route

- Auto recognizes Code.exe, Code - Insiders.exe and VSCodium (Codium.exe)
  as VS Code candidates. Only VS Code desktop has been tested.
- An adjacent resources/app.asar suggests Electron. Confirm the application
  honors --user-data-dir, uses a unique profile lock, and supports an
  ephemeral IPv4 loopback debugging port. Otherwise stop. Supply a reviewed
  exact local renderer URL without query or fragment, not a website. Use
  --mode electron for reviewed unpacked applications. No remote webpages.
- Other EXEs use Windows UI Automation (UIA). Unsupported controls,
  protected widgets, duplicate selectors and blank frames may block the
  task. For specialized rendering see [WPF/WinForms](dotnet.md).
- System Python 3.10+ x64, Windows interactive session. Electron checks
  additionally need a trusted Node.js with built-in WebSocket (tested with
  Node 22.15). Check the resolved binary before use. No npm install.

## Commands

Set $cli to the installed scripts/desktop.py and $py to the Python path.
Use the installed Code.exe and node.exe full paths for $code and $node.

```powershell
& $py -I -B $cli doctor
$flags = @('--trusted-disposable','--allow-capture')
& $py -I -B $cli app @flags --exe $code --node $node --out review-code --action search --action explorer --action copilotMenu
```

The VS Code route uses a synthetic text fixture, English UI, disposable
profile and separate extensions folder. It locates one renderer owned by
the launched application and checks state after each action. Commands
are limited to search, explorer, copilotMenu and chat. Menu or chat must
be last. A chat request opens the UI only. Never claim a response from
menu or panel visibility. An authentication or dialog stop is not success.

For a reviewed local Electron renderer, omit --click and --expect for
discovery. Permit a single reversible action with a unique visible text
target and newly visible text as its postcondition. The URL must stay
unchanged. Do not use this for save, upload, sign-in, or other side effects.

```powershell
& $py -I -B $cli app @flags --exe $exe --node $node --url $localRenderer --out menu-test --click 'ファイル' --expect '開く'
```

For a native app, start with read-only discovery. Pass --arg separately
for each reviewed startup argument. Only a reviewable plan with explicit
grants and a pinned title can perform actions. See [action format](sessions.md).
Selectors in inspection.json are hints, not permissions. Duplicated IDs
are excluded from the screenshot geometry; resolve targets independently.

```powershell
& $py -I -B $cli app @flags --exe $exe --out inventory
& $py -I -B $cli app @flags --exe $exe --title $title --out replay --plan $plan --allow 'main:toggle:Notify'
```

## Evidence

Require exit 0, ok, separate, samples, closed, exited, zero forced_exits
and foreground_hits in run.json. Verify inspection.json, actions.json if
present and the actual numbered PNGs. Controls and titles can be sensitive.
Native screenshots cover the client area and can omit menus and dialogs.
Keep local evidence private. The optional image check requires a trusted
Tesseract executable with the language pack installed. It searches a
hash-verified frame and returns a rectangle for review. It never clicks.
Exit 3 means missing, ambiguous or low-confidence evidence.

```powershell
& $py -I -B $cli image-check --run review-code --frame 3 --ocr $tesseract --find 'Open Chat'
```

## Installed editor walkthroughs

Keep the desktop app and web edition distinct. For example, a VS Code
desktop demonstration needs an owned isolated window. The disposable
adapter checks its own loopback listener and renderer and saves PNGs.
Keep workspace trust on. Do not enable a debugger for a personal profile.
For sign-in or chat use the dedicated lab rules. A terminal, menu or a
fixed click position is insufficient evidence of a panel response.

Use short reviewed steps, stable selectors and bounded readiness checks.
Record viewport, language and which assets were reused. Preserve approved
synthetic prompts privately. Never replay uncertain sends or approve dialogs
automatically. Stop on account or permission prompts. Verify the saved PNG
after the writer finishes and inspect for inherited files, session names
or other identifying content before sharing. Clean up only named test files.
