# Content Guidelines

Best practices for creating content.json files.

## URL Format (Required)

Reference URLs in slides use `{Document Title} - {URL}` (e.g. `VPN Gateway の新機能 - https://learn.microsoft.com/ja-jp/azure/vpn-gateway/whats-new`), as plain `items` strings. Not URL-only, not Markdown links (they do not render in PPTX), not parentheses (break some URL parsers).

## Bullet Point Guidelines

### Decision-Useful Key Points

For customer-facing summary tables, UPDATE Points, executive summaries, or any `keypoint` field, write the cell as a decision aid, not a label: a concrete object plus one of action, impact, risk, benefit, or evaluation value. Thin patterns such as `参考情報`, `{topic} の参考情報`, `コストを改善`, `活用可能` are not acceptable without a missing object/action.

### Hierarchy Levels

> ⚠️ `items` (string array) is the schema format. `bullets` with `{text, level}` objects (level 0 main, 1 sub; avoid 2) is accepted by `create_from_template.py` but fails `validate_content.py` / `schemas/content.schema.json` for `content` slides. Use it only when sub-levels are required, and expect to skip or adapt schema validation for those slides.

## Image References

`image` field options (`path` / `url`, `position`, `width_percent` / `height_percent`): [template-content-json.instructions.md](instructions/template-content-json.instructions.md#image-embedding).

## URL Priority (Japanese First)

Prefer the `/ja-jp/` URL if it exists; fall back to `/en-us/`.

## URL Hyperlink (Required)

> ⚠️ **Rule**: All URL strings in slides MUST have hyperlinks (`footer_url`, URLs in bullets, reference-URL slides, appendix URLs), set to the URL itself, blue (`RGBColor(0, 120, 212)`), underlined.

### Batch Hyperlink + Title Assignment

When a presentation has many URLs without hyperlinks: extract all URLs from runs by regex, fetch page titles for each, build a URL→Title map, then iterate all runs to set `run.hyperlink.address` and prepend the title. Afterwards count runs with `hyperlink.address` and confirm the total.

## Slide Numbers

The bundled scripts do not read a `settings.slide_numbers` / `date_footer` field. Enable slide numbers and date footer in the template (Insert → Header and Footer) or set them via COM after build.

## Technical Capability Claims

When a presentation claims that AI, agents, automation, or a platform can perform an operational task, include the concrete executable surface behind the claim.

- Prefer a compact matrix: `User goal` / `Command or API` / `Agent role` / `Approval boundary`.
- Name official commands or APIs when known, such as PowerShell cmdlets, REST endpoints, Graph APIs, KQL tables, or browser automation entry points.
- Avoid saying "AI can do this" without showing whether the work is scriptable, API-accessible, or only UI-driven.
- For customer-facing operational decks, keep table text at 12 pt or larger; if a matrix only fits at 8-9 pt, reduce rows or split the slide instead.

## Base File Management (★★ Critical)

**Rule**: Always load the **latest user-modified file** as the base for script modifications. Never revert to an earlier version. If the agent keeps an old base (e.g. `v3.pptx`) while the user edits `v11.pptx`, all manual edits are lost on overwrite. Before each script run, ask or detect the latest file (e.g. by mtime) and save the result as vN+1.

**PowerPoint Sections**: 自動化手順は [IMPLEMENTATION_PATTERNS.md](IMPLEMENTATION_PATTERNS.md#section-headers-slide-sorter-groups) を参照。

---

## Run-Level Text Editing (★ Important)

Text is split across runs, so a paragraph-level `replace()` fails or loses formatting. Join `r.text` of all runs, search in the full text, put the replacement in `runs[0]`, and blank the remaining runs. Run-level edits with nontrivial logic belong in a `.py` file, not inline `python -c` (shell escaping breaks f-strings and pipes).

## Factual Accuracy in Technical Content (★ Important)

**Rule**: Do not rephrase technical documentation in a way that changes the meaning. When the original source uses cautious language ("will be available", "anticipated"), preserve that nuance.

| Original Expression             | ❌ NG Interpretation | ✅ OK Interpretation                     |
| ------------------------------- | -------------------- | ---------------------------------------- |
| "will be available March'2026"  | 3月に自動対応        | 3月に自動化機能がリリース予定            |
| "anticipated timelines"         | 確定スケジュール     | 予定（変更の可能性あり）                 |
| "customer-controlled migration" | 自動移行             | お客様操作による移行                     |
| "no action required"            | 完全放置でOK         | お客様操作は不要（スクリプト更新は必要） |

When in doubt: quote the original text on the slide (italic, gray, small), add "詳細はSRにて" where the exact customer action is unclear, and never assert certainty when the source says "予定" / "anticipated".

## Layout & Visibility (COM Automation)

- Compute positions from `sw` (SlideWidth) / `sh` (SlideHeight), not fixed values (`left=500, width=420` overflows when sw=720).
- Vary mascot/character position and size per slide role (cover: bottom right ~200-220; info panel ~150-180; card 2-col ~100-120; appendix ~80-100) instead of repeating one spot.
- Semi-transparent overlay on background images: alpha 0.55-0.65 for 44pt+ titles, **0.70-0.80** for 16-18pt body, **0.75+** for 13pt notes.
- Operational text ("差し替えてください", "REPLACE EACH EVENT") goes to `slide.NotesPage.Shapes.Placeholders(2).TextFrame.TextRange.Text`, never on the slide face.

### Automated Quality Checks (Done Criteria)

生成後に以下を自動検証する:

1. **はみ出し検出**: `shape.Left + shape.Width > sw` or `shape.Top + shape.Height > sh`
2. **重なり検出**: 画像の矩形とテキストの矩形が 5% 以上重複
3. **視認性検出**:
   - フォントサイズ < 13pt → NG
   - WCAG コントラスト比 < 3.0:1 → NG
   - コントラスト比 < 4.5:1 かつ フォントサイズ < 18pt → 警告
