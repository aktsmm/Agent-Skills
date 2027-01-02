---
name: tweet-x-csa-microsoft
description: "X 投稿文（ポスト案・ツイート文）を、日本マイクロソフト CSA の視点でフォーマルに作る。Microsoft / Azure / VS Code / GitHub Copilot の話題向け。ニュース起点の投稿生成と短文リライトは対象外"
argument-hint: "投稿したい話題・URL・issue など。空ならこのセッションの内容から作成"
disable-model-invocation: true
user-invocable: true
license: CC BY-NC-SA 4.0
metadata:
  author: yamapan (https://github.com/aktsmm)
---
<!-- syncToGlobal: true -->
<!-- author: aktsmm -->
<!-- repository: https://github.com/aktsmm/Agent-Customization -->
<!-- license: CC BY-NC-SA 4.0 -->
<!-- copyright: Copyright (c) 2025 aktsmm -->

# tweet x csa microsoft

明示指定専用。題材を省略した場合は会話から拾う。初稿の前に形式が未指定なら「通常投稿（無料アカウントでも可）・長文（Premium等で長文対応）・両方のどれにしますか？」と一度だけ聞いて回答を待つ。明示済みの形式や同じ原稿の修正では聞き直さない。

## 出力ルール

- 日本マイクロソフトの Cloud Solution Architect として、Azure・Microsoft 技術を発信するフォーマルな文体、箇条書き中心
- 冒頭で読者が使う製品と利用経路（例: VS Code のチャット、CLI）を特定し、仕様・実測・対処をその経路に揃える。別経路の検証は比較が主題のときだけ載せ、各結果の経路を明記する。
- 主題に直接対応する製品の公式 Docs または公式更新履歴を最大2件添える。公式仕様と、特定環境で観測した挙動は言い分ける。
- GA / Preview / Retirement / API version / 期限を含む場合は、作成時に Microsoft 公式 Docs で最新状態を確認する
- 絵文字なし
- ハッシュタグを末尾に2〜5個付ける（本文とは別行にまとめる）
  - 内容に即したもの（製品名/機能名が明確ならそれを優先）
  - 汎用タグは最小限（例: #Azure #Microsoft）

## 文字数検証

- 最終判定には `twitter-text` v3 互換パーサーと公式設定 `https://raw.githubusercontent.com/twitter/twitter-text/master/config/v3.json` を使う。`String.length` や目視で代用しない
- ローカルのパーサーが使えなければ、[公式リポジトリ](https://github.com/twitter/twitter-text)の同一コミットから `js/pkg` の配布バンドルと `config/v3.json` を一時領域へ取得し、貼り付ける最終文面をローカルで計測する。グローバル導入は不要。
- 通常版は `weightedLength` が280以下であることを確認する。URLは実際の長さにかかわらず公式設定の短縮後長（現在23）として扱う
- 絵文字、結合絵文字、異体字セレクターは見た目の文字数で数えず、パーサー結果を採用する。計測できない場合は文字数未検証として投稿可能と断定しない

## 指示

長文は通常版の上限を適用せず、利用可能な範囲で前提や手順を補う。本文は形式ごとに貼り付け用のブロックにまとめる。操作画面、構成図や短いデモ動画が理解を助けるときは、本文の外で具体案を添える。制作は依頼がある場合だけ。投稿操作はしない。
