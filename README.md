# Agent Skills

A collection of Agent Skills for GitHub Copilot and Claude.

GitHub Copilot と Claude 向けの Agent Skills コレクションです。

## Demo

### OCR Super Surya

![OCR Demo](assets/image.png)

### draw.io Diagram Forge

![draw.io Demo](assets/drawio-demo.gif)

## Skills

<!-- public-skills-table:start -->
| Skill | Description / 説明 |
| --- | --- |
| [agentic-workflow-guide](agentic-workflow-guide/) | Design, review, and debug agent workflows, and decide when a request should use a prompt, instruction, skill, agent, or hook before escalating to multi-agent design. Use for .ag... |
| [ai-cli-benchmark](ai-cli-benchmark/) | Design, run, and review fair performance, token, and cost comparisons across GitHub Copilot CLI, Codex CLI, and direct model APIs. Use for AI CLI benchmark, Copilot vs Codex, ge... |
| [analyze-copilot-sessions](analyze-copilot-sessions/) | Analyze Copilot CLI/App and VS Code session history, model usage, peak days, recurring jobs, and Agentic Workflow runs, or safely prune workspace-scoped local chat history by ag... |
| [animated-infographic](animated-infographic/) | Create reproducible animated infographic GIFs from structured data or measured results, with audience-language labels, explicit timing semantics, representative-frame QA, and a... |
| [apple-app-development](apple-app-development/) | Build, debug and verify Swift and SwiftUI apps on a local or remote Mac with Xcode. Use for macOS, iPhone, Apple Watch, Simulator audio, signing and device testing (Macでアプリ開発、シミ... |
| [archify](archify/) | Create polished, validated architecture, workflow, sequence, data-flow, and lifecycle/state diagrams as explorable standalone HTML with inline SVG, dark/light themes, optional t... |
| [ascii-banner](ascii-banner/) | Generate ASCII-art text banners for terminals, READMEs, and CLI startup messages |
| [azure-brief-report](azure-brief-report/) | Azure の Cost Management と Advisor を読み取り専用で収集し、1〜8 環境の月次 Brief Report（Markdown / PowerPoint / PDF）を顧客向けに生成・検証する。Use when: Azure 利用状況の月次レポート、定例会議用の Brief、コスト増減の原因切り分け、Advisor 推奨の優... |
| [azure-env-builder](azure-env-builder/) | [Alpha] Experimental Azure environment builder for infrastructure and deployment design |
| [azure-infra-validation](azure-infra-validation/) | Build and validate Azure infrastructure in a lab or sandbox using Azure CLI and official Microsoft docs |
| [azure-screenshot-mask](azure-screenshot-mask/) | Mosaic, fill with labeled light gray, or replace in-place with fictitious dummy text (e.g. ContosoApp) environment-sensitive values (tenant, avatar, subscription/resource group,... |
| [azure-troubleshooting](azure-troubleshooting/) | Investigate Azure incidents and service degradations with a read-only workflow using Azure CLI, Resource Health, Activity Log, metrics, resource logs, and official Microsoft docs |
| [azure-update-customer-pptx](azure-update-customer-pptx/) | Build a customer-facing Azure Update PowerPoint from Azure Updates MCP results or a published Update Digest, including customer classification, Japan region stamps, featured upd... |
| [biz-ops-setup](biz-ops-setup/) | Set up or operate a business operations workspace for activity reports, tasks, customer routing, and autonomous collector inbox sync; workIQ is optional |
| [book-writing-workspace](book-writing-workspace/) | Operate a reusable technical book manuscript workspace with writing structure, reader persona SSOT, review rules, and optional Markdown to Re:VIEW/PDF support |
| [browser-bookmark-organizer](browser-bookmark-organizer/) | Safely audit, classify, deduplicate, and reorganize Chrome or Edge browser bookmarks/favorites while preserving toolbar shortcuts, active profiles, and observable sync state. Us... |
| [browser-max-automation](browser-max-automation/) | Use for websites and web apps in browser tabs, including localhost, browser-opened files, signed-in pages and web editions of desktop products. Navigate, fill forms, inspect ren... |
| [check-github-activity](check-github-activity/) | 現在または指定したGitHubリポジトリの新しいIssue、Pull Request、コメント、レビュー指摘をread-onlyで確認し、対応要否ごとに要約する。Use when: 新着Issue確認、新しいPR確認、コメント確認、レビュー返信確認、GitHub更新確認。 |
| [chrome-extension-dev](chrome-extension-dev/) | Chrome/ブラウザ拡張機能開発の包括的ガイド。WXTフレームワーク、Manifest V3、Chrome API、テスト手法、ストア公開（CWS API v2 での提出自動化を含む）をカバー。Use when: ブラウザ拡張機能を作成・修正・公開する時。Triggers on 'ブラウザ拡張機能', 'Chrome拡張', 'browser ext... |
| [code-review-multi-angle](code-review-multi-angle/) | 差分、PR、選択範囲、指定ファイルを多角的にレビューし、既定は read-only、明示指示があれば critic review 後に修正と検証まで行う。日常コードレビューの入口で、`fix` 指定で Fix now / Guard now / Block に分けて最小修正・同根 Sweep・検証まで閉じる |
| [code-review-security](code-review-security/) | 差分、PR、選択範囲、指定ファイルをセキュリティ観点で read-only レビューし、rubber duck / critic review で確認してから高信頼の脆弱性を報告する |
| [code-simplifier](code-simplifier/) | Guide for simplifying and refining code after coding sessions |
| [create-test-request](create-test-request/) | Use when: 会話・設計資料・回答文書から検証タスクを抽出し、別workspaceへ渡すテスト依頼文を作成する。検証後の報告・主要証跡のコピー先と、専用検証環境で許可する変更範囲を確認する。受け手は理解内容と実施項目を返し、承認後に検証する |
| [deck-brand](deck-brand/) | Build a PowerPoint deck in an existing look: Mode A builds on the user's own .pptx/.potx template (keeps master, layouts, theme, Japanese EA fonts); Mode B keeps a reference dec... |
| [deck-motion](deck-motion/) | Make moving slides: storyboard, a motion-graphics production brief (Markdown), an HTML deck with arrow-key motion transitions, and optionally an editable .pptx with native Power... |
| [deck-plan](deck-plan/) | Plan a high-quality PowerPoint deck before any file is built: brief, source handling, section architecture, slide-by-slide plan, production brief, and review/revision prompts, i... |
| [desktop-control](desktop-control/) | Use for Windows desktop apps, running windows, native dialogs and embedded views. Operate authorized signed-in apps, edit fields, switch tabs, save, inspect results or capture s... |
| [document-knowledge-ingestion](document-knowledge-ingestion/) | Read multiple local documents deeply and preserve a source-linked Markdown knowledge library. Use for consolidating notes, books, PDFs, presentations, and screenshots across fol... |
| [drawio-diagram-forge](drawio-diagram-forge/) | Generate draw.io editable diagrams (.drawio, .drawio.svg) from text, images, or Excel. Orchestrates 3-agent workflow (Analysis → Manifest → SVG generation) with quality gates |
| [duck-critic](duck-critic/) | Run a Duck Critic producer-critic loop: you (main) keep producing the plan/code/tests and gate your own work at checkpoints with a different-model critic, revising until it passes |
| [evaluate-waza-copilot-customizations](evaluate-waza-copilot-customizations/) | Waza で個人（~/.copilot）/ ワークスペース / 任意パスの instructions / agents / skills をセットアップ、static/runtime 評価、gate 単体実行、結果要約、report 更新まで行う。 |
| [explain-release-changes](explain-release-changes/) | 前回リリース以降の変更を、コードを知らない人にも伝わる説明文にする。Use when: リリースノートを一般向けに書き直したい、今回の変更を人に説明したい、ブログ/SNS/社内共有向けに変更点を紹介したい、機能の移植元（姉妹repo・参考OSS等）を明記して伝えたい |
| [export-copilot-session-dialogue](export-copilot-session-dialogue/) | Interaction flow: セッション中の対話フロー・使用ツール・手順を構造化して出力。Use when: dialogue, tool flow, handoff, 手順再現。作業ログ・再利用知見の抽出は対象外 |
| [export-knowledge](export-knowledge/) | Reusable learnings: セッション中の再利用知見を構造化し、ドメイン別（microsoft / copilot など）に振り分けて出力。Use when: knowledge, lessons learned, 知見化。作業ログ・対話再現は対象外 |
| [export-session-log](export-session-log/) | Export the current chat session as a structured Markdown work timeline or blog-draft seed |
| [fact-check](fact-check/) | ファイル、選択範囲、貼り付けた本文、URL 一覧に含まれる主張・数値・引用・参照先を 3 フェーズで検証する汎用ファクトチェック。 |
| [generate-news-x-posts](generate-news-x-posts/) | Use when: 当日ニュース、ニュースURL、時事テーマから、事実確認済みのX投稿候補を複数作る。短い日常文や下書きのリライトはこの skill の対象外 |
| [git-commit](git-commit/) | ディスク上の変更を作業単位でコミット（Pushなし） |
| [git-commit-push](git-commit-push/) | ディスク上の変更を作業単位でコミット＆プッシュ |
| [git-pull](git-pull/) | リモートからPullして変更箇所を表示 |
| [goal-loop](goal-loop/) | Run an explicit end-to-end goal loop with frozen Scope/criteria, worker delegation, external verification, evaluator review, and bounded retries |
| [html-pdf-slides](html-pdf-slides/) | Make good-looking slide-style PDFs fast with HTML + headless Chrome instead of PowerPoint: a ready 1280x720 template (Microsoft-style cover / content slide / ending), a render s... |
| [humanize-writing](humanize-writing/) | Remove AI-generated tone and make writing sound more human in Japanese and English |
| [ime-dictionary-manager](ime-dictionary-manager/) | Manage the Windows Microsoft IME Japanese user dictionary via PowerShell. Use for IMEの単語登録, ユーザー辞書の整理, 短縮よみ, 変換候補の検索・追加・変更・削除, reviewed batch edits, backups and recovery. Exclud... |
| [integrate-external-knowledge](integrate-external-knowledge/) | Use when: 他案件、会議メモ、チャット、資料、URLから再利用可能な知見を抽出し、指定フォーカスまたは現在のworkspace目的に合わせて既存ナレッジへ整理・統合する |
| [local-media-transcription](local-media-transcription/) | Transcribe local MP4/M4A/MP3/WAV/WEBM audio or video with ffmpeg and Whisper, then optionally produce diarized transcripts, customer-facing meeting minutes, action items, and PP... |
| [microsoft-forms-builder](microsoft-forms-builder/) | Create and configure Microsoft Forms surveys through an owned browser session (Playwright over CDP): title, description, text/choice questions, free-text 'Other', required flags... |
| [microsoft-graph-gateway](microsoft-graph-gateway/) | Route Microsoft Graph work from VS Code |
| [ocr-super-surya](ocr-super-surya/) | GPU-optimized OCR using Surya |
| [opportunity-factory](opportunity-factory/) | Run a reusable opportunity-to-artifact workflow: discover unmet needs, set up workspace factories, schedule recurring commander/worker/reporter prompts, batch-refine many items,... |
| [packet-capture-analysis](packet-capture-analysis/) | Use when analyzing pcap or pcapng files, triaging network captures, labeling IPs with evidence, generating PNG charts, or writing packet analysis reports. Keywords: pcap, pcapng... |
| [peer-feedback](peer-feedback/) | 同僚への半期ピアフィードバック下書きを自動生成する。workIQ で 1:1 チャット・グループチャット・メンション・共通会議・メール・SPO の履歴を収集し、6項目テンプレートに沿ってポジティブかつプロモーション志向で起票する。Use when: ピアフィードバック, フィードバック下書き, 同僚評価, 半期フィードバック, 360度フィードバック。 |
| [permission-max](permission-max/) | Reduce repeated permission prompts across Microsoft Scout, Copilot CLI, and host tool confirmations with user-approved settings and explicit before/after verification |
| [poc-workspace](poc-workspace/) | Create and manage single-topic PoC, validation, investigation, or comparison workspaces (formerly named project-workspace), including meeting notes in an existing one. Use for a... |
| [power-automate-ops](power-automate-ops/) | Operate and verify Microsoft Power Automate cloud flows in the browser, and migrate them between environments |
| [powerpoint-automation](powerpoint-automation/) | Create a new PPTX from a manuscript, outline, or content.json; convert articles into slides, translate or rebuild a deck, or edit an open deck with COM. Use for actual PPTX prod... |
| [project-workspace](project-workspace/) | Set up dedicated project workspaces and coordinate meeting notes, actions, and workstreams for ongoing customer accounts and internal projects or V-Teams (formerly named custome... |
| [prompt-to-skill-reconcile](prompt-to-skill-reconcile/) | Prompt ファイル (.prompt.md) から Skill へ移行した後に、ワークスペース内の instructions / agents / README / Skill 本文 / スクリプトに残る旧 Prompt 前提の参照と運用手順を点検し、承認後に最小修正する。Use when: Prompt から Skill に移行した、migrat... |
| [receipt-expense-workflow](receipt-expense-workflow/) | Company expense receipt workflow. OCR, rename, sort, summarize, and prepare receipt images/PDFs/videos for D365 expense mapping and attachment, or retrieve missing booking-site... |
| [receipt-tax-ocr](receipt-tax-ocr/) | Organize receipt images and subscription invoice/receipt PDFs for Japanese sole-proprietor or side-business bookkeeping: extract evidence, rename files, and update monthly memos... |
| [record-work-notes](record-work-notes/) | Use when: 作業メモ、事象別ログ、調査・相談・確認・実装・トラブル対応の経緯を残す。会話と作業結果を既存記録へ整理し、継続案件・時系列・出典・残事項を追える形で保存する |
| [refactor-context](refactor-context/) | 指定した instruction / agent / skill の重複・矛盾・冗長性と配置を整理し、統合・分割・参照化の要否を判断する。単一ファイルや workspace / user 横断のコンテキスト最適化に使い、新規 workflow の設計・構築は扱わない |
| [refine-product-100](refine-product-100/) | プロダクトを反復改善するときに使う。前回の結果から改善軸を選び、修正・検証・記録する。初見で説明なしに使えるか、対価を払う理由があるかの検証にも対応。plan / review / dry-run は変更しない。配布は明示依頼か事前承認のある Issue 解消時に限り、品質確認後に公開状態の検証と該当 Issue のクローズまで進める。 |
| [reply-test-to-requester](reply-test-to-requester/) | Use when the user asks to turn a finished or paused PoC / validation into a report for the requester: 依頼主向けレポート, 検証結果のご報告, 依頼元への返信, コピペできる報告文, summary-for-requester, 試したこと・結果・サマ... |
| [retro-private-skills](retro-private-skills/) | Reflect reusable learnings into a private Agent Skills repository, align affected skills' frontmatter with their workflows, keep the generated skills index README current, and c... |
| [retro-user](retro-user/) | Reflect verified incident or session learnings into personal Copilot or Codex instructions and configuration. Invoke explicitly for Retro User, user-wide retrospective, 個人設定の知見反... |
| [retro-workspace](retro-workspace/) | Reflect reusable learnings into the selected workspace's authorized instructions and automation assets, such as AGENTS.md, copilot-instructions.md, scoped instructions, scripts,... |
| [review-security-structure](review-security-structure/) | Review owned or authorized code for security using structure-first evidence: AST/structure maps, call graphs, complexity, Source/Sink flow, and defensive findings |
| [review-workflow-runtime](review-workflow-runtime/) | ワークフロー定義と参照 scripts/hooks/validators を横断し、実行時ロジック・I/O・冪等性・冗長処理・検証ゲートをレビューし、低リスク修正まで行う |
| [review-workflow-structure](review-workflow-structure/) | ワークフロー設計資産としての agent / instruction / skill / AGENTS を横断レビューし、SSOT・整合性・構造の問題を検出する |
| [rewrite-x-post](rewrite-x-post/) | Use when: 短い日常文、下書き、思いつき、愚痴、感想、作業ログ、近況を、本人らしさを残したX投稿候補へリライトする。ニュース起点の投稿生成はこの skill の対象外 |
| [schedule-management](schedule-management/) | Manage calendars and find restaurants or cafés (お店探し, カフェ探し, 飲み会の候補, どっかいいとこ). Use for LINE chats, screenshots and area changes about where to eat or drink, even without a sched... |
| [screenpresso-troubleshoot](screenpresso-troubleshoot/) | Screenpresso のシステム音声録音エラーを調査し、64 ビット側の wavemapper 登録欠落時だけ復旧する。Screenpresso の音が録れない、システム音声録音エラー、BadDeviceId calling waveOutOpen の調査・復旧を依頼されたときに使う。 |
| [session-handoff](session-handoff/) | Create a compact handoff note for another session. Use for セッションを閉じる, 引き継ぎを作る, 伝言を作る, create/export a handoff, or resume later. Do not create another handoff when a pasted note... |
| [share-session-learnings](share-session-learnings/) | Use when: 今の一連の作業で得た改善点・反省点を、他セッションや別 repo へ渡す共有メモにしたい。命令文ではない叙述の報告として書き、横展開の実装はしない |
| [single-html-forge](single-html-forge/) | Generate a single self-contained HTML file — a horizontal slide deck, a vertical-scroll explainer document, or a fixed-canvas summary image — with zero external runtime dependen... |
| [skill-creator-plus](skill-creator-plus/) | Create or review a reusable skill (SKILL.md) that packages a workflow, and decide whether the request should be a skill instead of a prompt, instruction, agent, or hook |
| [skill-finder](skill-finder/) | Search, install, and manage Agent Skills locally and from GitHub, then help decide whether the task really needs a skill or another customization primitive |
| [smart-ex-receipts](smart-ex-receipts/) | Look up Smart EX (スマートEX) Shinkansen purchase and refund history in Codex, and export and reconcile existing receipts when asked. Use for スマートEX領収書, 新幹線の領収書が足りない, or スマートEXの返金照合... |
| [sync-copilot-customizations](sync-copilot-customizations/) | ~/.copilot の instructions、手動参照メモ、agents を、公開 repo（Agent-Customization）の .github へ安全に同期する。syncToGlobal の分類と機密監査を通し、公開前に差分を提示して承認を取る。skill は対象外（private skills repo の retro / sync... |
| [sync-public-skills](sync-public-skills/) | Synchronize curated Agent Skills across approved repositories with policy checks and verification |
| [teams-desktop-automation](teams-desktop-automation/) | Prepare and verify Microsoft Teams desktop chat drafts with Windows UI Automation, stopping before send. Use for Teamsチャット下書き, デスクトップTeams操作, 宛先確認, メッセージ入力, or when Teams Web/CD... |
| [teams-photo-export](teams-photo-export/) | Export photos and inline images from Microsoft Teams chats or channel threads into dated local folders |
| [tweet-x-csa-microsoft](tweet-x-csa-microsoft/) | X 投稿文（ポスト案・ツイート文）を、日本マイクロソフト CSA の視点でフォーマルに作る。Microsoft / Azure / VS Code / GitHub Copilot の話題向け。ニュース起点の投稿生成と短文リライトは対象外 |
| [update-slide-json-pdf](update-slide-json-pdf/) | Design and build a one-update-one-slide pipeline that stores each slide as schema-validated JSON, renders it to a PDF page with HTML + headless Chrome, and lets a static site me... |
| [video-context](video-context/) | Turn source material into narrated slide-based MP4s, including YouTube educational series, certification lessons and quizzes, with subtitles and optional VOICEVOX mascot or avat... |
| [video-course-plan](video-course-plan/) | Plan a single educational video or a course from scratch, or redesign existing teaching materials into a video syllabus with a quality audit and pilot brief |
| [video-explainer](video-explainer/) | Create an explainer, product demo or motion video (MP4, narrated, music only or silent) from docs, articles, research or demo recordings, in 2D diagram, 3D motion (Three.js), or... |
| [video-hype](video-hype/) | Produce a 45-second code-rendered release hype video (1920x1080, 60 fps, synthesized music, no voice-over) from a product's changelog, plus a 280-character post. Use for 告知動画, 新... |
| [video-watch](video-watch/) | Prepare video URLs or local video files for GitHub Copilot analysis by extracting captions, sampled frames, contact sheets, and a prompt packet |
| [visualize-as-infographic](visualize-as-infographic/) | Create colorful infographic PNGs from a conversation, topic, file, skill, or workflow |
| [voice-generator](voice-generator/) | 日本語の台本からローカルでナレーションWAVを作る。長文の分割・結合、複数話者の対話、SRT字幕、話速の変更、誤読候補の確認・部分再生成、同梱6声の試聴・読み上げ、VOICEVOXの声の調整、用途別の新しい声の設計、本人音声の登録、採用した声のグループ登録・番号指定・比較試聴、保存した声で別の文を読み上げる依頼に使う。一般の音声の文字起こし、動画編集、... |
| [vscode-extension-guide](vscode-extension-guide/) | Guide for creating VS Code extensions and plugins from scratch through Marketplace publication |
| [web-accessibility](web-accessibility/) | Build and review accessible web products using WCAG 2.2 AA |
| [write-tests](write-tests/) | 指定したコードの自動テストを追加・実行するときに使う。既存テストを調べ、正常系・異常系・境界値・状態遷移を計画し、1件ずつ実装して検証する。対象ファイルやパスが不明なら確認する。 |
| [x-post-research](x-post-research/) | Research public X posts from keywords, hashtags, OR queries, domains, post screenshots, or known post URLs, then verify linked primary sources, official docs, repositories, benc... |
| [x-twitter-browser-ops](x-twitter-browser-ops/) | X/Twitter browser analysis and explicitly approved mutations. Use for follower/following/mutual/verified analysis, X saved-post folder management, content/profile operations, or... |
| [youtube-studio-upload](youtube-studio-upload/) | Upload videos (.mp4) and timed subtitles (.srt) to YouTube Studio through a visible dedicated browser, with chaptered descriptions, channel verification, completed-media checks... |
<!-- public-skills-table:end -->

## Usage / 使い方

### 🚀 Recommended: Agent Skill Ninja (VS Code Extension)

Install the **Agent Skill Ninja** extension for easy skill management:

**Agent Skill Ninja** 拡張機能でスキル管理が簡単に：

**[📦 Agent Skill Ninja - VS Code Marketplace](https://marketplace.visualstudio.com/items?itemName=yamapan.agent-skill-ninja)**

- 🔍 Browse and search skills / スキルの検索・閲覧
- 📥 One-click install to your project / ワンクリックでプロジェクトにインストール
- 🔄 Auto-update installed skills / インストール済みスキルの自動更新
- 📋 View skill details and documentation / スキル詳細とドキュメントの表示

### [desktop-control](desktop-control/) — Windows GUI testing / Windowsアプリの画面検証

Test a trusted Windows app on a separate desktop, then compare screenshots at the same window sizes before and after a fix.

作業中のウィンドウを切り替えずに、テスト用アプリを別のデスクトップで起動します。Tkinter・WPF・WinFormsでは、ウィンドウの大きさを変えながら入力やボタン操作を試し、スクリーンショットで文字切れや重なりを確認できます。Electron・WebView2ではオフラインのHTML画面を検証できます。

1. Agent Skills Ninja で `aktsmm/Agent-Skills` の `desktop-control` を検索し、インストール先を選びます。
2. Windows x64 と 64 ビット版 Python 3.10 以上で、まず [実行環境](desktop-control/references/usage.md) を確認します。以下は Python ランチャー（`py`）を使い、Copilot の個人用フォルダーに入れた場合の PowerShell の例です。基本操作に MCP は不要です。

   ```powershell
   $cli = Join-Path $HOME '.copilot/skills/desktop-control/scripts/desktop.py'
   py -3 -I -B $cli doctor
   ```

3. `doctor` の結果が `ok` なら、エージェントに次のように依頼します。

   > desktop-control で付属の WPF 登録フォームを裏で起動し、架空のデータを入力して登録後の表示を確認して。

   > desktop-control でこのフォルダーの Tkinter アプリを 800×600 と 1280×720 で撮影して。保存ボタンの文字が切れていたら修正し、同じサイズで再撮影して修正前後を比較して。

隔離デスクトップでもファイルやネットワーク、クリップボードは共有されます。信頼できるテスト用ビルドと架空のデータを使ってください。詳しくは [自作アプリの検証手順](desktop-control/references/folders.md) と [対応範囲](desktop-control/SKILL.md) を参照してください。

### Manual Installation / 手動インストール

Copy the desired skill folder to your project's `.github/skills/` or `.claude/skills/` directory.

使いたいスキルフォルダをプロジェクトの `.github/skills/` または `.claude/skills/` にコピーしてください。

```bash
# Example / 例
cp -r skill-finder /path/to/your/project/.github/skills/
```

## Structure / 構成

Each skill follows this structure / 各スキルは以下の構成です：

```
skill-name/
├── SKILL.md          # Skill definition / スキル定義
├── LICENSE.txt       # License / ライセンス
├── references/       # Reference files / 参照ファイル
└── scripts/          # Helper scripts / ヘルパースクリプト
```

## Renamed skills / 名前を変えました

Skill names now follow `output-role` (`deck-*` for slide decks, `video-*` for videos). Old folder URLs no longer resolve; use the new names below.

スキル名を「出力形式-役割」にそろえました（スライド系は `deck-○○`、動画系は `video-○○`）。旧名のフォルダーへのリンクは開けなくなったので、下の新名を使ってください。

| Old name / 旧名 | New name / 新名 | Display name / 表示名 |
| --- | --- | --- |
| `powerpoint-planning` | [deck-plan](deck-plan/) | スライド設計 |
| `repurpose-deck-from-reference` | [deck-brand](deck-brand/) | テンプレート・既存資料の体裁で作る（テンプレートから作るモードを統合） |
| `explainer-video-generic` | [video-explainer](video-explainer/) | 解説動画づくり |
| `context-to-video` | [video-context](video-context/) | 文章から動画化 |
| `release-hype-video` | [video-hype](video-hype/) | リリース告知動画 |
| `project-workspace` | [poc-workspace](poc-workspace/) | PoC・検証・比較の作業フォルダー（1テーマで終わる作業） |
| `customer-workspace` | [project-workspace](project-workspace/) | 顧客案件・社内 PJ / V-Team の継続管理（受信箱・議事録・宿題・ワークストリーム） |

**Note:** `project-workspace` now points to the former `customer-workspace` (ongoing operations), not the former `project-workspace` (PoC / validation; now `poc-workspace`). The two names were swapped.
`project-workspace` は旧 `customer-workspace`（継続管理）を指します。旧 `project-workspace`（PoC・検証）は `poc-workspace` に変わりました。名前が入れ替わっています。

New: [deck-motion](deck-motion/) (動くスライド: アニメーション・変形付き). Details are in [CHANGELOG.md](CHANGELOG.md).

## License / ライセンス

Each skill has its own license in `LICENSE.txt`. Please refer to the license file in each skill folder.

各スキルは個別のライセンスを持ちます。各スキルフォルダ内の `LICENSE.txt` を参照してください。

- **Self-created skills / 自作スキル**: CC BY-NC-SA 4.0
- **External skills / 外部由来**: Original license retained (MIT, Apache 2.0, etc.)

## Author / 作者

yamapan ([@aktsmm](https://github.com/aktsmm))
