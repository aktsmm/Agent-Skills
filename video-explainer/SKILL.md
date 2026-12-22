---
name: video-explainer
description: "Create a narrated explainer video (MP4, 24 fps default, 15 fps draft preview) with captions, BGM and SRT from docs, articles, research or demo recordings, in 2D diagram, 3D motion (Three.js), or Hybrid mode. Use to turn a deck/article into a video, build 2D/3D motion graphics, add narration to a recording, translate a video or revise a scene. Not for static slide decks, still images, podcasts, live-action editing, or video transcripts. 日本語: 「解説動画を作って」「動画化して」「3Dアニメーションで動画に」「デモ録画にナレーションを付けて」「動画のシーンを直して」。"
argument-hint: "題材・資料・デモ録画、視聴者、任意で画面の基調・実演や図解・字幕の出し方・見本の範囲・尺・言語・使えるTTS音声・話速・出力先"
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

Builds a narrated explainer video from source material, locally:

```
request
  -> brief (one multiple-choice round) -> production plan ......... user approves
  -> read / research the source (docs, notes, web, demo recordings)
  -> storyboard (screen, spatial/camera direction, narration) ..... user approves (if chosen)
  -> HTML animation (2D template_engine.html, or 3D/Hybrid template_engine_3d.html via setup_3d.mjs)
  -> check (render errors, safe area, WebGL non-blank, sheet; optional 15 fps --draft MP4)
  -> narration: TTS one line at a time -> real durations -> fit the HTML timing
  -> MP4 (headless Chromium renders every frame @ 24 fps default -> ffmpeg H.264)
  -> mix BGM (ducking, -16 LUFS) -> MP4 with audio + SRT
```

**Align first, then build.** Never start building before the brief and plan are agreed. **The storyboard decides the quality**: spend the effort there.
**Facts come only from the source.** Do not add numbers, names or claims that are not in the source; mark invented examples "(example)".
**For a commissioned full cut**, deliver an MP4 with audio. Name files `{title}_YYYYMMDD.mp4` (same-day rebuild: `_YYYYMMDD_2`), keep the latest in place and move older versions to an archive folder.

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
| `scripts/mix.py` | silent MP4 + narration WAVs + BGM + motion-synced UI SFX (`--sfx auto\|off`) -> MP4 + SRT |
| `scripts/bgm_styles.py` | Synthesized BGM loops (`pop`\|`tech`) and procedural UI SFX (`whoosh`/`pop`/`chime`/`tick`/`riser`) |
| `scripts/review_narration.py` | Pronunciation review: risky words per line, optional ASR check, `listen.wav` |
| `scripts/icons.py` | `import` (user set), `extract` (pptx), `fetch` (web/product icon), `sheet`, `embed` (refuses empty SVGs) |
| `scripts/clip_sheet.py` | Contact sheets of demo recordings (pattern C) |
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

- Use: explain a concept/product/news/report as a 1-5 minute video; commentary on a demo recording; narration + BGM for a silent video; another language version.
- Do not use: building the slide deck itself, still illustrations, audio-only podcasts, live-action editing, summarizing or transcribing an existing video.

## Patterns

| Pattern | Best for | Flow |
|---|---|---|
| A. From material (default) | explainers, concept videos, news summaries, training intros | source -> storyboard -> HTML |
| B. With a production brief | monthly refreshes, strict design rules, reproducible builds | storyboard -> **production brief (Markdown)** -> HTML |
| C. From demo recordings or real screenshots | product demos with real screens | analyze clips/screens -> storyboard -> HTML embedding the clips or screenshots (callouts, highlight frames, zoom) |

Use A for source-led explanations, B for recurring briefs and C for real-screen evidence. When showing an operation matters, propose a specific capture even if no recording was supplied.

## Decisions to collect (Step 1)

1. **Source**: files, pasted text, URLs, or a topic to research (sole source of facts).
2. **Audience and goal**: who watches, what they should understand/do afterwards.
3. **Length / count**: default one video of 1.5-3 minutes; split longer topics.
4. **Visual mode, look, FX & tone**: **2D diagram** (default, fastest), **Hybrid** (3D key scenes + 2D detail), or **3D motion** (Three.js throughout). For 3D/Hybrid pick look (**Dark Neon** or **Clean Studio**) and FX tier (**`standard`** fast default, or **`rich`** bloom/Fresnel/dust; `--draft` auto-skips heavy FX). Tone defaults to calm, professional and positive (`references/storyboard.md`).
5. **Language, voice, pace, BGM**: use the requested language and an available [TTS backend](references/tts-backends.md). Reuse approved settings. For new Japanese narration, standard 1.0x playback uses raw speech ×1.1; other languages default to raw ×0.88. BGM defaults to `pop` (`pad`, `tech`, or file).
6. **Visibility**: default = customer/public-safe (no confidential data, private personal data, or unverified claims about people).
7. **Checkpoints**: agree where to stop; for a full cut the default pause is the storyboard.
8. **Brand assets**: logos, icons, colors (optional; else resolve via `references/icons.md`).

Reuse approved series settings. In the [brief](references/hearing-plan.md), compare concrete treatments of the same passage, recommend one with reasons, and invite alternatives, combinations or delegation. Include opening options (3–4 tailored examples plus title card / agenda) when undecided.

## Procedure

### Step 0: Locate the skill and prepare a work folder

For a plan only, start at the brief; check rendering dependencies when producing a sample or full cut.

`SKILL_DIR` is the folder that contains this `SKILL.md`. Use a work folder in the user's project, e.g. `./work/{slug}` (slug: ASCII letters, digits, hyphens). Commands below are bash-style; on PowerShell set `$S`/`$W` the same way. Use `python3` where that is the interpreter name; set `PYTHONUTF8=1` on Windows for non-ASCII text. Batch strictly sequential commands into one call.

```bash
S="<SKILL_DIR>"; W="$PWD/work/{slug}"; mkdir -p "$W"
python3 "$S/scripts/check_env.py" --lang en      # fix every MISS before continuing
```

### Step 1: Brief and production plan (always first)

Details, questions and the plan template: [references/hearing-plan.md](references/hearing-plan.md).

1. **Read** request/attachments first; skim source size and structure. If a file is unreadable (encrypted/blocked), report it and ask for a readable copy.
2. **Brief**: ask up to four unresolved choices in one round via a question tool or numbered message. Cover the visual evidence, opening and checkpoints that affect this video. Record choices and explicit delegation before producing the full cut.
3. **Plan**: write `$W/{slug}_plan.md` (goal, spec, outline, checkpoints, defaults, deliverables) and summarize the agreed endpoint: plan, requested sample, or narrated MP4. Stop at that endpoint.
4. **Get approval** before storyboard. A topic or "go ahead" does not waive brief/plan; only explicit "no questions / just do it / decide for me" does (still show a short plan, ask if no source/theme, and note the skipped brief in the report).

### Step 1b: Read the source

Read documents fully (not only titles). For news/finance/current-events topics, research with primary sources first (company/agency releases), cross-check key numbers in at least two independent outlets, record dates, and prefer wording the source itself uses. For product or feature claims, verify against the vendor's official documentation and list the URLs under the storyboard's Sources; label preview/beta/unreleased features as such on screen. Pattern C: `python "$S/scripts/clip_sheet.py" "$W/clips/*.mp4" --out "$W/sheets"` and read the sheets ([references/demo-recording.md](references/demo-recording.md)).

### Step 2: Storyboard

At first use, say the customary feature or concept name, explain its role and point to the operation. Keep the name fixed at the top while action headings change. Hide answer clues before questions. Skip uncommon literal glosses. Reuse the name when predicting a changed result. Keep labels legible in motion and distinguish analogy from operation. Flag gaps in locked scripts without rewriting them.

Write `$W/storyboard.md` per [references/storyboard.md](references/storyboard.md): per scene = seconds, screen, captions, narration (1-2 sentences per line), and (for 3D/Hybrid) spatial layout + camera move vs 2D HUD labels ([references/threejs-guide.md](references/threejs-guide.md)). Follow a user-supplied storyboard word for word. Show it and wait for approval if "storyboard" is a checkpoint; otherwise state the key points and continue.

### Step 3 (pattern B only): Production brief

Create `$W/{slug}_brief.md` from [references/production-brief.md](references/production-brief.md). All later work follows it.

### Step 4: Build the HTML

1. **2D mode**: `cp assets/template_engine.html $W/{slug}.html`. **3D / Hybrid mode**: `node "$S/scripts/setup_3d.mjs" "$W" --html "$W/{slug}.html" --preset dark-neon --fx standard` (use `--preset clean-studio` or `--fx rich` as chosen; run `check_env.py --mode 3d`).
2. Edit per [references/engine-guide.md](references/engine-guide.md) (and [references/threejs-guide.md](references/threejs-guide.md) for 3D): `VIDEO` (title, **unique slug with date**, `lang`, `uiLang`, `fps: 24`), `C`, `SCENES`. Do not touch section 2 (engine). In 3D scenes, compute everything purely from `t`, `L(i)`, and `rng(seed)` (never `THREE.Clock` or `Math.random()`) and keep labels/icons crisp via `callout3d()` / `st.project()`.
3. Copy narration verbatim from storyboard; anchor captions, motion (`spring`, `countUp`), and optional `sfx` cues to `L(i)`.
4. Remove the sample scenes and the word "Sample".
5. **Logos/icons (use official ones actively)**: give every named product/service/company its real logo/icon from [references/icons.md](references/icons.md) (user set, vendor set, product page icon; record license notes). Generic `icon()` is only for abstract concepts (approve, person, search), never a named product. Try every source in order before falling back and report any fallbacks. Check sheet; `icons.py embed`; draw with `oi(ctx, 'id', cx, cy, size)`.
6. **Date**: use user's local date for `VIDEO.slug` suffix and `VIDEO.date`; end with "as of {date}".
7. **Real screenshots**: push into the relevant region per narration line (`zoomFrame`, [references/engine-guide.md](references/engine-guide.md)), hold still while viewers read prompts/results/tables, and move only when narration moves on. Masking scope: [references/demo-recording.md](references/demo-recording.md).

### Step 5: Check (all must pass before continuing)

```bash
node "$S/scripts/render.mjs" check "$W/{slug}.html" --json "$W/timing.json"
node "$S/scripts/render.mjs" sheet "$W/{slug}.html" --out "$W/sheet.png"      # 3 frames per scene
node "$S/scripts/render.mjs" still "$W/{slug}.html" --t 12.5 --out "$W/f.png" # full-size frame
# optional fast motion preview (960x540 @ 15 fps): node "$S/scripts/render.mjs" mp4 "$W/{slug}.html" --draft --out "$W/draft.mp4"
```

`check` renders every 0.1 s and reports render errors, NaN, safe-area overflow, same-scene text overlaps, blank 3D WebGL stages, and narration overruns. Open `sheet.png` to inspect layout, readability, and 3D framing; for zoomed screenshots also render `still` frames at each zoom keyframe. If "motion preview" is a checkpoint, hand `sheet.png` (and `draft.mp4` for 3D) to the user and wait.

### Step 6: Narration (fit timing to real audio)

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
   - **Review every line** in `narr/lines.json` against the source and engine reading when available. Check polyphonic kanji, compound endings, particles, names, counters and dates beyond the word list. Add contextual phrases (`人が<TAB>ひとが`), never bare characters. Recheck each occurrence and surrounding words after edits. Listen to changed spans in the final mix and state any gaps. A script pass cannot establish pronunciation.
   - **Script check**: `python "$S/scripts/review_narration.py" --work "$W/narr" --listen-wav "$W/narr/listen.wav"` (ASR optional); fix via `readings_extra.tsv`, re-`synth`, `fit`.

### Step 7: Render the silent MP4

```bash
node "$S/scripts/render.mjs" mp4 "$W/{slug}.html" --out "$W/{slug}.mp4"      # 1080p, 24 fps default, H.264
# quick preview: --draft (960x540 @ 15 fps)   test: --from 0 --to 5   30fps: --fps 30   4K: --scale 2
```

Rendering takes roughly 1-1.8x the video length at 24 fps (more with 3D or embedded recordings). Run long renders in the background. If the toolchain is unavailable, give the user the HTML: open in current Chrome/Edge and press "Export MP4 (silent)".

### Step 8: Mix BGM, SFX and finish

```bash
python "$S/scripts/mix.py" --video "$W/{slug}.mp4" --placement "$W/narr/placement.json" --out "$W/{Title}_YYYYMMDD.mp4"
```
Optional flags: `--bgm auto|pad|pop|tech|none|file.mp3`, `--sfx auto|off` (default `auto` mixes subtle transition/accent UI SFX), `--lang en`. Default BGM (`auto` = synthesized `pop`) has no copyright concerns (`pad` calm, `tech` driving, or user-owned file; never fetch commercial music). BGM ducks 8 dB under speech, final mix -16 LUFS, SRT written alongside.

### Step 9: Verify and deliver

- Probe the result (H.264 1920x1080 at `VIDEO.fps` [24 fps default], AAC 48 kHz stereo, duration equals HTML total): `mix.py` prints it. **Prove audio is audible, not just present**: `ffmpeg -i out.mp4 -af volumedetect -vn -f null -` (~-20 dB mean) and `-af ebur128` (~-16 LUFS).
- Extract frames from the **final** MP4 at scene/short-hold boundaries and interiors (fixed cue offsets can sample the next scene). Inspect captions/highlights/logos and early/late sync. For questions check the last neutral frame, reveal and explanation separately. Avoid early hints and clear distractor highlights when returning to the answer. Then report sampled vs unreviewed coverage, and list named products whose icon fell back.
- Verify the chosen caption mode in playback: always visible, toggleable on/off, key terms only or none. With text enabled, check legibility beside the evidence and player controls. A generated SRT alone establishes only that a file exists.
- Report narration lines checked by `review_narration.py` vs listened to by a person (ASR alone never proves pronunciation).
- Copy deliverables to `./output/` (or user folder): MP4, SRT, editable HTML (plus `$W/vendor/` with `three.global.js` and `THREE-LICENSE.txt` for 3D/Hybrid so the HTML stays runnable), contact sheet, storyboard, plan (and brief for pattern B). Archive outdated dated versions after listing them (never delete originals/work folders); clean up only your own temp files.
- Report **absolute paths**, verified vs assumed items, sources, items to double-check, and note explicitly that the MP4 has audio while the HTML preview is silent.

## Content and rights rules

- **Facts**: only from the source; attribute contested statements to who said them; date time-sensitive figures; close with an "as of" line.
- **People and sensitive news**: stick to primary sources and reputable outlets; never repeat unverified allegations, private details, or speculation about guilt/motives.
- **Finance**: state "news summary, not investment advice"; never predict prices.
- **"Demo"**: call a scene a demo only if it shows a real screen recording; mark diagrams of screens "illustrative screen".
- **Tone, naming & attribution**: frame limits as next steps; place caveats per the brief; name products in full (never a generic noun alone); attribute claims to the owner ("Microsoft recommends") with URLs in storyboard Sources (`references/storyboard.md`).
- **Logos/icons**: nominative use only, unmodified, with source/license recorded; do not imply endorsement; ask before publishing branded material externally.
- **Music/voices & privacy**: synthesized BGM by default; never imitate a real person's voice. Online TTS backends send narration text externally; mask real-environment screenshots first with owner-agreed scope (`references/demo-recording.md`).
