# Verification and failure handling

## Gates before reporting a cut

| Gate | How | Pass | If it cannot run |
| --- | --- | --- | --- |
| Preflight | `node <skill-dir>/scripts/check_env.mjs --project <project>` | exit 0 | report the missing tool; do not render |
| Content complete | search `src/content.js` for `Sample App`, `example.com`, `Version 1.0` | no hits | fix the content |
| Layout | `npm run review` | exit 0, no problem list | NOT_RUN |
| Visual | open every `out/review/sheet-*.png` | each scene and tile reads correctly | NOT_RUN |
| Render | `npm run render` (about three minutes) | MP4 written | NOT_RUN |
| Output spec | `node <skill-dir>/scripts/verify_mp4.mjs out/hype-video.mp4` (add `--silent` for a silent cut, `--draft` for a draft) | exit 0 | exit 2 = NOT_RUN (no ffprobe) |
| Post | `node <skill-dir>/scripts/count_post.mjs "<text>"` | exit 0 | confirm in the composer |

`verify_mp4.mjs` expects an MP4 container, a 45.0 s video stream of 1920x1080 H.264 at 60 fps with the matching frame count, and AAC audio of the same length (no audio stream for `silent`). Judge by its exit code, not by reading ffprobe output.

A gate that did not run is reported as `NOT_RUN` with the reason. Never describe an unrendered cut as rendered, and never claim a layout is correct from `review` alone: it checks text fit, not how the scenes look.

## Failure routing

- Same failure twice (same command, same error): stop, report the state, what was tried and the condition to resume. Do not look for a third workaround.
- `npm install` fails with a TLS or 404 error against the public registry: the environment blocks public registries. Do not disable TLS verification or point at an untrusted registry. Install dependencies from an environment without the restriction and resume.
- `ffmpeg` or `ffprobe` missing: render and output-spec gates are NOT_RUN; layout can still be checked by screenshotting frames with any browser automation through `window.__seek(t)` on `src/index.html?render`.
- `review` lists problems: edit `content.js` (shorten text, fewer items) and rerun; it refuses to render with problems.
- No browser found: set `BROWSER_PATH` to an Edge, Chrome or Chromium executable.
- A partial render: remove `out/chunks/` before rerunning.

## Committing

Only commit in a Git workspace. The first time, commit the whole working project including `LICENSE.txt` (everything except `out/` and `node_modules/`) so the cut can be rebuilt; afterwards commit changed sources only, normally `src/content.js`, and `src/creative.js` when the brief changed. `out/` and `node_modules/` are ignored; the MP4 stays local until the user uploads it. Do not push or open a pull request unless asked. Report the full path of the MP4.
