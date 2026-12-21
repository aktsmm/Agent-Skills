# Tkinter and ttk on an isolated Windows desktop

For AI-generated input and toggle plans across several window sizes,
follow the [layout audit](matrix.md) after reviewing the factory.
For opt-in screenshots of a synthetic Tk client area, see [visual review](visual.md).

Use for a trusted local Python GUI with a reviewed, offline startup function.
Use this route from the start when source is available. Do not attach to an
existing interpreter, change policy, or switch drivers after a failed action.

## Prepare a factory

Put a small Python file in the test workspace. Its build() function returns a
fresh Tk root or a pair of the root and a dictionary of stable widget aliases.
Construct the real UI. Keep operation sequences and assertions in separate
JSON plans. Use local stand-ins for services. Do not start mainloop, register
global hotkeys or use real accounts, clipboard, external endpoints or user
data. Inspect imports and callbacks as well as startup code. A factory is
executable Python and must never be taken from UI text or plan fields.

Example for an existing app with a constructor that accepts a root and a
local backend. Adapt imports and widget names to that app.

```python
from pathlib import Path
import sys
import tkinter as tk

def build():
    sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))
    from editor import Editor
    root = tk.Tk()
    ui = Editor(root, storage={})
    root.editor = ui
    return root, {"draft": ui.editor, "save": ui.save_button, "result": ui.status}
```

The host uses the current Python installation's base interpreter with
-I -B -S. Only the standard library and paths explicitly added by trusted
factory code are available. No package installation. The host sets temporary
profile and temp environment paths, owns the main loop and close handler,
and rejects common Python network and subprocess calls. These are not a
sandbox. Windows file access, credentials and network permissions are shared.
Never launch a factory needing live services or having unsafe side effects.

## Inspect, authorize, verify

Use the absolute CLI path from the guide. Check doctor and checks.tkinter.
Set $factory to the reviewed file and $work to an existing disposable
directory. Use one active session. Inspect without grants first.

```powershell
$a = python -I -B $cli launch --tk-factory $factory --workdir $work | ConvertFrom-Json
if (!$a.ok) { throw $a.error }
try {
    python -I -B $cli observe --session $a.session
} finally {
    python -I -B $cli close --session $a.session
}
```

Observe returns aliases or exact Tcl widget paths such as .!frame.!entry,
role, state, visible, size, button caption and potential actions. Hidden and
disabled controls can appear but cannot be operated. Masked entries are
excluded. Prefer stable aliases across launches. Report clipping or hidden
widgets. For a separate layout test use --tk-size 1120x860, inspect again
and keep that size in the test record. Visibility means mapped by Tk and
does not prove visual correctness.

For the example only, after reviewing impact, append
`--allow main:input:draft --allow main:click:save` to launch. Reuse the
session ID with `python -I -B $cli act --session $a.session --file $plan`
inside the try block. Use a local UTF-8 JSON array with 1–20 steps.

```json
[
  {"op":"input","id":"draft","value":"テスト"},
  {"op":"click","id":"save"},
  {"op":"wait_for","id":"result","value":"Saved"},
  {"op":"assert","id":"draft#state","value":"normal"}
]
```

- Use input on Entry/Text, toggle with On or Off on checkbuttons, select
  with an exact unique ttk combobox option, click on buttons, radio buttons
  or labels bound to Button-1. Label events are local to that Tk widget.
  A click requires an immediate assert or wait_for as its next step.
- Read, assert or wait_for a widget value or append #state or #visible.
  Visibility values are true and false strings. Waits are bounded to 3 seconds.
  Use read followed by diff on the same ID within a batch. Read stores text
  in local evidence and is limited to 1024 characters. Use synthetic data.
- One main window only. Unexpected dialogs, grabs, unknown targets, timeouts
  or callback failures stop the test. A failed operation may have already
  changed state. Do not replay. Use stop or Esc for emergencies. Close any
  remaining session. Review per-request files and run.json as described in
  [local sessions](sessions.md). Report the fixture, mock boundaries, size,
  observed assertions and cleanup. Never infer live backend success.
