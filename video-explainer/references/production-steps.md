# Production steps

Start at Step 1 for the brief, then use Step 0 only for production. Select the steps for the requested output. Pattern A uses source materials, B adds a reproducible production brief, and C follows real screens. A single scene can be the deliverable.

### Step 0: Locate the skill and prepare a work folder

Start with Step 1. Run these setup commands only when producing a sample or full cut. For a plan only, stop at the plan. For a bounded repair, use [the revision paths](revisions.md) and only the tools needed for that edit.

`SKILL_DIR` is the parent of this references folder. It contains `SKILL.md`. Use a work folder in the user's project, e.g. `./work/{slug}` (slug: ASCII letters, digits, hyphens). Commands below are bash-style; on PowerShell set `$S`/`$W` the same way. Use `python3` where that is the interpreter name; set `PYTHONUTF8=1` on Windows for non-ASCII text. Check each result before starting a dependent step. Use new output names.

```bash
S="<SKILL_DIR>"; W="$PWD/work/{slug}"; mkdir -p "$W"
python3 "$S/scripts/check_env.py" --lang en --backend none  # replace none with the chosen TTS backend for speech
```

### Step 1: Brief and production plan (always first)

Details, questions and the plan template: [hearing-plan.md](hearing-plan.md).

1. **Read** request/attachments first; skim source size and structure. If a file is unreadable (encrypted/blocked), report it and ask for a readable copy.
2. Ask only unresolved questions that change production. Explain the opening choice. By default, lessons show and say the topic and task first. Record decisions and delegation.
3. Save the agreed scope, evidence, exceptions and output in `$W/{slug}_plan.md` when a file is wanted. Stop at the commissioned stage.
4. Obtain plan approval before a new storyboard unless already approved or explicitly delegated. For a bounded fix preserve the original brief. Delegation never grants rights, spending, external transfers or publication.

### Step 1b: Read the source

Read documents fully. For news/finance/current-events topics, research with primary sources first (company/agency releases), cross-check key numbers in at least two independent outlets, record dates, and prefer wording the source itself uses. For product or feature claims, verify against the vendor's official documentation and list the URLs under the storyboard's Sources; label preview/beta/unreleased features as such on screen. For setup, consider showing what ships with the target version before showing an Install button that might imply a required step. Pattern C: `python "$S/scripts/clip_sheet.py" "$W/clips/*.mp4" --out "$W/sheets"` and read the sheets ([demo-recording.md](demo-recording.md)).

### Step 2: Storyboard

Use agreed terms and legible cues. Before synthesis, check each abbreviation taught in beginner or glossary lessons for its full name in both storyboard and spoken script. For teaching, show how an unfamiliar operation works. If an answer looks like proof that a tool ran, consider tracing the request, recorded call, response and source. Try keeping the current step visible through zooms. Can a newcomer tell what ran and what remains unverified? Keep questions neutral through the wait. Flag gaps in locked scripts without rewriting them.

Write `$W/storyboard.md` per [storyboard.md](storyboard.md): per scene = seconds, screen, captions, narration (if spoken), and (for 3D/Hybrid) spatial layout + camera move vs 2D HUD labels ([threejs-guide.md](threejs-guide.md)). Follow a user-supplied storyboard word for word. Show it and wait for approval if "storyboard" is a checkpoint; otherwise state the key points and continue.

### Step 3 (pattern B only): Production brief

Create `$W/{slug}_brief.md` from [production-brief.md](production-brief.md). All later work follows it.

### Step 4: Build the HTML

1. **2D mode**: `cp "$S/assets/template_engine.html" "$W/{slug}.html"`. **3D / Hybrid mode**: `node "$S/scripts/setup_3d.mjs" "$W" --html "$W/{slug}.html" --preset dark-neon --fx standard` (use `--preset clean-studio` or `--fx rich` as chosen; run `check_env.py --mode 3d --backend none` for non-spoken cuts, substituting the selected backend for speech).
2. Edit per [engine-guide.md](engine-guide.md) (and [threejs-guide.md](threejs-guide.md) for 3D): `VIDEO` (title, **unique slug with date**, `lang`, `uiLang`, the agreed `fps` (template default 24)), `C`, `SCENES`. Do not touch section 2 (engine). In 3D scenes, compute everything purely from `t`, optional speech cues `L(i)` and `rng(seed)` (never `THREE.Clock` or `Math.random()`) and keep labels/icons crisp via `callout3d()` / `st.project()`.
3. For spoken scenes, copy narration verbatim and anchor motion, captions and optional SFX to `L(i)`. Otherwise use elapsed scene time and explicit durations with empty narration.
4. Remove the sample scenes and the word "Sample".
5. **Optional identity cues**: when recognition matters, use cleared logos/icons from [icons.md](icons.md) (user set, vendor set, product page icon; record license notes). Generic `icon()` is only for abstract concepts (approve, person, search), never a named product. Try every source in order before falling back and report any fallbacks. Check sheet; `icons.py embed`; draw with `oi(ctx, 'id', cx, cy, size)`.
6. **Date**: separate the local build date in the slug from the verified date of time-sensitive claims. Show the latter only where relevant.
7. Agree on [masking](demo-recording.md) first. [Zoom](engine-guide.md) at the action or spoken cue, then hold. For recognition, consider keeping the real view through the recap.

### Step 5: Check (all must pass before continuing)

```bash
node "$S/scripts/render.mjs" check "$W/{slug}.html" --json "$W/timing.json"
node "$S/scripts/render.mjs" sheet "$W/{slug}.html" --out "$W/sheet.png"      # 3 frames per scene
node "$S/scripts/render.mjs" still "$W/{slug}.html" --t 12.5 --out "$W/f.png" # full-size frame
# optional fast motion preview (960x540 @ 15 fps): node "$S/scripts/render.mjs" mp4 "$W/{slug}.html" --draft --out "$W/draft.mp4"
```

`check` renders every 0.1 s and reports render errors, NaN, safe-area overflow, same-scene text overlaps, blank 3D WebGL stages, and narration overruns. Open `sheet.png` to inspect layout, readability, and 3D framing; for zoomed screenshots also render `still` frames at each zoom keyframe. If "motion preview" is a checkpoint, hand `sheet.png` (and `draft.mp4` for 3D) to the user and wait.

### Step 6: Narration (spoken cuts only)

Skip synthesis and speech fitting for silent or music-only cuts. For a silent insert, follow the [timing handoff](storyboard.md#mixed-scenes) before Step 7. Preserve any authorized original soundtrack via a compatible workflow when requested. The renderer produces silent video.

Review [timing and speech](narration-bgm.md) and [route selection](tts-backends.md) first. The example assumes `STYLE_ID` is set to the agreed local style and that the engine is already available. Use the approved voice and pace. Use `fit --keep` for minimum shot lengths and locked action cues. Recheck sync even when durations only grew.

```bash
BACKEND="voicevox"   # example for an approved local engine and style
python "$S/scripts/narration.py" prepare --html "$W/{slug}.html" --work "$W/narr" --backend "$BACKEND" --voice "$STYLE_ID"
# Inspect the spoken lines and readings locally before continuing.
python "$S/scripts/narration.py" synth   --work "$W/narr" --backend "$BACKEND"
python "$S/scripts/narration.py" fit     --html "$W/{slug}.html" --work "$W/narr"
node "$S/scripts/render.mjs" check "$W/{slug}.html"
```
Pass `--readings "$W/readings_extra.tsv"` and `--voice NAME` to `prepare` when customizing readings or voice.

1. Review `lines.json` against the script, fix misreadings in `readings_extra.tsv` and rerun `prepare` with the same options before `synth`. Keep the display spelling intact.
2. Obtain approval for the service, text and cost before an online request (`--allow-online`). Use a verified offline route for confidential material. For an already paced input use `--factor 1`. A failure does not authorize a different service or another paid call.
3. Inspect `synth` seconds/pace flags. To adjust speed without re-calling TTS: `narration.py pace --work "$W/narr" --pace slow`, then `fit`, render and mix.
4. `fit` writes real durations into HTML (`--keep` never shortens; `--gap/--tail` tunes pacing; `hold: seconds` keeps tail time on a scene).
5. External audio: `prepare` -> synthesize `batchNN_turns.json` -> `split --audio batch01=file.mp3` (add `--factor 1` for audio already at the chosen pace) -> `fit`.
6. **Review pronunciation** in two layers (`narration-bgm.md`):
   - **Review every line** in `narr/lines.json` against the source and engine reading when available. Check polyphonic kanji, compound endings, particles, names, counters and dates beyond the word list. Add contextual phrases (`人が<TAB>ひとが`), never bare characters. Listen to every take at delivery speed, even if script checks pass. Recheck repeats in context after edits. Replay changes with captions in the final mix and report gaps.
   - **Script check**: `python "$S/scripts/review_narration.py" --work "$W/narr" --listen-wav "$W/narr/listen.wav"` (ASR optional); fix via `readings_extra.tsv`, then repeat `prepare` with that file, `synth` and `fit`.

### Step 7: Render the silent MP4

```bash
node "$S/scripts/render.mjs" mp4 "$W/{slug}.html" --out "$W/{slug}.mp4"      # use the approved VIDEO.fps and verify the result
# quick preview: --draft (960x540 @ 15 fps)   test: --from 0 --to 5   30fps: --fps 30   4K: --scale 2
```

Monitor long renders through completion. If rendering is blocked, review [troubleshooting](troubleshooting.md). Hand over a runnable HTML preview if useful and say which MP4 or sound checks remain open.

### Step 8: Finish the selected version

- Silent: deliver the checked Step 7 render directly. No audio mixing or speech subtitles.
- Music only: use `mix.py --video input.mp4 --music-only --bgm pad --out music.mp4` with the chosen track. No placement, speech SRT or SFX.
- Narrated: use placement below. For voice alone pass both `--bgm none --sfx off`.

```bash
python "$S/scripts/mix.py" --video "$W/{slug}.mp4" --placement "$W/narr/placement.json" --out "$W/{Title}_YYYYMMDD.mp4"
```
Narrated mix defaults to `--bgm auto` (pop) and `--sfx auto`. Choose pad, tech, none or a cleared file. Use only approved music and check its license. Duck under speech and check actual levels.

### Step 9: Verify and deliver

- Probe size, fps, duration and streams against the brief. Use one path per FFmpeg `-i` and `-n` for new samples. Extra matches can overwrite files. Verify silent cuts read clearly with no audio stream. Otherwise decode, listen, check `volumedetect` and `ebur128`, and verify music-only has no other sound.
- Extract frames from the **final** MP4 at scene/short-hold boundaries and interiors (fixed cue offsets can sample the next scene). Inspect captions/highlights/logos and early/late sync. For questions check the last neutral frame, reveal and explanation separately. Avoid early hints and clear distractor highlights when returning to the answer. Then report sampled vs unreviewed coverage, and list named products whose icon fell back.
- Test fixed, selectable, key-only or absent captions in playback. At a wrapped cue, compare the same frame with controls shown and hidden, toggling captions where possible. Try comparing normal and raised positions if useful. Label simulations, retest obscured details after moving them, and flag untested players.
- For speech report narration lines checked by `review_narration.py` vs listened to by a person (ASR alone never proves pronunciation).
- Copy only requested deliverables to `./output/` (or user folder): MP4, SRT, editable HTML (plus `$W/vendor/` with `three.global.js` and `THREE-LICENSE.txt` for 3D/Hybrid so the HTML stays runnable), contact sheet, storyboard, plan (and brief for pattern B). Keep originals and work folders. List older versions and obtain approval before moving them. Clean up only your own temporary files.
- Report verified paths, sources, gaps and actual sound mode. HTML previews can be silent even when the MP4 includes audio.

## Content and rights rules

- **Facts**: only from the source; attribute contested statements to who said them; date time-sensitive figures where it matters.
- **People and sensitive news**: stick to primary sources and reputable outlets; never repeat unverified allegations, private details, or speculation about guilt/motives.
- **Finance**: state "news summary, not investment advice"; never predict prices.
- **Demo evidence**. A recording can show execution. A still establishes one state. Mark a reconstruction “illustrative screen” and state what remains unverified.
- **Tone, naming & attribution**: frame limits as next steps; place caveats per the brief; use the full product name at first mention and its distinguishing name thereafter; attribute claims to the owner ("Microsoft recommends") with URLs in storyboard Sources (`storyboard.md`).
- **Logos/icons**: nominative use only, unmodified, with source/license recorded; do not imply endorsement; ask before publishing branded material externally.
- **Music/voices & privacy**: use the chosen audio mode; apply the [speaker consent rules](tts-backends.md#privacy-and-rights) to every real voice model, including trials. No unauthorized imitation or deceptive impersonation. Online TTS backends send narration text externally; mask real-environment screenshots first with owner-agreed scope (`demo-recording.md`).
