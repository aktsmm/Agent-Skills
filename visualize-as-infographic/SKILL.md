---
name: visualize-as-infographic
description: "Create colorful infographic PNGs from a conversation, topic, file, skill, or workflow. Use when: インフォグラフィック, 図解, 挿絵, 章扉, X投稿用画像, OGP, HTML→PNG, visualize session, poster image. Produces self-contained HTML, renders static PNGs, and verifies every image visually before reporting. Not for animated GIFs, architecture/sequence/flow diagrams (editable .drawio or interactive HTML), or HTML slide decks."
argument-hint: "図示する対象（省略時は直近の話題）、任意: 用途・主な閲覧端末・掲載幅・比率・パターン数"
user-invocable: true
license: CC BY-NC-SA 4.0
metadata:
  author: yamapan (https://github.com/aktsmm)
---

# Visualize As Infographic

Turn a conversation summary, topic, file, skill, or workflow into one or more polished infographic PNGs. Generate one self-contained HTML file per pattern, render PNGs, inspect every PNG, fix visual defects, and report usable outputs.

## When To Use

- User asks for `インフォグラフィック`, `図解`, `挿絵`, `章扉`, `X投稿用画像`, `OGP`, `visualize`, or `HTML→PNG`, and the artifact should be shareable as PNG and reproducible from HTML.

## Inputs

- Target: explicit argument if provided; otherwise summarize the latest relevant session context.
- Usage: default to X / SNS; match the requested medium. For inline figures, measure the image slot in the primary reader's layout (account for sidebars), not the whole screen or automatically the narrowest viewport. Flag assumed widths. Estimate displayed type in CSS pixels: `font-size × displayed width / canvas width`.
- When visual preferences materially affect the result, ask once with compact choices: Brightness (default dark / brighter / white background); Signature or title mark (default none / small mark / specify text); Ratio (default X multi-pattern / 16:9 only / square only). `default` is the fallback when the user gives no preference.
- Ask additional clarifying questions only if the output would materially change.

## Output Defaults

- Choose the count and aspect ratio for the story. For alternatives, offer 2-3 different patterns, one HTML per pattern, under `output/<topic>-diagrams/` as `<topic>-<pattern>.html` / `.png`.
- Example ratios: X / SNS 1200x675 and/or 1200x1200; blog OGP 1200x630; chapter insert / book figure matches the book tone (calm, high-readable).

## Design Rules

- Use a consistent licensed icon set for generic concepts and embed its SVG/image assets rather than loading a runtime CDN (avoid Unicode emoji markers in card headings, which render as monochrome outline fallbacks in headless Chromium). For product identities, use permitted official assets, not generated logos.
- Localize labels for the audience. Use natural Japanese for Japanese titles, captions, status and UI labels. Preserve official product names, API fields and proper nouns. On covers and social previews, show unfamiliar acronyms with their full names at a readable size. Avoid literal labels such as `段階で採点` when `定義した基準のどの段階に近いか` is meant.
- Read numeric claims from the source artifact or SSOT instead of retyping them. State the measurement boundary (per request, serial total, end-to-end, estimate, or illustrative vs measured timing) in or next to the image. On time-series or numeric plots, space coordinates proportionally to actual intervals (months/days/values) or explicitly label the axis as non-uniform snapshots so slopes are not distorted.
- Do not populate comparison matrices or legends with "unverified" / "could not confirm" placeholder cells or inconclusive trial rows; verify checkable specs in primary docs first, merge redundant rows, or keep only actionable options and observed rows.
- For a series, lead with the most useful finding. Keep units and bar scales consistent across comparable panels, or label differing scales clearly. Check the smallest intended preview.
- Shorten labels or split dense content by topic rather than shrinking type. For readability edits, keep the palette, hierarchy and comparisons; compare one revision with the original at the same display width before a batch redesign.
- Use one color for one meaning. Show a second axis (e.g. measured versus expected) with line style (solid vs dashed) and a legend. Put a takeaway or decision rule in a full-width band, not as a card in a column grid.
- Set `html, body` to exact poster `width` / `height` and `overflow: hidden`, and put outer `padding` on `body` or an inner wrapper only (setting `padding` on `html, body` applies it to both elements and clips footer notes); use Noto Sans JP for Japanese poster text unless a project style says otherwise; use stable dimensions for cards, badges, rails, and panels, and wrap numbers + units, parentheticals, and short Japanese compounds in `white-space: nowrap` or `inline-block` spans to prevent 1–2 character orphan wraps.
- Match visual register to the genre: for chapter inserts, match the book's calm palette; when adding chapter-opening infographics to a long article, map per-chapter length and existing visuals first so graphics target visual-gap sections rather than short/table-only chapters; for personal or lifestyle stories, prefer warm palettes, inline SVG illustrations, or text-free generated scene art (captioned as illustrative) over heavy dark-bordered spec boxes, and when accompanying an article do not duplicate a prose Markdown table as a table PNG — make the graphic a visual chart or diagram instead.
- Do not add signatures, account names, license text, or skill names unless the user asks. Do not render usage labels or production notes such as `X main`, `best use`, or `list + highlight` in image corners; keep them in the completion report.

## Rendering Procedure

1. Create the output folder.
2. Create independent HTML files. Do not pack multiple patterns into one HTML.
3. Render to PNG. Prefer Python Playwright ([render_infographics.py](./scripts/render_infographics.py)); if Playwright MCP blocks `file://`, serve the output folder with `python -m http.server <port>`. When Playwright is unavailable, render via headless Chromium/Edge (`--headless=new --disable-gpu --hide-scrollbars --force-device-scale-factor=1 --window-size=<w>,<h+140> --screenshot=<tmp>`) and crop `<tmp>` to exact `<w>x<h>`.
4. Clip to the exact viewport rather than `fullPage`, which can capture off-canvas decoration and add white margins.
5. Use `domcontentloaded` plus a short fixed wait if external fonts make `load` or `networkidle` hang.
6. Use `device_scale_factor=1` when the PNG must be the stated size. Use `2` only when high-density output is desired and the larger pixel dimensions are acceptable.
7. Prefer `container-type: inline-size` when only width-relative units such as `cqw` are needed. With `container-type: size`, give the wrapper a definite block size or an intrinsic fallback: full size containment ignores descendants when resolving an auto block size, so the wrapper can collapse to an empty-box height while a descendant's `scrollHeight` stays nonzero.
8. Check DOM `scrollWidth` / `scrollHeight` and bottom-element bounds. Inspect every PNG visually at full size and at target display widths (`view_image`; for large sets, delegate bounded batches to a read-only vision subagent).
9. If the viewer returns only a success message, visual QA is still pending. Report which images remain unseen separately from automated checks; do not recommend them.
10. If any PNG has overlap, clipping, unreadable text, wrong order, unexpected margins, wrong pixel size, or excessive density, fix the HTML or renderer, rerender, and re-inspect before reporting.
11. Clean up after finishing: stop any HTTP server, move stray PNGs from the workspace root into the output folder, keep the source HTML, and delete temporary render scripts unless they are deliverables.

## Visual QA Checklist

- No text overlaps other text, icons, rails, cards, or borders.
- No content (including bottom footer notes after row/height edits) is clipped at the image edge.
- No unintended white margins or oversized canvas from screenshot capture.
- Pixel dimensions match the promised output size unless high-density output was explicitly chosen.
- Step numbers and visual order match DOM / reading order. CSS grid `grid-column` / `grid-row` fixed placement ignores DOM order and is a common cause of scrambled numbering.
- In named comparison plots, label points near their marks or connect them visibly to names at the target embed width; do not make readers decode numbered points from a distant legend alone.
- Card and table text fits without cramped wraps or trailing single-character orphan wraps (e.g. splitting a two-kanji compound across lines).
- Contrast is readable on the final PNG, not just in HTML.
- Generic English UI does not remain in a Japanese artifact unless it is part of a quoted product surface.
- Numeric values, counts, and caveats agree with both the primary report and any accompanying manuscript (do not plot unverified run ordering, unverified per-mode splits, or numbers updated in prose but left stale in HTML); an image shared alone cannot confuse illustrative playback with measured latency.
- Blank or short captures are diagnosed via the wrapper's computed height, not accepted as empty designs.
- The final answer refers to the current infographic request, not an older conversation topic.

## Completion Report

Provide a compact table (PNG / Size / Pattern / Best use), then recommend one image to use first and why in one sentence.

## Do Not

- Do not leave a known-bad PNG as a recommended output.
- Do not invent numeric claims, quotes, or external facts that are not in the source material.
- Do not use hardcoded local absolute paths inside generated HTML.
