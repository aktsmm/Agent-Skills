---
name: video-hype
description: "Produce a 45-second code-rendered release hype video (1920x1080, 60 fps, synthesized music, no voice-over) from a product's changelog, plus a 280-character post. Use for 告知動画, 新機能まとめ動画, リリース告知, release hype video, feature announcement video, or a promo cut for a version. Not for narrated explainers, turning articles or decks into videos, analyzing existing videos, or writing a post without a video."
argument-hint: "製品名、対象リリースまたは変更履歴の場所、強調したい機能。任意: 打ち出し・熱量・動き・音楽・配色(未指定は「おまかせ」)"
user-invocable: true
license: MIT
metadata:
  display-name: リリース告知動画
  author: yamapan (https://github.com/aktsmm)
---

# リリース告知動画（video-hype）

Re-cut a short announcement video around a release's newest features and draft the post that ships with it. The video is code, not footage: an HTML/CSS composition rendered frame by frame in headless Chromium, with a soundtrack synthesized in Node. The template is bundled in `assets/video-project/` and uses a fictional sample brand.

## When to Use

- A release shipped or is about to, and the user wants an announcement video for it.
- The user asks to hype, promote or announce specific features, or wants the matching post.
- Not for: a narrated explainer, converting an article, deck or recording into a video, reading or summarizing an existing video, or a post with no video.

## Procedure

1. **Preflight.** Copy `assets/video-project/` (including its `LICENSE.txt`) into the user's workspace as the working project (default `hype-video/`); never edit the skill's copy. Run `node <skill-dir>/scripts/check_env.mjs --project <project>` (needs Node 22.12+, ffmpeg and ffprobe on PATH, Edge or Chrome, installed dependencies), running `npm install` in the project first. All `npm run` commands below run inside the working project; the helper scripts always live in `<skill-dir>/scripts/`. Stop on missing tools and report them ([verification](references/verification.md)).
2. **Choose the features.** Read the newest released `Added` and `Changed` sections of the product's changelogs (a local checkout, or `gh api repos/<owner>/<repo>/contents/<path> -H "Accept: application/vnd.github.raw"`). Pick: 3 core capabilities (pillars), 6 supporting features as 2 spotlights of 3, and 3 to 6 what's-new tiles (6 fills the grid best). Skip bug fixes and `Unreleased` work unless the user wants a tease. Prefer features shipped on every named platform; lead with the most visual. If the user named the features or the release, use them; if the platform or release is unclear, ask.
3. **Creative brief.** Ask the five choices (angle, energy, motion, music, palette) in one form, each defaulting to `おまかせ (recommended)`; skip choices already stated. Recommend the angle from the features chosen. Reset `src/creative.js` to the template defaults, then apply the answers ([options](references/brief-options.md)).
4. **Write `src/content.js`.** Fill brand, hero, pillars, spotlights and tiles ([contract](references/project-contract.md)). Claim only what the changelog says; a number in a visual needs a source.
5. **Check.** `npm run review`, then open every `out/review/sheet-*.png`. Fix `content.js` until it passes and every scene reads well. The same failure twice means stop and report.
6. **Render and verify.** `npm run render` (about three minutes), then `node <skill-dir>/scripts/verify_mp4.mjs out/hype-video.mp4` (`--silent` for a silent cut). Report the MP4's full path. A gate that could not run is `NOT_RUN`, never "done".
7. **Draft the post** in the reply, never published ([post rules](references/post-drafting.md)); verify length with `node <skill-dir>/scripts/count_post.mjs "<text>"`.
8. **Commit** only when the workspace is a Git repository (otherwise say so). The first time, commit the whole working project, including `LICENSE.txt`, so the cut is reproducible; afterwards only changed sources (normally `src/content.js`, plus `src/creative.js` if the brief changed). Never `out/` or `node_modules/`. No push or pull request unless asked.

## Gotchas

- The template text is a fictional sample: any `Sample App`, `example.com` or sample feature left in `content.js` means the content is incomplete.
- `review` checks text fit, not looks; a pass is not a visual pass. If rendering is blocked (no ffmpeg, registry-blocked `npm install`), frames can still be screenshotted through `window.__seek(t)` on `src/index.html?render`, and the render and spec gates are `NOT_RUN`.
- Scene cuts stay on bars and the soundtrack is arranged around bars 2, 17 and 21; do not move scene boundaries.
- Artwork or footage added later must contain no personal data or private text, removed from the file itself, and an unredacted original is never committed.

## Key References

| Need | File |
| --- | --- |
| Five brief choices and how to apply them | [brief-options.md](references/brief-options.md) |
| Timeline, content fields, limits, copy rules, extending | [project-contract.md](references/project-contract.md) |
| Post length and structure | [post-drafting.md](references/post-drafting.md) |
| Gates, failure routing, committing | [verification.md](references/verification.md) |
| Upstream source, MIT notice, what changed | [upstream-notes.md](references/upstream-notes.md) |
