# Revising an existing video

Pick the shortest path that matches the request; ask for approval first only when scenes or length change a lot (state the scenes to add, the key lines and the expected length; stop at the checkpoints the user chose). Commands use `$S` (skill dir), `$W` (work folder), `{slug}` as in SKILL.md.

| Request | Do |
|---|---|
| Change a narration line / caption wording | edit the HTML -> `prepare` -> `synth` (only changed lines are synthesized) -> `fit` -> `check` -> `mp4` -> `mix` |
| Narration sounds too fast / too slow | `narration.py pace --work "$W/narr" --pace normal` or `--pace slow` (fast = 1.0x, normal = 0.88x, slow = 0.80x, or `--factor`) -> `fit` -> `check` -> `mp4` -> `mix`. No TTS call; the video gets longer when slower |
| Faster / tighter pacing (scene rhythm) | shorten lines, `fit --gap 0.3 --tail 0.6`, shorter animation seconds -> `mp4` -> `mix` |
| Change an animation only | edit that scene's `draw` -> `check` -> `sheet` -> `mp4` -> `mix` (no new audio) |
| Swap an icon / logo | `icons.py embed` -> fix the id in `draw` -> `check` -> `mp4` -> `mix` (no new audio) |
| Quieter or no BGM | `mix.py --bgm-db -34` / `--bgm none` (reuse the silent MP4) |
| Remove captions / burn subtitles in | `render.mjs mp4 --no-captions` / `--subs`, then `mix` |
| Add a scene or hit a target length | edit the HTML and storyboard (new facts need sources) -> `check` -> `sheet` -> `prepare` -> `synth` -> `fit` -> `mp4` -> `mix`; update and re-deliver the storyboard |
| Another language | copy the HTML, new slug, `VIDEO.lang`, translate captions and narration, new work folder, `prepare --lang <code> --voice <name>` -> `synth` -> `fit` -> `mp4` -> `mix --lang <code>` |
| Work folder is gone | copy the editable HTML (it holds scenes, timing and embedded images) to `$W/{slug}.html`; narration audio is not in it: `prepare` -> `synth` -> `fit` -> `mp4` -> `mix` |
| Same-day rebuild | name the file `_YYYYMMDD_2` and move the previous version to the archive folder |
| A newer result supersedes a video, or two videos overlap | build the new version under a new file name (`_v2`) and leave the old one untouched until the owner approves; merge overlapping scripts into one storyboard, or keep both when their roles differ and make each stand alone; then list the outdated files and move them to an archive folder (never delete originals or work folders); update the lineup |
| Tidy the delivered file names of a lineup | dry-run list first (old name -> new name) and wait for approval; drop series prefixes and `_vN` from the delivered names, split into folders by role (core / supplementary), rename subtitles and keep each pair identical, move stray contact sheets to the archive; update every index or ledger that cites a name in the same pass. Afterwards a new version is built under a work name, and the old delivered file is archived before the new one takes the stable name |
| Several videos share one editing source (e.g. a `section1.js` per video assembled into the template) | rebuild the HTML from the sources but carry over the old `VIDEO.images` (and re-embed new icons) so embedded screenshots survive; pass the same single `readings_extra.tsv` to every `prepare`; re-run `prepare` -> `synth` -> `fit` -> `check` -> `mp4` -> `mix` per video |
| Hand the whole revision to a sub-session | give it a self-contained brief: the skill's location, the previous version's work folder to copy whole (reuse its synth cache, images and icons; re-synthesize only changed lines), file roles, the one shared readings file, the file name for the new version (keep the old one), each change with its reason, the facts it may state, the full verification list (check, stills, loudness, stray-wording search) and the report format (include lines re-synthesized vs reused); tell it to list the lines a person must listen to; paste any expression-rule block (tone, caveat placement, banned phrases) verbatim, and send later rule changes to sessions already running |
| Wording rule changed (product name, attribution) | search every scene's narration, captions, section labels and the storyboard for the old form before re-synthesizing; for tone rules also search negative phrases (reverted, not checked, remained, failed, unconfirmed); then run the pronunciation review |

After any change that touches audio or timing, re-run `check`, and re-probe the final MP4 (audible audio, duration equals the HTML total) before reporting. Review stills cut from the final MP4, not a saved contact sheet (it can predate the last render).
