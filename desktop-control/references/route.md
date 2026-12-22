# Route a Windows check

Use the installed scripts/desktop.py via Python 3.10+ x64 with -I -B.
Run doctor first. CLI only. Use trusted absolute binary paths and a fresh
private output directory per invocation. Resolve the user's requested
surface before selecting evidence. Website tasks belong in browser automation.

| Goal | Route | Evidence |
| --- | --- | --- |
| Existing window capabilities | inspect | UI Automation (UIA) counts, possible patterns, unknowns |
| Current window appearance | capture | PrintWindow client pixels and SHA-256 |
| Dedicated test interactions | act | verified input, button outcome and selected tab |
| Reversible test checkbox | toggle | UIA state, optionally three frames |
| Binary version | version | gh CLI or Win32 version resource without launching an unknown binary |
| GitHub account readiness | account | authenticated GET /user through gh, returning only account type |
| Same service result with pixels | account + capture | isolated VS Code pseudoterminal running gh, stdout and OCR |

There is no arbitrary command, endpoint or cross-account fallback. Treat
applications as unverified until the requested action succeeds. A service
result cannot establish GUI login, entitlement or rendered behavior.

## Existing window

Use only the named, authorized application. Discovery reads process identity
and UIA capabilities without collecting document text or titles in the report.
A single unambiguous background window is inspected automatically. If
multiple windows exist, resolve one by independent evidence such as the
known test process ID. Never pick the first, largest or last active window.
If unresolved, stop. A binding combines PID, HWND and process start time.
Reinspect after restarts. Foreground, disabled and minimized targets block
the operation. Do not restore, focus, move or close them.

```powershell
& $py -I -B $cli route --exe $exe --out discovery
& $py -I -B $cli route --exe $exe --binding $binding --out selected
& $py -I -B $cli route --exe $exe --binding $binding --goal capture --allow-capture --probe-pixels --out availability
```

For actual images, omit --probe-pixels only with permission for the full
client area. The probe checks color variation in memory and discards pixels.
A valid PNG may still be stale, incomplete or protected. Review the actual
file and compare with expected content. Never use screen-wide fallback.
Keep screenshots local, including title bars and notifications.

## Test actions and image privacy

Only write to an explicitly authorized disposable test window with a known
exact title. Never use act on ordinary work windows. Use synthetic data,
no account fields or externally visible actions. For a known test instance
inspect with --dedicated-test --title $title to see eligible unique IDs
in test_controls. These IDs may be sensitive. Inspect without those flags
for counts only. An app name or pattern count never grants permission.

Use a local UTF-8 JSON array with at most eight actions. Example:

```json
[
  {"op":"input","id":"Entry","value":"日本語テスト"},
  {"op":"button","id":"Apply","check":"Result","expect":"Done"},
  {"op":"tab","id":"@Review"}
]
```

```powershell
& $py -I -B $cli route --exe $exe --binding $binding --goal act --dedicated-test --title $title --plan $plan --grant input:Entry --grant button:Apply --grant tab:@Review --out actions
```

Match the exact operation and selector in each grant. Use an AutomationId
for an empty editable field and status text. A button or tab can also use
@ followed by an exact unique accessible name. Selection is scoped to the
expected role. Check input readback, changed status text and tab selection.
WinForms native buttons receive BM_CLICK. Other buttons require Invoke.
Inputs use Value, tabs use SelectionItem. There is no simulated global
typing, automatic retry, or automatic undo. Read result.steps and pending.
Earlier steps can persist after a later failure. Review the test window
before reusing it. Keep plans private. Values are omitted from reports.

For route capture, toggle or act with --allow-capture, optionally add:

```powershell
--crop 10,5,510,285 --mask-id Private --mask 260,195,205,35
```

Coordinates are x,y,width,height in client pixels BEFORE cropping. Explicit
masks are repeatable. Apply opaque black masks in memory before cropping
and writing any PNG. Missing mask targets, invalid rectangles, password
controls, incomplete trees or changed mask geometry stop the operation.
Edit and Document regions are masked automatically, as are UIA labels
matching common email, phone or sensitive text hints. These heuristics can
miss names, custom rendering, images, notifications and changes between
frames. Use a minimal known-safe region with explicit masks and review
the pixels privately. If uncertain use --probe-pixels with capture instead.
These options apply only to route window evidence. Other capture paths,
including lab, have their own policies and require approved content.

## Reversible checkbox

Use toggle only with an explicitly approved two-state checkbox and unique ID.
Do not touch preferences, user documents, external effects or security
settings. Confirm that changing the state and restoring it are both safe.
The operation checks Off, On, Off. WinForms buttons use a targeted native
message, other checkboxes use UIA. The driver chooses before dispatch.
A pattern alone is not proof the action will work.

```powershell
& $py -I -B $cli route --exe $exe --binding $binding --goal toggle --dedicated-test --title $title --toggle-id $id --allow-capture --out evidence
```

Read run.json. Require ok, expected route, zero foreground_hits, samples,
on and restored for toggles. Check exact_restore and the actual frames
when requested. A blocked or ambiguous inspect can complete successfully
with no action. Missing patterns may reflect provider or process boundaries.
Esc or desktop.py stop cancels. Stop on permission prompts, focus change,
timeout, app mismatch or error. An interrupted operation might have changed
state. Report it as uncertain and never repeat it automatically. Existing
windows remain open.

## Authenticated service

Use only for an authorized read of the current GitHub CLI account on
github.com. Use the trusted installed gh.exe, no credential exports or
prompts. Version checks are local. External requests require --allow-api.

```powershell
& $py -I -B $cli route --exe $gh --goal version --out local
& $py -I -B $cli route --exe $gh --goal account --allow-api --out service
```

For a visual check use a [dedicated lab](lab.md) with a blank, closed Code
profile, English Tesseract and the following command instead of the direct
request. Run prepare only for a new lab. The extension displays the fixed
command and the actual filtered stdout. The GitHub CLI owns authentication.
No VS Code sign-in or Copilot Chat is tested by this command.

```powershell
& $py -I -B $cli lab prepare --exe $code --name gh-check
& $py -I -B $cli route --exe $gh --goal account --allow-api --allow-capture --terminal $code --name gh-check --ocr $ocr --out service-image
```

Verify dispatch, account_type, hashes, closed, exited and zero forced_exits
and foreground_hits. A failure cannot authorize retry through another route.

## Pre-dispatch recovery

For an authorized new test process, add `--wait-pid PID --wait-ready 15` to dedicated inspect with the exact title. Only the launched PID is eligible. A deadline (1–30 seconds), cancellation or process exit stops discovery. Require a fresh binding and safe inventory before any action.

For an isolated synthetic control with no UIA button pattern, one button step may additionally receive `--visual-button ID SHA256`. Require explicit permission for client pixel inspection and the specific action, plus the normal dedicated binding, title, stable button ID grant and independent status assertion. The direct child must have a unique UIA ID, Pane or Custom role, own HWND and no Invoke. Prefer the supported control route when available. This extension never runs on the active input desktop.

Use only a reviewed fixed-size fixture on a DesktopControl_ desktop with a 32-hex suffix. The expected lowercase SHA-256 comes from an independent trusted reference of the child client image, width and height as two little-endian 32-bit integers followed by row-major RGB bytes. Never learn the expected digest from the unknown live target. Use a nonuniform client at most 512 by 256 pixels whose center is the approved action. Two current PrintWindow samples must match. Pixels stay in memory. A mismatch stops. No general OCR, live user windows, financial actions or external submissions.

Only one client-center click is posted to the validated child. Require visual_child and verified status in the result. Any pending action, unexpected change, missing state, unsafe tree or timeout stops the operation. Do not resend or change controllers.
