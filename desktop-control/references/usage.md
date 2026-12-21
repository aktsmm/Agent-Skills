## Local Windows runner

Use 64-bit Python 3.10+ on interactive x64 Windows with .NET Framework 4.x
compiler, WPF and UI Automation. No pip dependencies. Doctor checks file
presence. The first actual test also checks compilation and desktop access.
7-Zip File Manager is optional and must be installed under Program Files.
Do not install missing software during a test.

Pass one command below to the Python entry point shown in the guide.

- doctor checks prerequisites. list-apps enumerates process information
  locally. Only use it when the user requests an inventory.
- observe TARGET reports capabilities and initial state in a fresh instance.
- run-plan TARGET uses [charmap](../assets/charmap.json),
  [7zfm](../assets/7zFM.json) or [wpf](../assets/register.json).
  The 7-Zip test selects rows in a temporary folder with three test files.
- run-plan TARGET --dry-run can still build and launch an application.
  It skips writes. For --file PATH review a trusted local UTF-8 JSON plan
  first. Start with the corresponding template, keep its app and isolated
  mode, use 1–20 steps, at most 32 KiB and 64 characters per string.
  Keep writes and matching assertions together. Use Text for charmap input,
  Selected for 7zfm rows 0 or 2, and the supplied WPF control IDs only.
  Include expect_id on clicks. Never supply executable paths or shell code.
- status checks for an active runner. From another terminal use stop to
  signal the active test in this Windows session, or press Esc during
  execution. Wait for the original process to finish. A stop signal alone
  does not confirm cleanup. A busy result means leave the other test alone.

Local evidence under .desktop-control/RUN_ID can contain test inputs.
Inspect it locally and keep it out of version control. On failure retain
available evidence, report the failed step and any forced exits, and wait
for the cause to be resolved. Never close unrelated processes. A separate
desktop isolates UI interaction only. It shares user permissions and files.
Zero sampled focus hits cannot rule out every transient focus change.
