# Narration, readings and BGM

## Policy

Use the following for spoken cuts. Silent output stops at the visual render. For music only pass `--music-only --bgm pad` or another approved track to `mix.py`, omitting placement and speech captions.

- Reuse approved narration and timing. For new speech [choose a route](tts-backends.md), check a representative phrase and use the selected voice consistently. Never switch to an unapproved fallback.
- `narration.py synth` measures each line and caches verified takes. Review changed lines locally before resynthesis. Use one worker unless concurrency is approved.
- **Pace**: TTS originals stay in `narr/raw/`. FFmpeg applies the selected raw-voice factor once per line into `narr/wav/`. For new speech prioritize the approved pace. With no selection the tool uses Japanese ×1.1, others ×0.88. To reproduce a reference, compare the same phrase at candidate rates. An existing manifest retains its factor until explicitly changed. Use `--pace standard` for the language default, legacy presets `normal` (raw ×0.88), `slow` (×0.80), `fast` (×1.0), or an explicit raw `--factor` (0.5–1.25). Keep thinking pauses in seconds.
- For new Japanese course speech, honor explicit timing. After trimming, check the first onset against the video start. Allow about 0.42 s including the scheduled offset and existing silence, once per video. By default shorten only verified mid-sentence comma silences of at least 0.40 s to about 0.25 s at delivery speed. Keep breaths, contrast, emphasis, line edges, intentional waits and uncertain gaps. Compare the same take at matched speed and loudness. Import adjusted speech as a fresh batch at `--factor 1` before `fit`. Preserve the original and refit captions and actions to the new audio.
- After synthesis, `fit` writes the **real durations** into the HTML so scenes, captions and animation match the audio, then the MP4 is rendered. Check the actual render against the current placement before mixing.
- If the audio comes from outside this script (a TTS web UI, a podcast generator, a colleague), use the batch route: `prepare` -> synthesize the turns -> `split` -> `fit`.

## Steps

The following is an option synopsis. Use [the local example](production-steps.md) for a runnable sequence. Online speech requires separate permission and `--allow-online`. Preserve the approved rate or use `--factor 1` for already paced speech. Preserve long action cues with `fit --keep` and verify them against the recording.

```bash
python "$S/scripts/narration.py" prepare --html "$W/{slug}.html" --work "$W/narr" [--lang en] [--readings "$W/readings_extra.tsv"] [--voice NAME] [--backend <chosen-backend>]
python "$S/scripts/narration.py" synth   --work "$W/narr" --backend <chosen-backend> [--voice NAME] [--pace standard|fast|normal|slow] [--jobs 1] [--only s2:1,s3:0] [--force]
python "$S/scripts/narration.py" pace    --work "$W/narr" --pace slow     # change the pace later, no TTS call; then fit -> render -> mix
python "$S/scripts/narration.py" fit     --html "$W/{slug}.html" --work "$W/narr" [--gap 0.7 --tail 1.3] [--keep]
node "$S/scripts/render.mjs" check "$W/{slug}.html"
```

- `prepare` writes `lines.json` (every line with its TTS script), `manifest.json`, and for the batch route `batchNN_turns.json` + `batchNN_script.txt`. Language comes from `VIDEO.lang` (override with `--lang`); the default voice depends on backend and language.
- `synth` prints seconds and a pace column (characters/s for ja/zh/ko, words/s otherwise). Lines flagged "unusual pace" deserve a listen (`narr/wav/*.wav`).
- `fit` keeps the first line's start and normally puts later lines 0.7 s apart from the previous end. A narrated scene keeps the larger of `--tail` (default 1.3 s) and `hold` after its last line. For snappier pacing use `--gap 0.45 --tail 0.9`. To preserve longer timings use `--keep`.
- For a rushed cut, keep speech rate, music and continuous actions intact. Split the pause between the settled outgoing image (`hold`) and the incoming first line (`at`). Count existing silence once. Check both sides at normal speed, captions against speech and chapter jumps against picture cuts.
- For a timed question check the fitted interval through the next scene's first clue. Existing silence, a longer tail or a delayed reveal can extend the agreed wait even when `hold` matches.
- Check the shortest and densest subtitles at delivery speed. If changing emphasis makes captions flash, group related fragments for display and retain the original motion cues. Keep speaker, scene and answer boundaries intact.
- `pace`: to change speed after synthesis, choose a preset or raw `--factor`. It rewrites `narr/wav` from `narr/raw`, updates `audio_lines.json` and prints `Next: fit -> render -> mix`. For a pre-hash project, verify every legacy WAV against its original text and rate in a copy. Only then use `pace --accept-legacy` with the verified factor. For projects predating pace, the current WAV becomes the raw source. Do not stretch it again if it is already paced.
- To change speech, update the HTML and rerun `prepare` with the same reading files. Review `lines.json` before `synth`. `--only` must include every changed line. Finish all lines before `fit`. Rerun `fit` in a copied folder to recreate local paths. After a change to a prepared take, rerender and mix with that version’s `placement.json`. For a sidecar-only typo, edit and verify only the subtitle file.

## Batch route (external audio)

```bash
python "$S/scripts/narration.py" prepare --html "$W/{slug}.html" --work "$W/narr"      # also writes batchNN_turns.json
# synthesize each batch yourself: one utterance per line, silence between lines (>= ~0.85 s works best)
python "$S/scripts/narration.py" split --work "$W/narr" --audio batch01=/path/a.mp3 [batch02=...] --factor 1  # already at the approved pace; omit for raw speech
python "$S/scripts/narration.py" fit   --html "$W/{slug}.html" --work "$W/narr"
```

`split` cuts at silences: if the number of long silences equals lines-1 it cuts there ("ok"), otherwise it picks silences closest to the character/word-ratio expectation (DP). A pace column far outside the normal range means a wrong cut: compare with the script and re-synthesize that batch, or use `--skip-head N` if the service reads a title first. `--max-sec` (default 140) controls batch size.

## Readings (pronunciation)

- Keep names literal on screen and in captions. Rewrite **only TTS input** (`assets/readings.<lang>.tsv`, auto-picked). For code, show each name by its spoken onset. Move code and caption highlights with speech. Bind repeats by role, e.g. label vs function in `register("run", run)`. Re-cue retimed audio.
- Per-project additions go in `readings_extra.tsv` (`written<TAB>spoken`), passed with `--readings`; they override the defaults. Longer surface forms are applied first. Several videos in one project share **one** file passed to every `prepare` (rebuild scripts included): a per-video copy silently drops entries added elsewhere (a phrase such as 人が went back to the wrong reading after a rebuild), so after any rebuild read the "changed by readings" list for the expected entries.
- Latin surface forms match on word boundaries; replacements touching CJK text get no extra spaces.
- `prepare --voice` selects the voice unless overridden by `synth --voice`. Otherwise check the selected backend’s language default. Examine `lines.json` for all spoken forms, reading substitutions, Latin words, names and acronyms. Resolve uncertain names before synthesis.
- Japanese: numbers, dates and counters are safest as whole phrases (`2026年3月<TAB>にせんにじゅうろくねん さんがつ`, `40分前<TAB>よんじっぷんまえ`). Brackets are dropped from the TTS script, so add a comma where you need a pause. `/ | ->` become commas, `~` becomes "から", `%` becomes "パーセント".
- English: write spoken forms for acronyms or names that the voice mishandles (`SQL<TAB>sequel`). Currency like `$173.73` is read correctly by the neural voices tested; check the audio.
- Never put readings text on screen.

## Pronunciation review (before the final MP4)

When the backend exposes its predicted reading, compare it with intended
phrases in every cue before synthesis. After a correction, check other
occurrences and unaffected lookalikes, regenerate dependent timings and
audition the changed spans in the final mix. Keep prediction, transcription
and listening evidence separate.

A neural voice can misread a name, a number or a context-dependent kanji (e.g. "人" read as "nin", "行番号" as "kobangō") and nothing in the build notices. Review every video:

```bash
python "$S/scripts/review_narration.py" --work "$W/narr" [--readings "$W/readings_extra.tsv"] [--listen-wav "$W/narr/listen.wav"]
```

0. **Self-review first**: the script only knows its word list, so read the TTS script of every line yourself and list each polyphonic kanji, counter, name, date and number, with the reading you expect and the reading the voice may choose. Add the doubtful ones as phrase-level entries in `readings_extra.tsv` (the bare character would rewrite every use) and add recurring ones to `assets/risky.<lang>.tsv`. Report what you checked.
1. The script lists the risky words of each line (Latin words/acronyms, numbers with counters, context-dependent kanji from `assets/risky.<lang>.tsv`; ja only) and writes `narr/review.md`.
2. Compare risky words in transcripts. Whole-sentence comparisons overflag spelling variants. ASR may normalize a wrong reading back to the expected kanji, even when only one repetition is wrong. Use Whisper (`pip install openai-whisper`), `--transcripts DIR` with `<scene>_<idx>.txt` or `--asr none`.
3. FLAG marks a transcript mismatch. Listen to resolve it. Context-dependent kanji remain in the listening queue even on a match. Without ASR every risky line is queued.
4. Have the user (or yourself, if audio can be played) listen to `listen.wav`, which holds only the flagged and risky lines. Fix a misread with `readings_extra.tsv`, then `synth` (only that line is re-synthesized) -> `fit` -> `mp4` -> `mix`.
5. `listen.wav` can omit cues. Match every cue ID to the take heard at delivery speed, including repeats in questions and answers. Check vowel length, joins with particles, accent, intonation and stray sounds within or between phrases. For a suspect term, locate all occurrences across lessons by caption and reading, including spelling variants. Listen at each timestamp in the delivered MP4s, including reused cuts. Record expected, heard and unchecked occurrences separately. If the text is right but the delivery is off, save the old take and bypass the cache for that line only (`synth --only KEY --force` with the same settings). Compare takes in context at matched speed and volume. Refit and check adjacent speech and subtitles in the final mix. Resolve missing or duplicate reviews. Report machine checks and unheard lines separately.

If a correct reading still sounds stiff and wording is editable, try a conversational version. Preserve quotes and terms being taught. For a deadline, listen without the picture and check the start, whether it counts, the unit and the cutoff. Update the script and captions together for new wording. Keep precise labels on the diagram.

## BGM and mixing

Use fresh, distinct MP4, SRT and optional segment names. A previous render may still be needed as a reference. Verify the actual inputs before reusing a mix. For a legacy placement without hashes, refit in a copy or manually check each take and timing before using `mix.py --accept-legacy`. A hash mismatch, overlap or out-of-range cue needs a corrected placement. Recheck existing files after an interrupted export before choosing new output paths.

```bash
python "$S/scripts/mix.py" --video "$W/{slug}.mp4" --placement "$W/narr/placement.json" --out "$W/{Title}_YYYYMMDD.mp4" [--bgm auto|pad|pop|tech|none|bgm.mp3] [--sfx auto|off] [--lang en]
```

| Item | Default |
|---|---|
| BGM | `auto` (default) = `pop` (bright, 120 BPM). `pad`: synthesized (D-major I-V-vi-IV, 92 BPM soft pad + light arpeggio + bass; calm, can feel sleepy). `tech` (driving, 128 BPM) and `pop` are upbeat synthesized loops (`scripts/bgm_styles.py`; preview: `python bgm_styles.py pop out.wav`). All deterministic, no copyright concern. `none` = no music; a file = looped/cut to length (the user must hold the rights; never download commercial tracks) |
| SFX | `--sfx auto` (default) mixes subtle synthesized UI sound effects (`whoosh` on scene transitions + per-scene `sfx: [{ at: 'L1', kind: 'pop'\|'chime'\|'tick'\|'riser' }]` stored in `placement.json` at `-24 dBFS` peak; `--sfx off` disables) |
| BGM level | RMS -30 dBFS where there is no narration (`--bgm-db`); 8 dB lower under narration (`--duck-db`; 0.12 s down, 0.9 s up) |
| Fades | 2 s fade-in, 4 s fade-out |
| Loudness | -16 LUFS, true peak -1.5 dBTP; AAC 48 kHz stereo 192 kbps; video stream copied (not re-encoded) |
| Subtitles | `.srt` from the on-screen wording and the real timing; long lines are split into cues (<= 2 lines each; about 24 characters/line for CJK, 46 for Latin) |
| Splitting | `--split-mb N` splits the result into parts when larger than N MB (for upload limits) |

## Fallback when TTS cannot be used

Give the user the silent MP4 and the narration script (editor button "Narration script TXT", or `narr/batch01_script.txt`) and ask them to add audio with the tool they have, or to supply MP3s for the batch route. See also [prompts.md](prompts.md).
