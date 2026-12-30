---
name: video-explainer
description: "Create an explainer, product demo or motion video (MP4, narrated, music only or silent) from docs, articles, research or demo recordings, in 2D diagram, 3D motion (Three.js), or Hybrid mode. Use to turn a deck/article into a video, build 2D/3D motion graphics, add narration to a recording, translate a video or revise a scene. Not for static slide decks, still images, podcasts, live-action editing, or video transcripts. 日本語: 「解説動画を作って」「動画化して」「3Dアニメーションで動画に」「デモ録画にナレーションを付けて」「動画のシーンを直して」。"
argument-hint: "題材・資料・デモ録画、視聴者、任意で単発/継続・見本・音声の有無・画面の基調・実演や図解・字幕の出し方・見本の範囲・尺・言語・使えるTTS音声・話速・出力先"
disable-model-invocation: true
user-invocable: true
license: CC BY-NC-SA 4.0
compatibility: Needs Python 3.9+ (numpy), Node.js 18+ with Playwright and a Chromium-family browser, and ffmpeg. Run scripts/check_env.py first. Works in GitHub Copilot (CLI / VS Code / cloud agent), Codex, Claude Code and any agent that supports Agent Skills and can run shell commands.
metadata:
  display-name: 解説動画づくり
  author: yamapan (https://github.com/aktsmm)
  category: media
  version: "1.0"
---

# Explainer video

Start with the intended result. For product demos, preserve the recording, operation, readable pause and outcome. For motion design, time the visual change. Use teaching devices only when the brief calls for learning. Combine methods by scene.

Agree the brief and plan, then storyboard, build HTML, check, fit any speech, render and verify the requested tracks. Respect the agreed stop point.
**Facts come only from the source.** Do not add numbers, names or claims that are not in the source; mark invented examples "(example)".
**For a commissioned full cut**, deliver the selected MP4 variant. Name files `{title}_YYYYMMDD.mp4` (same-day rebuild: `_YYYYMMDD_2`), keep the latest in place and move older versions to an archive folder.

## Files

| File | Role |
|---|---|
| `assets/template_engine.html` | 2D Canvas editor/engine (24 fps default). Edit only `VIDEO`, `C`, `SCENES`. Includes playback, timing, SRT/VTT/TXT, WebCodecs MP4 export (`VIDEO.uiLang: 'ja'` for Japanese UI) |
| `assets/template_engine_3d.html` | 3D & Hybrid editor/engine (`LOOK`: `'dark-neon'`\|`'clean-studio'`, `FX`: `'standard'`\|`'rich'`, `callout3d`, camera & tube-flow helpers) |
| `assets/readings.ja.tsv`, `readings.en.tsv` | Pronunciation fixes for TTS only (auto-picked by `VIDEO.lang`); project extras in `readings_extra.tsv`. `assets/risky.ja.tsv` lists multi-reading kanji |
| `scripts/check_env.py` | Checks python/numpy/ffmpeg/node/Playwright/browser/WebGL (`--mode 3d\|hybrid`)/TTS deps |
| `scripts/setup_3d.mjs` | Prepares `<work_dir>/vendor/three.global.js` (Three.js r170, SHA-256 verified) + copies `template_engine_3d.html` (`--fx standard\|rich`) |
| `scripts/render.mjs` | `check` (errors, safe area, text overlap, blank 3D), `still`, `sheet`, `mp4` (`--draft` = fast 15 fps 960x540, skips rich FX; default 24 fps 1080p) |
| `scripts/narration.py` | `prepare`, `synth` (per-line TTS), `split` (external batch audio), `fit` |
| `scripts/mix.py` | audio finishing with placement + SRT or `--music-only` without TTS |
| `scripts/bgm_styles.py` | Synthesized BGM loops (`pop`\|`tech`) and procedural UI SFX (`whoosh`/`pop`/`chime`/`tick`/`riser`) |
| `scripts/review_narration.py` | Pronunciation review: risky words per line, optional ASR check, `listen.wav` |
| `scripts/icons.py` | `import` (user set), `extract` (pptx), `fetch` (web/product icon), `sheet`, `embed` (refuses empty SVGs) |
| `scripts/clip_sheet.py` | Contact sheets of demo recordings (pattern C) |
| `scripts/test_demo_modes.py` | Offline recording, silence, music and timed audio regression test |
| `references/hearing-plan.md` | Brief questions and production-plan template |
| `references/storyboard.md` | Storyboard template, teaching motion and phone-size checks |
| `references/engine-guide.md` | 2D template editing guide and drawing helpers |
| `references/threejs-guide.md` | 3D & Hybrid guide: `setup_3d.mjs`, Dark Neon / Clean Studio looks, camera & flow helpers, deterministic `t` |
| `references/narration-bgm.md` | Narration, readings, BGM, mixing details |
| `references/tts-backends.md` | `edge` / `openai` / `azure` (incl. DragonHD) / `voicevox` / `command` / external audio |
| `references/icons.md` | Finding and using logos/icons (own set, web, license notes) |
| `references/production-brief.md` | Optional production brief (pattern B) |
| `references/demo-recording.md` | Demo recordings and real screenshots (masking scope, zoom) |
| `references/revisions.md` | Revising a finished video: shortest command path |
| `references/prompts.md` | Ready-made prompts for agents without this skill |
| `references/troubleshooting.md` | Limits and common failures |

## When to use / not use

- Use: explain a concept/product/news/report at the requested depth; commentary on a demo recording; narration + BGM for a silent video; another language version.
- Do not use: building the slide deck itself, still illustrations, audio-only podcasts, live-action editing, summarizing or transcribing an existing video.

## Patterns

| Pattern | Best for | Flow |
|---|---|---|
| A. From material (default) | explainers, concept videos, news summaries, training intros | source -> storyboard -> HTML |
| B. With a production brief | monthly refreshes, strict design rules, reproducible builds | storyboard -> **production brief (Markdown)** -> HTML |
| C. From demo recordings or real screenshots | product demos with real screens | analyze clips/screens -> storyboard -> HTML embedding the clips or screenshots (callouts, highlight frames, zoom) |

Use A for sources, B for recurring briefs and C for real screens. Propose a specific view even without footage. Prefer verified captures. Introduce a new screen by naming the page and outlining the target on the masked overview. Ease in, hold for reading and pull back before changing targets. Stay close for the same target. For fine print, expand the frame and fade side notes. Keep targets clear of captions, anchor callouts or delay them until still. Consider a stable split view for comparisons. Hold overview and detail long enough to locate and read without slowing speech. Check motion and endpoints.

## Decisions to collect (Step 1)

1. **Source**: files, pasted text, URLs, or a topic to research (sole source of facts).
2. **Audience and goal**: who watches, what they should understand/do afterwards.
3. **Placement**: one-off, pilot, playlist, lesson, recurring edition or insert. Estimate length from evidence, reading time and constraints.
4. **Visual mode, look, FX & tone**: **2D diagram** (default, fastest), **Hybrid** (3D key scenes + 2D detail), or **3D motion** (Three.js throughout). For 3D/Hybrid pick look (**Dark Neon** or **Clean Studio**) and FX tier (**`standard`** fast default, or **`rich`** bloom/Fresnel/dust; `--draft` auto-skips heavy FX). Tone defaults to calm, professional and positive (`references/storyboard.md`).
5. **Sound**: silent, music only or narrated. Reuse agreed language, voice, pace and music. Check available [backends](references/tts-backends.md) before offering speech.
6. **Visibility**: default = customer/public-safe (no confidential data, private personal data, or unverified claims about people).
7. **Checkpoints**: agree where to stop. With delegated production proceed through optional reviews unless a checkpoint was specified.
8. **Brand**: use authorized assets where they help recognition.

Follow the [brief](references/hearing-plan.md). Preserve settings within their scope and recommend alternatives for consequential unknowns, including ones outside the examples.

## Procedure

### Step 0: Locate the skill and prepare a work folder

Start with Step 1. Run these setup commands only when producing a sample or full cut. For a plan only, stop at the plan. For a bounded repair, use [the revision paths](references/revisions.md) and only the tools needed for that edit.

`SKILL_DIR` is the folder that contains this `SKILL.md`. Use a work folder in the user's project, e.g. `./work/{slug}` (slug: ASCII letters, digits, hyphens). Commands below are bash-style; on PowerShell set `$S`/`$W` the same way. Use `python3` where that is the interpreter name; set `PYTHONUTF8=1` on Windows for non-ASCII text. Batch strictly sequential commands into one call.

```bash
S="<SKILL_DIR>"; W="$PWD/work/{slug}"; mkdir -p "$W"
python3 "$S/scripts/check_env.py" --lang en --backend none  # replace none with the chosen TTS backend for speech
```

### Step 1: Brief and production plan (always first)

Details, questions and the plan template: [references/hearing-plan.md](references/hearing-plan.md).

1. **Read** request/attachments first; skim source size and structure. If a file is unreadable (encrypted/blocked), report it and ask for a readable copy.
2. Ask only unresolved questions that change production. Explain the opening choice. By default, lessons show and say the topic and task first. Record decisions and delegation.
3. Save the agreed scope, evidence, exceptions and output in `$W/{slug}_plan.md` when a file is wanted. Stop at the commissioned stage.
4. Obtain plan approval before a new storyboard unless already approved or explicitly delegated. For a bounded fix preserve the original brief. Delegation never grants rights, spending, external transfers or publication.

### Step 1b: Read the source

Read documents fully. For news/finance/current-events topics, research with primary sources first (company/agency releases), cross-check key numbers in at least two independent outlets, record dates, and prefer wording the source itself uses. For product or feature claims, verify against the vendor's official documentation and list the URLs under the storyboard's Sources; label preview/beta/unreleased features as such on screen. For setup, consider showing what ships with the target version before showing an Install button that might imply a required step. Pattern C: `python "$S/scripts/clip_sheet.py" "$W/clips/*.mp4" --out "$W/sheets"` and read the sheets ([references/demo-recording.md](references/demo-recording.md)).

### Step 2: Storyboard

Use agreed terms and legible cues. Before synthesis, check each abbreviation taught in beginner or glossary lessons for its full name in both storyboard and spoken script. For teaching, show how an unfamiliar operation works. If an answer looks like proof that a tool ran, consider tracing the request, recorded call, response and source. Try keeping the current step visible through zooms. Can a newcomer tell what ran and what remains unverified? Keep questions neutral through the wait. Flag gaps in locked scripts without rewriting them.

Write `$W/storyboard.md` per [references/storyboard.md](references/storyboard.md): per scene = seconds, screen, captions, narration (if spoken), and (for 3D/Hybrid) spatial layout + camera move vs 2D HUD labels ([references/threejs-guide.md](references/threejs-guide.md)). Follow a user-supplied storyboard word for word. Show it and wait for approval if "storyboard" is a checkpoint; otherwise state the key points and continue.

### Step 3 (pattern B only): Production brief

Create `$W/{slug}_brief.md` from [references/production-brief.md](references/production-brief.md). All later work follows it.

### Step 4: Build the HTML

1. **2D mode**: `cp assets/template_engine.html $W/{slug}.html`. **3D / Hybrid mode**: `node "$S/scripts/setup_3d.mjs" "$W" --html "$W/{slug}.html" --preset dark-neon --fx standard` (use `--preset clean-studio` or `--fx rich` as chosen; run `check_env.py --mode 3d --backend none` for non-spoken cuts, substituting the selected backend for speech).
2. Edit per [references/engine-guide.md](references/engine-guide.md) (and [references/threejs-guide.md](references/threejs-guide.md) for 3D): `VIDEO` (title, **unique slug with date**, `lang`, `uiLang`, the agreed `fps` (template default 24)), `C`, `SCENES`. Do not touch section 2 (engine). In 3D scenes, compute everything purely from `t`, optional speech cues `L(i)` and `rng(seed)` (never `THREE.Clock` or `Math.random()`) and keep labels/icons crisp via `callout3d()` / `st.project()`.
3. For spoken scenes, copy narration verbatim and anchor motion, captions and optional SFX to `L(i)`. Otherwise use elapsed scene time and explicit durations with empty narration.
4. Remove the sample scenes and the word "Sample".
5. **Optional identity cues**: when recognition matters, use cleared logos/icons from [references/icons.md](references/icons.md) (user set, vendor set, product page icon; record license notes). Generic `icon()` is only for abstract concepts (approve, person, search), never a named product. Try every source in order before falling back and report any fallbacks. Check sheet; `icons.py embed`; draw with `oi(ctx, 'id', cx, cy, size)`.
6. **Date**: separate the local build date in the slug from the verified date of time-sensitive claims. Show the latter only where relevant.
7. Agree on [masking](references/demo-recording.md) first. [Zoom](references/engine-guide.md) at the action or spoken cue, then hold. For recognition, consider keeping the real view through the recap.

### Step 5: Check (all must pass before continuing)

```bash
node "$S/scripts/render.mjs" check "$W/{slug}.html" --json "$W/timing.json"
node "$S/scripts/render.mjs" sheet "$W/{slug}.html" --out "$W/sheet.png"      # 3 frames per scene
node "$S/scripts/render.mjs" still "$W/{slug}.html" --t 12.5 --out "$W/f.png" # full-size frame
# optional fast motion preview (960x540 @ 15 fps): node "$S/scripts/render.mjs" mp4 "$W/{slug}.html" --draft --out "$W/draft.mp4"
```

`check` renders every 0.1 s and reports render errors, NaN, safe-area overflow, same-scene text overlaps, blank 3D WebGL stages, and narration overruns. Open `sheet.png` to inspect layout, readability, and 3D framing; for zoomed screenshots also render `still` frames at each zoom keyframe. If "motion preview" is a checkpoint, hand `sheet.png` (and `draft.mp4` for 3D) to the user and wait.

### Step 6: Narration (spoken cuts only)

Skip synthesis and speech fitting for silent or music-only cuts. Preserve any authorized original soundtrack via a compatible workflow when requested. The renderer produces silent video.

Full detail: [references/narration-bgm.md](references/narration-bgm.md), backends: [references/tts-backends.md](references/tts-backends.md).

```bash
BACKEND="edge"   # edge (default), openai, azure, voicevox, or command; add --pace slow or --pace fast if needed
python "$S/scripts/narration.py" prepare --html "$W/{slug}.html" --work "$W/narr"
python "$S/scripts/narration.py" synth   --work "$W/narr" --backend "$BACKEND"
python "$S/scripts/narration.py" fit     --html "$W/{slug}.html" --work "$W/narr"
node "$S/scripts/render.mjs" check "$W/{slug}.html"
```
Pass `--readings "$W/readings_extra.tsv"` and `--voice NAME` to `prepare` when customizing readings or voice.

1. Check `prepare` notes ("changed by readings", "Latin words / acronyms"); fix mispronounced names in `readings_extra.tsv` and re-run `synth` (cached per line).
2. Confirm sensitive text may go to online TTS (`edge`/`openai`/`azure`); use `voicevox`/local `command` or ask for confidential material. If the command returns a finished, paced WAV, pass `--factor 1` to `synth`; for raw speech, use the project pace.
3. Inspect `synth` seconds/pace flags. To adjust speed without re-calling TTS: `narration.py pace --work "$W/narr" --pace slow`, then `fit`, render and mix.
4. `fit` writes real durations into HTML (`--keep` never shortens; `--gap/--tail` tunes pacing; `hold: seconds` keeps tail time on a scene).
5. External audio: `prepare` -> synthesize `batchNN_turns.json` -> `split --audio batch01=file.mp3` (add `--factor 1` for audio already at the chosen pace) -> `fit`.
6. **Review pronunciation** in two layers (`narration-bgm.md`):
   - **Review every line** in `narr/lines.json` against the source and engine reading when available. Check polyphonic kanji, compound endings, particles, names, counters and dates beyond the word list. Add contextual phrases (`人が<TAB>ひとが`), never bare characters. Listen to every take at delivery speed, even if script checks pass. Recheck repeats in context after edits. Replay changes with captions in the final mix and report gaps.
   - **Script check**: `python "$S/scripts/review_narration.py" --work "$W/narr" --listen-wav "$W/narr/listen.wav"` (ASR optional); fix via `readings_extra.tsv`, re-`synth`, `fit`.

### Step 7: Render the silent MP4

```bash
node "$S/scripts/render.mjs" mp4 "$W/{slug}.html" --out "$W/{slug}.mp4"      # use the approved VIDEO.fps and verify the result
# quick preview: --draft (960x540 @ 15 fps)   test: --from 0 --to 5   30fps: --fps 30   4K: --scale 2
```

Rendering takes roughly 1-1.8x the video length at 24 fps (more with 3D or embedded recordings). Run long renders in the background. If the toolchain is unavailable, give the user the HTML: open in current Chrome/Edge and press "Export MP4 (silent)".

### Step 8: Finish the selected version

- Silent: deliver the checked Step 7 render directly. No audio mixing or speech subtitles.
- Music only: use `mix.py --video input.mp4 --music-only --bgm pad --out music.mp4` with the chosen track. No placement, speech SRT or SFX.
- Narrated: use placement below. For voice alone pass both `--bgm none --sfx off`.

```bash
python "$S/scripts/mix.py" --video "$W/{slug}.mp4" --placement "$W/narr/placement.json" --out "$W/{Title}_YYYYMMDD.mp4"
```
Narrated mix defaults to `--bgm auto` (pop) and `--sfx auto`. Choose pad, tech, none or a cleared file. Never fetch commercial music. Duck under speech and check actual levels.

### Step 9: Verify and deliver

- Probe size, fps, duration and streams against the brief. Use one path per FFmpeg `-i` and `-n` for new samples. Extra matches can overwrite files. Verify silent cuts read clearly with no audio stream. Otherwise decode, listen, check `volumedetect` and `ebur128`, and verify music-only has no other sound.
- Extract frames from the **final** MP4 at scene/short-hold boundaries and interiors (fixed cue offsets can sample the next scene). Inspect captions/highlights/logos and early/late sync. For questions check the last neutral frame, reveal and explanation separately. Avoid early hints and clear distractor highlights when returning to the answer. Then report sampled vs unreviewed coverage, and list named products whose icon fell back.
- Test fixed, selectable, key-only or absent captions in playback. At a wrapped cue, compare the same frame with controls shown and hidden, toggling captions where possible. Try comparing normal and raised positions if useful. Label simulations, retest obscured details after moving them, and flag untested players.
- For speech report narration lines checked by `review_narration.py` vs listened to by a person (ASR alone never proves pronunciation).
- Copy only requested deliverables to `./output/` (or user folder): MP4, SRT, editable HTML (plus `$W/vendor/` with `three.global.js` and `THREE-LICENSE.txt` for 3D/Hybrid so the HTML stays runnable), contact sheet, storyboard, plan (and brief for pattern B). Archive outdated dated versions after listing them (never delete originals/work folders); clean up only your own temp files.
- Report verified paths, sources, gaps and actual sound mode. HTML previews can be silent even when the MP4 includes audio.

## Content and rights rules

- **Facts**: only from the source; attribute contested statements to who said them; date time-sensitive figures where it matters.
- **People and sensitive news**: stick to primary sources and reputable outlets; never repeat unverified allegations, private details, or speculation about guilt/motives.
- **Finance**: state "news summary, not investment advice"; never predict prices.
- **"Demo"**: call a scene a demo only if it shows a real screen recording; mark diagrams of screens "illustrative screen".
- **Tone, naming & attribution**: frame limits as next steps; place caveats per the brief; name products in full (never a generic noun alone); attribute claims to the owner ("Microsoft recommends") with URLs in storyboard Sources (`references/storyboard.md`).
- **Logos/icons**: nominative use only, unmodified, with source/license recorded; do not imply endorsement; ask before publishing branded material externally.
- **Music/voices & privacy**: use the chosen audio mode; never imitate a real person's voice. Online TTS backends send narration text externally; mask real-environment screenshots first with owner-agreed scope (`references/demo-recording.md`).
