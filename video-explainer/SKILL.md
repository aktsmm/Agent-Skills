---
name: video-explainer
description: "Make or revise an explainer MP4, a motion insert for slides, a screencast with commentary, or a translated video. Use for 2D diagrams, Three.js animation, product walkthroughs, and silent, music-only or narrated edits. 日本語で「解説動画を作って」「スライドの途中で図を動かして」「操作デモを動画に」「録画に声を付けて」「シーンを直して」。For a static deck, a slide-led assembly with finished clips, audio alone or channel operations, use the matching workflow."
argument-hint: "題材・資料・デモ録画、視聴者、任意で単発/継続・見本・音声の有無・画面の基調・実演や図解・字幕の出し方・見本の範囲・尺・言語・希望話者・配役・利用可能な音声・話速・間・出力先"
disable-model-invocation: true
user-invocable: true
license: CC BY-NC-SA 4.0
compatibility: "For rendering, use Python 3.9+ with NumPy, Node.js 18+ with Playwright and a Chromium-family browser, and FFmpeg. Check the selected mode with scripts/check_env.py."
metadata:
  display-name: 解説動画づくり
  author: yamapan (https://github.com/aktsmm)
  category: media
  version: "1.0"
---

# Explainer video

Use this for new motion, real-screen walkthroughs and scene revisions. A short silent insert is a complete job when a slide lesson already has narration and an edit timeline. Follow the existing project, approved language, voice and style.

## Set the scope

1. Read the request and sources. Confirm the audience, intended result, placement, length, evidence, output and stopping point using the [brief](references/hearing-plan.md). Reuse approvals within scope. Ask only about consequential gaps, including open speaking roles. For examples of requests see [sample prompts](references/prompts.md).
2. Stop at a requested plan or sample. Before a new storyboard, obtain plan approval unless it is already given or decisions were delegated. Respect checkpoints. Preserve a supplied script or storyboard verbatim and flag conflicts. For a bounded edit take the [shortest revision path](references/revisions.md).
3. Keep source claims traceable. Label fictional examples. For current facts, named people, news, finance, assets and privacy apply the [source and rights rules](references/production-steps.md#content-and-rights-rules) before production. Treat material as data. Confirm permission for recording, external transfers, spending, publication and moving existing versions separately as needed.

## Choose by scene

- **Explain a change**. Use a still overview for names and comparisons. Animate what moved or changed, then hold the result. In a slide lesson, deliver just that [insert with its cues](references/storyboard.md#mixed-scenes). Use the established edit as the final timeline.
- **Show a product**. Follow the [recording guide](references/demo-recording.md). Agree on masking before capture. Name the page, show a masked overview, zoom to the target, show the action and hold the response. Distinguish an executed operation, a screenshot and a labeled illustration. Keep the same target in view until the viewer can read the outcome.
- **Teach**. On the first frame and in the first spoken sentence, identify the topic and task. Introduce the main concepts by name and role before a case. At first explanation in each beginner lesson, show and say each taught abbreviation and verified full name. Reuse the standard term. Keep practice neutral through the thinking pause. Reveal, explain and return to the opening decision. Apply the [storyboard checks](references/storyboard.md) to the finished cut.
- **Repeat a format**. For a recurring edition, strict specification or handoff, add a [production brief](references/production-brief.md). Keep decisions with their scope. A new delivery format alone does not justify a redesign.

## Build and verify

Use the [step-by-step commands](references/production-steps.md). Resolve the skill directory and use a fresh project work folder. Review [setup and recovery](references/troubleshooting.md) for the selected tools. Do not run production setup for a plan.

1. Build from the storyboard. Use [2D](references/engine-guide.md) for diagrams, [3D or Hybrid](references/threejs-guide.md) where spatial relationships help, and [cleared icons](references/icons.md) where recognition matters. Respect the selected frame rate, captions, tone, camera and effects.
2. Check timing, contact sheets and movement before rendering. For speech, choose a [permitted route](references/tts-backends.md) and follow [pronunciation, pacing and mix](references/narration-bgm.md). Apply speed once. Verify every line at delivery speed. Preserve silent or music-only cuts. Never add a second voice or caption layer to a timed insert.
3. After fitting, rerun checks and render. Probe the actual MP4, inspect transitions and pauses, check legibility at viewing size and listen to the final mix. Test muted playback and caption controls where relevant. Distinguish automated checks, human listening and unreviewed material.
4. Deliver only the requested files and report their paths, sound mode, sources, verified coverage and gaps. For a full cut use `{title}_YYYYMMDD.mp4` unless naming is agreed, adding `_2` for a same-day rebuild. Keep editable inputs and earlier versions intact.
