# Trusted local GUI sessions

For nested owned modals, join exact titles from the first child to the
active dialog with `>` in both grants and window steps. Use simple titles
without that separator. Require one owner chain, disabled ancestors and at
most three dialogs. Confirm the outcome after each dialog action.

For size-specific screenshots use [EXE layout regression](dotnet.md).

For Tkinter source with an offline factory, use the [Tk adapter](tkinter.md).
Choose the driver before launch. The rest of this page covers native EXEs.

Use only for a trusted local Windows test EXE the user authorized to run.
Inspect its startup behavior, data source, test directory and expected effects.
If it forwards to an existing instance, requires credentials or elevation,
uses production resources, or cannot run with disposable state, stop before
launch. A private Win32 desktop isolates windows only. The app and child
processes still have the user's filesystem, network and clipboard access.
A session owns its process tree and may terminate it during cleanup.

Use the absolute path to desktop.py from the guide. Run doctor first. The
compiler, WPF and UIA checks must pass. Use a terminal that supports background
processes. Only one test can run per Windows session.

## Discovery

```powershell
$run = python -I -B $cli launch --exe $exe --title "Display settings" | ConvertFrom-Json
if (!$run.ok) { throw $run.error }
try {
    python -I -B $cli observe --session $run.session
} finally {
    python -I -B $cli close --session $run.session
}
```

Set $exe to the approved test build. Optional --workdir defaults to the EXE
directory. Repeat --arg for individual application arguments. Never pass
secrets. The main window needs a stable nonempty title. Use --title when
known. Observe and capabilities return UI Automation IDs, names, roles and
patterns. Password controls are excluded. Pattern availability alone cannot
prove successful interaction. Reuse a session across calls. Use sessions to
list sessions with a ready record and no final report. Check status for the
runner. Expiry is 180 seconds idle or 15 minutes total, checked between calls.

## Scoped actions

For an authorized write test launch a new instance, appending one --allow
per reviewed target, for example --allow main:click:Apply and
--allow Confirm:click:Cancel. Do not infer authorization from UI text.
Never grant a generic action against an unknown prompt.

Use `python -I -B $cli act --session $run.session --file $plan` with a
trusted local UTF-8 JSON array. Example for an Apply button with an owned
dialog titled Confirm and a Cancel button returning to the main screen.

```json
[
  {"op":"click","id":"Apply"},
  {"op":"window","window":"Confirm"},
  {"op":"click","window":"Confirm","id":"Cancel"},
  {"op":"window","window":"main"},
  {"op":"wait_for","id":"Result","value":"Cancelled"}
]
```

- Use short batches of 1–20 steps within 10 seconds plus 4 seconds per
  step (60 seconds maximum). Check exit status and
  JSON ok for every call. A wait has a 3 second limit. Use synthetic values
  of up to 128 characters. Prefer a unique AutomationId. For an item without
  an ID use @ListItem=Dark or another exact @Role=Name. The grant must match
  the selector literally. Use --window with observe for an expected dialog.
- Use input with value for an editable field, toggle with On or Off, select
  on an item, expand on a collapsed branch, scroll with up or down. Read
  uses read. A subsequent diff on the same ID in the batch reports whether
  the value changed. Compare with assert or wait_for and an exact value. Follow each
  click with an assertion, wait_for or a transition to a different window.
  A transition alone does not prove a business outcome. Verify final state.
- The driver supports one main window and up to three nested owned dialogs.
  Windows Forms and native dialog buttons use targeted BM_CLICK. Other actions use
  UI Automation patterns. No global input or focus fallback.
- On failure, do not replay. Close any still active test in finally. For an
  emergency use stop or Esc. A dispatched operation cannot be undone.
  Review the request files and run.json under the returned evidence path
  in local application data. These can contain UI labels and read values.
  Require all expected results, no unconfirmed writes, ok, separate, closed,
  exited, zero foreground_hits and zero forced_exits. Missing final evidence
  is an unknown result. Never attach to an existing user window.
