# Production Media QA and Recovery

Apply to long educational episodes and repeated/batch production. Use existing
project tools where available; the bundled PoC builder does not implement these
gates, state transitions or provenance checks automatically.

## Before Expensive Rendering

1. Pin sources, settings, timings and media to one revision through queued QA.
   Keep paths stable through QA. Use one path per FFmpeg `-i` and `-n` for new
   samples. Extra glob matches can become outputs. If cuts mix, check sources
   and repeat affected tests on the intended cut.
   After source/parser edits regenerate JSON and reconcile slide/audio counts and semantic IDs.
2. Render every slide in production. Inspect PNGs or contact sheets at reading
   size for long Japanese labels, tables, empty cells, missing images, title
   clipping and avatar/subtitle clearance. An opaque image margin can hide
   part of a label even when font and width checks pass.
   Match labels across diagrams, captions and chapters (A vs. エー). For grouped lists, mute the overview and recap, hide captions and count the peers. Check that highlighting preserves their relationship and that reused legends and footnotes still match the explanation.
   Keep numbers, units and identifiers together when wrapping. In Japanese,
   use digits for quantities and ordinals unless the style guide says otherwise.
   Preserve idioms, names and literal quotes. Check actual reduced thumbnails
   for readable series and topic labels, any required episode IDs, consistent units and chart scales.
3. Inspect all quiz/thinking/reveal screens, not just the first. Screenshot
   highlights, guide numbers/colors, narration and readable source text must
   identify the same claim; inspect the final overlay, not only the base slide.
   For settings, keep the parent path or scope selector legible through cropping
   and captions. If its value is private, cover it with an opaque, labeled example.
   Check the saved image and transition frames. A visible setting alone cannot confirm it took effect.
4. Check authored and generated spoken text before TTS. Use longest-match-first
   phrase readings; flag unapproved Latin residue for Japanese VOICEVOX, and keep
   display terminology separate. Do not conceal a source issue with normalization.
   Match every cue ID to the take heard at delivery speed, including repeats in
   questions and answers. Check vowel length, word and particle joins, stress,
   intonation and stray sounds in or between phrases even when transcripts match.
   Flag missing or duplicate reviews. Compare suspect repetitions, then replay
   replacements with adjacent speech and captions in the final MP4.
5. Render one representative pilot through TTS, composition and final mixing.
   Review title/body/end credits, actual audio, mouth/blink poses and timing
   before launching the remaining episodes. Compare a reduced-size sequence of
   adjacent frames for repeated layouts, tiny code and competing avatar motion.
   Before, during and after each spoken identifier, check final code and captions for exact spelling, clear emphasis and no early answer. Verify repeated names by role (key vs variable, or both if compared).
   Compare openings at the same beat. In concept lessons, check the topic and task
   on the muted first frame and by ear before the case. Check both before flagging
   late captions. Check the final cut at the first explanation of each target abbreviation
   in each lesson. Can you see and hear the original full name and short form together and explain their role?
   Flag missing or delayed readings. Test the first decision without prior lessons.
   Flag missing layers. For reused or replaced screenshots, try checking the menu and target label in the final cut. A cached slide may still show the old language. At phone size compare the same wrapped cue with controls shown and hidden. Toggle selectable captions. With captions off, look for unused space around a tiny screenshot. Try fitting the image on both axes while keeping key details clear of wrapped captions. Move covered slide text, evidence or avatars and recheck. Flag untested players.
6. Compare speech rates on the same excerpt, matching by cue when durations
   differ. Record the chosen rate and affected lines. For explanation-only
   changes, retime just those lines once from the baseline, keep thinking
   holds fixed and verify both durations at normal player speed.

## Validate the Media, Not Just Metadata

- Match the earliest heading or diagram to the first spoken explanation and decision. For planned expansions, listen for both names at introduction and the customary name on reuse. Compare final speech, captions and diagram with any prior cut. A label cannot replace a required spoken introduction.
- For each term taught for later use, replay its application or recap. Can listeners connect the name to the action? Match the meaning to the diagram and check the exact spelling of any identifier in captions and code. A persistent heading or a match inside code can hide speech that uses only a paraphrase. Log gaps by time and recheck fixes in context. Keep quiz answers hidden until feedback.
- For any voice engine, match repeated words and spelling variants to slide and cue times across lessons. Listen to each occurrence in the final MP4, including reused clips. Record gaps separately from transcript matches. Correct spelling in captions or ASR can mask a wrong reading.

- Check actual decodable duration, audible loudness and unexpected silence; a
  present audio stream may contain a silent fallback. Keep analysis logs:
  suppressing ffmpeg info output can hide `silencedetect`/`volumedetect` results.
- When a series shares music, compare each final mix with the approved track
  and its level relative to speech. Use aligned stems or speech-free passages
  where available. Report any unverified matches. Equal loudness alone cannot
  identify a track.
- Compare source-WAV waveform offsets against decoded final-MP4 audio early and
  late across multiple segments, with actual scene starts, subtitle cues and
  bounded thinking holds. Equal total duration/cue counts cannot exclude growing
  drift. Do not hide drift by shifting only subtitles or widening tolerances.
- Use a common presentation timeline for video, padded audio, captions and avatar
  motion. Verify a suspected concat/encoder cause with a bounded reproduction
  before asserting it; a plausible explanation is not a proven fix. After a
  reading or pace change, rebuild dependent timing, lip sync, captions and chapter links.
  Compare affected audio windows decoded from the final mix with corrected
  source clips, then listen for the intended words. When sample counts agree
  but track ends differ, inspect timestamps after resampling and padding.
  Rebuild timestamps from samples only for a continuous stream with intended
  holds already in the PCM. Never erase intentional offsets.
- In the final MP4, time a dense result from its last essential detail settling
  until it changes. For a pause before a cut, measure from the later of that
  landing and the last spoken word until the cut or next narration, whichever
  comes first. A blank frame or silence on the next slide gives no review time.
  At normal speed, can viewers trace the change? Reveal earlier, simplify or
  hold the result longer. Recheck after a pace change.
  If the narration feels continuous, try measuring from the cut to the next
  audible word as well. Compare both sides of the cut at normal speed,
  counting silence already in the recording once. A subtitle gap alone
  cannot tell you when the speaker stopped or resumed.
- For each in-video question, start the clock once the final spoken cue ends
  and the complete question is readable. Stop at the first visible or audible
  clue, or the next task for deferred feedback. Compare the measured wait with
  the agreed, announced and displayed durations. Check the last neutral frame
  and first frame after the wait. When feedback revisits a wrong choice,
  check that only the right choice carries the correct-answer color on return.
- Inspect actual final-MP4 frames at exact short-cue starts and through thinking
  holds/reveals. Pause each decision after any transient setup cue clears.
  With sound off, can you recover the givens and choices from that frame
  without seeing the answer? Recheck the last hold frame if the layout changes.
  Match each spoken step to the row or field in focus. Check between steps for
  early results, even a change in type weight or color before the mark appears.
  Watch for strokes crossing labels or unrelated choices, especially at line breaks.
  Check the number and placement of accumulated marks at each step.
  A fixed offset can miss the cue. Combine
  periodic samples with sparse boundary frames or bounded batches. If FFmpeg
  rejects a long sum of `select` terms, group them with parentheses or split
  the request. Match exported frame IDs to the full manifest across batches.
- For pixel comparisons, match frame, crop and resampling on both sides.
  Inspect mismatches at native size before changing tolerances. Check that a
  known wrong frame (e.g. the previous caption) fails in the affected region.
- Before encoding, reconcile every scene, line and caption in order against the
  current script and audio timing. Stop on missing, stale or shifted content.
  Preserve all text across wraps, splits and grouped cues. Play the shortest
  and densest runs at normal speed. Group fragments by meaning and keep the
  original word cues for emphasis. Check speech and scene ends separately.
  Extend captions into pauses only by design. Never let grouping cross a
  speaker change, scene cut or answer reveal.
- Check sidecar, embedded and burned-in captions for readability in playback.
  Reopen the saved selectable track and match a timed line to the approved file.
  A language badge can reflect automatic text. If the video also has burned-in text,
  compare the same shot with player captions on and off. Record overlap and player.
- Derive chapters from verified final scene starts and test revised links against
  the intended scene, including any separate preview.
  Seek back to a question in each version. Check captions, transcripts,
  chapter titles and jump labels for early answers up to the
  reveal. Resume and check the first answer cue. Version links by media content even at fixed
  timing. Retest first and last jumps. Label versions and switch both ways,
  checking file and timestamp. For visual-only tests, verify matching final
  audio, captions, duration and holds. Switch at the same instant during
  playback and pause. Replay the lead-in to the decision in the other cut.
  For revised explanations, label the earlier edition separately. Match by
  topic if scenes differ, by utterance start in each cut if retimed. Flag
  unmatched cues. Insertions can shift indexes.
- For compilations, record source hashes and retained frame ranges. Rebase
  captions, chapter starts and quiz holds on the cumulative retained frames
  after cuts. Check both sides of every join for gaps, overlap or clipped
  speech. Verify final sync and required credits where viewers will find them.
- Count complete PCM frames: a WAV header may advertise data absent from the
  payload. Reject premature EOF/partial frames and sample-count mismatches;
  publish a completed output atomically, not a partly written deliverable.
- State review coverage precisely. ASR is machine evidence, not human listening;
  report checked intervals and ambiguities. A failed/missing-argument validator
  run is not a passing validation of the intended input, even if a report says so.

## Provenance and Bounded Rework

Bind source, render/voice configuration and output hashes in a manifest before
cleanup/reuse. Hashing old files afterward proves identity, not origin. Without
verifiable provenance, regenerate media; do not invent an unsafe reuse switch.
After an evidence-export failure, retain a successfully rendered matching MP4
and retry only the failed export. After actual content changes, rebuild affected
outputs and review changed images plus affected neighbors; do not inherit stale
PASS results from a different revision.

## Resumable Batch State

- Run multi-hour jobs independently of the agent session, with PID/command-line
  ownership, append-only logs and machine-readable per-episode state. Verify
  liveness and progress, not PID existence alone; stale PIDs can be reused.
- Use explicit states: planned -> rendering -> pending review -> reviewed, with
  failure/retry states. Rendering success creates pending-review evidence, never
  a reviewed/done marker. Promotion requires final-media QA tied to current hashes.
- Render to a temporary sibling file. After encoder success and media checks,
  atomically replace the target. If a probe failed during writing, repeat it on
  the completed file. Compare hashes before and after playback checks and at
  promotion. Discard results if the movie or tested player changed.
- If reviewers run concurrently, claim one episode with an atomic exclusive
  lock/expiring lease, produce attributable evidence, then complete/fail/release
  the claim. Reconcile stale leases against artifact and process state.
- Before retrying, reconcile expected episodes, artifacts, revisions and current
  ownership. An empty worker reply is not success; retry only unresolved work.
  Keep render/review approvals separate from permission to upload or publish.
- Resolve ffmpeg/ffprobe via configuration/PATH, not a versioned installer folder.
  Profile build versus avatar composition before optimizing; historical GPU
  timing/driver claims are not portable prerequisites.
