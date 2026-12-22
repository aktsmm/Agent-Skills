# Route a Windows check

Use the installed scripts/desktop.py via Python 3.10+ x64 with -I -B.
Run doctor first. CLI only. Use trusted absolute binary paths and a fresh
private output directory per invocation. Resolve the user's requested
surface before selecting evidence. Website tasks belong in browser automation.

| Goal | Route | Evidence |
| --- | --- | --- |
| Existing window capabilities | inspect | UI Automation (UIA) counts, possible patterns, unknowns |
| Current window appearance | capture | PrintWindow client pixels and SHA-256 |
| Authorized app interactions | act | verified input, button outcome and selected tab |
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
known process ID. Never pick the first, largest or last active window.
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

## Window actions and image privacy

For ordinary signed-in windows, use --live --title with the exact title on inspect and act. Read result.controls. For a disposable lab --dedicated-test remains compatible. Bind the process, document/account and requested effect before writing. Work in place only on a stable, unattended target. Never copy authentication, change focus, use global keys or assume that saving a draft allows sending. Stop on user edits, prompts, denial or uncertain dispatch. Only use background-safe actions. Prefer an authorized service or application interface for an existing nonempty document or if a title will change.

With several windows, an exact unique title can narrow live discovery. If scope is own_process_only, the inventory excludes other processes. Only use identified controls in the bound process with independent same-process readback. Never infer a match in an excluded renderer. Saved pixels and visual clicks still require a complete tree. Use the supported app or browser interface for embedded content.

First inspect with --live --title and no --read-id. Reuse the exact returned --binding for the next request. On a bound --live inspect or act, repeat --read-id ID for requested short, nonsensitive Text values only. Read result.readback, including a receipt after a save. For visual_candidate_requires_reference with no Invoke and a trusted design digest, use --visual-button ID SHA256 with the button plan below. No full screenshot needed. On low_detail inspect the UIA status instead. Never repeat the write just to get evidence.

Check the host can run the tool first. A denied shell in unattended mode needs normal approval and gives no evidence about app support. Diagnose missing runtimes, disconnected sessions and unsupported control types separately.

Use a local UTF-8 JSON action object or an array of up to eight actions. A PowerShell pipeline can unwrap a single step. Both forms use identical checks. Example:

```json
[
  {"op":"input","id":"Entry","value":"日本語テスト"},
  {"op":"button","id":"Apply","check":"Result","expect":"Done"},
  {"op":"tab","id":"@Review"}
]
```

```powershell
& $py -I -B $cli route --exe $exe --binding $binding --goal act --live --title $title --plan $plan --grant input:Entry --grant button:Apply --grant tab:@Review --out actions
```

Match the exact operation and selector in each grant. Use an AutomationId
for an editable field and status text. Ordinary input requires an empty field. For an explicitly requested live replacement use {"op":"input","id":"Entry","expected":"old","value":"new"} and --grant replace:Entry instead of input:Entry. Require the exact known, nonsensitive current value and check it again immediately before setting. A mismatch stops the plan. Keep the plan private. A UIA change does not prove a durable save. A button or tab can also use
@ followed by an exact unique accessible name. Selection is scoped to the
expected role. Check input readback, changed status text and tab selection.
WinForms native buttons receive BM_CLICK. Other buttons require Invoke.
Inputs use Value, tabs use SelectionItem. There is no simulated global
typing, automatic retry, or automatic undo. Read result.steps and pending.
Earlier steps can persist after a later failure. Review the window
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

For a custom direct child without Invoke, use a single button step with --visual-button ID SHA256, exact ID grant, independent text assertion and authorization for client pixel inspection and the center action. Use a stable, reviewed component in a bound live window or an isolated lab. The expected lowercase SHA-256 comes from an independent trusted reference of the child client image, width and height as two little-endian 32-bit integers followed by row-major RGB bytes. Never learn the expected digest from the unknown live target. Use a nonuniform client at most 512 by 256 pixels whose center is the approved action. Two current PrintWindow samples must match. Pixels stay in memory. A mismatch stops. Do not use pixel matching alone for external submissions.

Only one client-center click is posted to the validated child. Require visual_child and verified status in the result. Any pending action, unexpected change, missing state, unsafe tree or timeout stops the operation. Do not resend or change controllers.

## Portable steps

An array or a single object containing a steps array also accepts
`{"action":"fill","target":"Entry","value":"text"}`,
`{"action":"click","target":"Apply","check":"Result","expect":"Saved"}`
and `{"action":"tab","target":"@Review"}`. Targets are native selectors.
A live replacement needs prior and a replace grant. The same independent
grants, step limits, binding and postconditions apply to both formats.
Keep the private run record locally. Return only verified step counts,
requested readback and any failed or uncertain step to the caller.
