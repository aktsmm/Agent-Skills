# Troubleshooting

Common issues and solutions for VS Code extension development.

## Installation Versus Navigation

- Clarify what is missing: the browser's Install handoff, the Extensions search result, the installed extension, or an Activity Bar icon. These are separate paths; an installed extension need not contribute a sidebar.
- For a browser handoff, compare the registered `vscode:` handler and the process that received `--open-url` with the intended VS Code executable/profile. Multiple installed, portable or test builds can route to a different window. Do not close shared windows or change associations without approval.
- For an empty `@id:<publisher>.<name>` result, compare the public gallery's exact-ID response, engine/platform compatibility and the running build's gallery/resource endpoints. A working public page or one CDN's 404 does not establish the search failure's cause without matching request/log evidence.
- With installation approval, use the intended build's CLI to install the extension ID, then confirm that exact ID/version using its `--list-extensions --show-versions` and the same profile. A successful CLI install proves that route, not that search or the browser handoff was repaired. Never trigger real extension tasks merely to test installation.
- For a missing Activity Bar icon, inspect view-container contributions, packaged SVG and saved view placement; see [TreeView](treeview.md). Avoid reinstalling or resetting unrelated UI when the entry point was never contributed.

## Extension Not Loading

- Since VS Code 1.74, contributed commands/views/languages activate implicitly; add `activationEvents` only for other triggers (for example `onStartupFinished`, `workspaceContains:`). Avoid `"*"`.
- Works in dev but not installed: check `.vscodeignore` and that `out/` is included.
- Command not found / fails: IDs must match between package.json and `registerCommand()`; on `engines.vscode` < 1.74 add `onCommand:<id>`; otherwise check `activate()` errors in the Extension Host log.
- Shortcut does nothing: `when` clause too restrictive or conflicting binding (Ctrl+K Ctrl+S to search the key combination).

Prefer Output Channel logs for extension diagnostics. Use **Help** → **Toggle Developer Tools** → **Console** only for temporary investigation or webview/runtime errors that are not reaching your logger.


| Symptom                                                          | Cause                                               | Solution                                                                                                |
| ---------------------------------------------------------------- | --------------------------------------------------- | ------------------------------------------------------------------------------------------------------- |
| VSIX too large (100MB+)                                          | `node_modules` shipped, incl. a huge transitive dep | Exclude `node_modules/**` in `.vscodeignore` when `out/` needs no external runtime packages (see below) |
| Files missing in VSIX                                            | Over-aggressive ignore                              | Use `npx @vscode/vsce ls` to check                                                                      |
| Listing icon missing                                             | Missing PNG or incorrect manifest path              | Check the top-level icon and packaged PNG                                                               |
| Activity Bar entry missing                                       | Missing container, SVG or hidden/relocated view     | Check viewsContainers.activitybar, views[containerId], packaged SVG and saved view placement            |
| `End of central directory record signature not found` on install | Truncated / corrupt VSIX (build interrupted)        | Re-run `vsce package`; verify with `code --install-extension <vsix> --force` before publish             |
| Published version never arrives                                  | Extension pinned by a VSIX or `@version` install    | [Publishing](publishing.md#marketplace-propagation-notes)                                               |

### Inspect VSIX Contents

Use `npx @vscode/vsce ls` for the pre-package view and open the built VSIX as a ZIP to list every entry. Whether `node_modules/**` can be excluded, the ZIP enumeration snippet and the size-regression check are owned by [Publishing](publishing.md#judging-node_modules-exclusion). Block the build if temp runner scripts (`_*.ps1`), logs, or stray `*.vsix` leaked in.

## Publishing Errors

See [Publishing → Common Errors](publishing.md#common-errors).

## Runtime Errors

- "Cannot find module": dependency not bundled; put it in `dependencies` (not `devDependencies`) or bundle. API undefined: `engines.vscode` older than the API used.
- `CancellationToken.None` does not exist in the VS Code API (assumed from other SDKs): create and dispose a `CancellationTokenSource` and pass its `token`.

### Persistent State Across Windows

When an extension mirrors state between a file and `globalState`, treat persistence as one invariant rather than separate patches:

- replace file snapshots atomically with same-directory temporary write/sync/rename;
- write payload before revision metadata and serialize foreground saves with mirrors per destination;
- use a proven heartbeat/stale-aware cross-process lock, then re-read revision inside the lock before writing;
- on revision conflict, reload the winning snapshot and ask the user to retry instead of merging deletes heuristically;
- do not timeout an uncancellable `globalState.update()` and release the lock while that write can still land later.

Test empty/corrupt/meta-less snapshots, valid revision-backed empty deletes, mirror failure ordering, stale-window conflicts, lock recovery, and failed atomic replacement preserving the previous target.

### Check VS Code API Version

Do not assume the installed editor version exists as an `@types/vscode` package. Stable/preview editor builds can be ahead of the npm type release and `npm install` then fails with `ETARGET`. Check `npm view @types/vscode version`, use the newest published types that contain the APIs you need, and set `engines.vscode` to the **lowest supported API version**, not automatically to the developer's current editor version.

## Debug Tips

- Keep runtime diagnostics behind a small Output Channel logger wrapper so tests can assert the logging route and production code does not accumulate stray `console.log` calls.
- Activation errors also appear in the **Output** panel → **Extension Host** channel and in **Help** → **Toggle Developer Tools** → **Console**.
- **Developer: Reload Window** reloads without restarting VS Code.

## Driving Copilot Chat From an Extension

Extensions that launch chat via the internal `workbench.action.chat.open` command (passing `mode`, `modelSelector`, or a settings-based reasoning effort) hit a recurring confusion: **writing the setting correctly is not the same as the host honoring it.**

- Separate discovery, persistence, host-local preferences and the provider's actual request. A file write, watcher event, catalog refresh or resolved Chat command does not prove the selected options reached inference.
- When model objects omit configuration, inspect the host's model schema (for example `vscode://schemas/language-models`). Match exact vendor/opaque ID, preserve enum types/labels and resolve only bounded local references; reject malformed, conflicting or secret-marked properties. Keep inferred previews separate from discovered capabilities.
- Shared-file updates can leave a Chat input's local settings unchanged. Inspect the owning host implementation and use a harmless synthetic provider to compare received options against deliberately different shared defaults. Prefer verified per-request options or an immutable forwarding binding; do not copy credentials, modify installed providers or bypass source-model consent.
- Bind source identity, pinned version, capabilities, input budget and selected values immutably; re-query and validate the returned source before every downstream call. Unpinned version is not a pin. Preserve tools, message parts, streaming and cancellation; do not silently discard unsupported parts.
- Internal schemas/arguments are version-sensitive adapters, not stable API promises. Gate compatibility and report the verified boundary. Explicit model/agent/options must not be dropped for fallback or retried after uncertain delivery; failure stops instead of sending a different request.

### Discovering `.agent.md` Custom Agents

If your extension lists custom agents in a picker, exclude agents whose frontmatter sets `user-invocable: false` — those cannot be directly invoked and only confuse users when shown. A surprising "agent can't be selected" report is usually this flag, not a model or API limitation.

- Cache agent discovery and invalidate it from a file watcher on `**/*.agent.md` (and `**/AGENTS.md`); raise any scan cap well above a handful of files, and warm the cache on activation so the first picker open is not empty.

## Webview 真っ白 / SyntaxError

画面真っ白は JavaScript SyntaxError を疑い、Webview DevTools Console で確認する。`Invalid regular expression: /^*/` は正規表現のバックスラッシュ消失（テンプレート内で二重エスケープ）、`Unexpected token` は minify 時のクォート崩れ（`data-action` + イベント委譲へ）、ボタン無反応は inline `onclick` が CSP で拒否されている（`addEventListener` で委譲）。

詳細と対策は [Webview](webview.md#inline-script-gotchas) を参照。確認は **Developer: Toggle Developer Tools** の Console（active frame を Webview に切り替える）で行い、ビルド出力 `out/extension.js` で該当行を検索する。

## 命名の不一致

- 設定が効かない / コマンドが見つからない: 設定キー・コマンド ID が package.json とコードで不一致。全箇所で同じ ID を使い、公開前に統一する（公開後は既存ユーザーの設定が壊れる）。
- フォルダ単位の値が届かない / 未設定を検出できない: resource スコープの設定を resource なしで読んだ。`get()` は未設定でも manifest の既定値を返すので、`getConfiguration(section, workspaceFolderUri)` で読み、ユーザーが設定したかの判定は `inspect()` で行う。
