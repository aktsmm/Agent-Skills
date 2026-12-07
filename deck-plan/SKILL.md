---
name: deck-plan
description: "Plan a high-quality PowerPoint deck before any file is built: brief, source handling, section architecture, slide-by-slide plan, production brief, and review/revision prompts, in consulting or internal-friendly mode. Use for スライド構成を考えて, スライドの骨子を考えて, PowerPoint 構成, 資料設計, ストーリーライン, plan a deck outline, or slide review and revision prompts. Not for building, editing or rendering the .pptx itself, building on a template or reusing an existing deck's look, workshop decks, animated or Morph slides, or videos."
argument-hint: "資料テーマ、読者、用途、スライド数、参考資料、求めるトーン"
user-invocable: true
license: CC BY-NC-SA 4.0
metadata:
  display-name: スライド設計
  author: yamapan (https://github.com/aktsmm)
  source: https://github.com/aktsmm/Agent-Skills/tree/master/deck-plan
---

# スライド設計（deck-plan）

PowerPoint 資料の上流設計 Skill。目的、読者、ストーリーライン、章立て、各スライドの主張、情報階層、視線誘導、生成プロンプト、レビュー観点、修正指示を設計する。

この Skill は PPTX ファイル操作ではなく、資料の構成設計と品質ディレクションを担当する。PPTX 生成、編集、検査、COM Automation、レンダー QA などの実ファイル操作は、構成の合意後にファイルを作る工程へ引き渡す。

## When to Use

- **PowerPoint 構成**, **スライド構成**, **PPT 企画**, **資料設計**, **ストーリーライン**
- 経営向け、顧客向け、社内向け、勉強会、ワークショップ、プロジェクト報告の構成を作るとき
- コンサル風の高密度資料、明るい社内資料、読み物として成立するビジネス資料を設計したいとき
- ローカル PowerPoint、手作業制作、Copilot Chat、PowerPoint for the web / Edit with Copilot に渡すブリーフやプロンプトを作るとき
- 生成済みスライドが AI っぽい、章立てが弱い、視線誘導がない、主張が薄いとき
- 定例・月次の資料を前回版から作り直すとき（持ち越しの更新、前回の経緯、更新点の強調）

## When Not to Use

- PPTX の読み取り、保存、結合、変換、レンダー出力、COM 編集が主目的のとき（テンプレートを保持して作る、参照資料の見た目で別テーマに作り替える作業を含む）。ファイルを作るのは別の工程。
- Word / PDF / Excel など PowerPoint 以外が主成果物、1 枚だけの軽い文章修正、ワークショップ資料の調査から PPTX までの一括作成、アニメーション / Morph 付きスライド、動画づくり。

## Modes

- `consulting`: 経営、顧客、戦略、意思決定、プロジェクトガバナンス向け。結論、根拠、示唆、推奨、リスク、次アクションを明確にする。
- `internal-friendly`: 社内展開、勉強会、ワークショップ、啓発、コミュニティ共有向け。明るく親しみやすいが、子どもっぽくしない。

指定ブランド、テンプレート、Corporate Brand がある場合は mode より優先する。

## Workflow

1. **Brief**: テーマ、読者、利用シーン、読後アクション、避ける表現、希望枚数、参考資料、mode、テンプレートの有無を確認する。足りない項目はまとめて 1 回だけ聞き、既定値（mode は読者で決める: 経営・顧客・意思決定は consulting、勉強会・社内共有・ワークショップは internal-friendly。10 枚前後、日本語、テンプレートなし）を提案する。
2. **Source Handling**: 情報を確認済み事実、仮説、推奨、未確認、human review required に分ける。数字、価格、日付、顧客事実、契約条件を勝手に作らない。
3. **Section Architecture**: スライド単位の前に、3-5 個程度の章立て、Agenda、必要な section divider、まとめを設計する。
4. **Slide Planning**: 各スライドの title、lead sentence、primary message、evidence、supporting detail、quiet note、layout、visual entry point、reading path を決める。日程表では、指定の並べ方がなければ種類をまたいで開催日（年を含む）の昇順とし、日付未定や別資料は後ろに置く。
5. **Outline sign-off**: Workflow 3-4 の結果をチャットに Markdown（Output Patterns の項目）で提示し、ユーザーの合意を取る。合意前にファイルを作らない。
6. **Prompt / Brief Output**: 合意後、ローカル PowerPoint、手作業制作、Copilot Chat、Edit with Copilot などで使える制作ブリーフを出す。テンプレートや既存資料の見た目を使う場合は、そのファイルの場所も brief に書く。明示的な不掲載指示は対象範囲（本文・ノート等）を添えて引き継ぎ、断りがなければ別表現やノートへの移動で復活させない。
7. **Review / Revision**: 生成後は章立て、主張、視線誘導、文字サイズ、カード余白、AI っぽさ、事実性をレビューし、slide-specific revision prompt を作る。

ゼロから起こす資料、多論点の資料、顧客レビューや意思決定を挟む資料では、Workflow 2-4 の中間成果物を 1 つのメモに混ぜず、planning 用フォルダに 4 ファイルへ分けて保存する。詳細は [references/structure-and-storyline.md](references/structure-and-storyline.md) の Planning Artifacts を参照する。

## Output Patterns

Clarifying questions; objective / audience / reader action; mode and tone; section architecture and Agenda; slide-by-slide plan (titles, lead sentences, emphasis); production brief; review checklist and revision prompts; handoff notes.

## Core Rules

- Start from business outcome and reader action; design section flow before slide details.
- Each slide answers one question with one takeaway; title + lead sentence carry the point. For executive/customer decks keep it short, position-taking, readable at a glance; split the slide otherwise.
- Keep assumptions and hypotheses distinct from confirmed facts.
- Verification states (未確認 / 記載なし / 要確認 / 推定) are working notes only: never render them on a slide, especially customer-facing ones. Confirmed → write it; unconfirmable → omit the element.
- Let slide count increase when dividers or split slides improve comprehension. Do not shrink text to hide overload; reduce wording, split, or simplify.
- Use visual hierarchy deliberately: one entry point, clear reading path, quiet caveats.
- For customer-facing, executive-facing, legal, brand, pricing, staffing, timeline, commitment, or customer-specific content, require human review before final use.
- For recurring decks (periodic meeting or status decks rebuilt from the previous cycle): re-verify carried-over statuses, questions and source dates against primary sources, drop topics closed by a prior decision, add a one-line recap per topic, attach a summary to every case ID, and mark changes and key points with one accent (no legend line). Details: [references/recurring-decks.md](references/recurring-decks.md).

## Guardrails

- Never fabricate numbers, prices, dates, customer facts or contract terms; write `[要確認]` when there is no source.
- Get the user's sign-off on the outline before handing off to file building.
- If a referenced file cannot be read or found, say so and ask for the path or a pasted excerpt instead of guessing its content.
- Ask before compressing content to hit a slide count; split slides rather than shrinking fonts below 12pt.

## References

- Structure and storyline: [references/structure-and-storyline.md](references/structure-and-storyline.md)
- Prompting and execution: [references/prompting-and-execution.md](references/prompting-and-execution.md)
- Review and revision: [references/review-and-revision.md](references/review-and-revision.md)
- Recurring decks (carry-over refresh, recap, emphasis, verification results): [references/recurring-decks.md](references/recurring-decks.md)
