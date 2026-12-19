---
name: web-accessibility
description: "Build and review accessible web products using WCAG 2.2 AA. Use when implementing or reviewing forms, dialogs, navigation, keyboard flows, focus management, ARIA, color contrast, responsive UI, or framework-specific accessibility in React/Next.js, Angular, and Vue."
argument-hint: "対象ファイル、画面、コンポーネント、または気になる accessibility 課題"
user-invocable: true
license: CC BY-NC-SA 4.0
metadata:
  author: yamapan (https://github.com/aktsmm)
---

# Web Accessibility

Product 実装や UI レビューで、a11y を後付けの監査ではなく設計・実装フローの中へ入れるための skill。

## When to Use

- Web UI の新規実装・既存 UI の keyboard / focus / form / ARIA / contrast 修正、Dialog・navigation・table・toast・validation の見直し、React / Next.js・Angular・Vue の a11y review、merge 前の a11y 観点レビュー。

## Not the Best Fit

- Web UI ではない extension host / CLI 中心の変更、Markdown 文書だけの改善（GitHub 上の文書 a11y を含む）。
- 既にブラウザ上で再現済みで runtime の証跡収集・検証が主目的のケース（runtime 検証へ切り替える）。

## Operating Principles

- Native HTML first（`div role="button"` より `<button>`）。Native で解けるなら ARIA を増やさない。
- Severity first（`CRITICAL` → `IMPORTANT` → `SUGGESTION`）。Keyboard first（マウスでしか確認していない UI は未完了）。
- Name / role / state を明確にする。指摘は component 単位・flow 単位で束ねる。
- framework 固有の壊れやすい箇所（React の `htmlFor` / re-render での focus 喪失、Angular の CDK `cdkTrapFocus` / `LiveAnnouncer`、Vue の `v-if` 後の `nextTick` focus・`v-html` の sanitize）は framework の流儀で直す。Design system component は利用側でなく component 側で直す。

## Workflow

1. 対象の page / flow / component、主要タスク、入力手段を確認する。
2. blocking（semantics、keyboard、focus、label、error identification、accessible name）を先に直す。
3. pattern（form、dialog、navigation、table、media、notification）ごとに要件を確認し、framework-safe に修正する。
4. contrast、320px reflow、reduced motion、color-only signaling を見直す。
   - 狭い画面でフォームのエラーを出し、入力中と末尾までスクロールした状態で、固定ボタンやソフトキーボードがフォーカス先・エラー・最終行を隠さないか確かめる。選択欄は対象ブラウザで実際に押せる範囲を測る。
5. 直した点、未確認の runtime リスク、残件を短く残す。

## Escalation

- 広い WCAG 棚卸しは [WCAG priority map](references/wcag-priority-map.md) を基準に criterion 単位で行う。
- keyboard flow、dialog、focus return、live region、focus trap、route announce は静的レビューで確定せず、実ブラウザで操作して証跡（操作手順・スクリーンショット・読み上げ結果）を残す。

## Expected Output

- blocking issue を severity 順に並べ、修正は component / flow 単位でまとめる。
- 未検証の runtime 挙動は「推測で完了」にせず明示し、可能な static guard や checklist を添える。

## Reference Map

- Priority and legal baseline: [references/wcag-priority-map.md](references/wcag-priority-map.md)

## Done Criteria

- [ ] Keyboard だけで主要フローを操作でき、focus が見え、閉じた dialog / overlay から適切に戻る
- [ ] Interactive element に accessible name / role / state があり、Form の label・required・error・status message が関連付いている
- [ ] Contrast、reflow、color-only signaling、motion の見落としがなく、framework 固有の a11y regression を確認した
- [ ] 未検証の runtime 挙動があれば明示した
