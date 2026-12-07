---
name: chrome-extension-dev
description: "Chrome/ブラウザ拡張機能開発の包括的ガイド。WXTフレームワーク、Manifest V3、Chrome API、テスト手法、ストア公開（CWS API v2 での提出自動化を含む）をカバー。Use when: ブラウザ拡張機能を作成・修正・公開する時。Triggers on 'ブラウザ拡張機能', 'Chrome拡張', 'browser extension', 'WXT', 'content script', 'service worker', 'side panel', 'Chrome Web Store 公開', 'CWS 提出'."
argument-hint: "作りたい拡張機能、困っている API、対象ファイル"
user-invocable: true
license: CC BY-NC-SA 4.0
metadata:
  author: yamapan (https://github.com/aktsmm)
---

# Chrome Extension Dev

ブラウザ拡張機能開発の包括的ガイド。

## When to Use

- **ブラウザ拡張機能を作りたい**、**Chrome拡張**、**browser extension**
- WXT フレームワークでの開発
- Content Script / Service Worker の実装
- Chrome API（tabs, storage, cookies等）の使用
- Manifest V3 への対応・移行
- Chrome Web Store への公開・更新提出（API v2 でコマンド化する場合を含む）

## 前提

- 既定は **WXT**（Vite ベース、`npx wxt@latest init`、`npm run dev|build|zip`）+ TypeScript。テストは Vitest + Playwright。
- 公式 docs は [WXT](https://wxt.dev) / [Chrome Extension Docs](https://developer.chrome.com/docs/extensions)。
- MV3 の SW は 30 秒アイドル等で終了する。状態は `chrome.storage.session`、定期処理は `chrome.alarms`、DOM は `chrome.offscreen`、`eval()` / リモートコードは不可。

→ API の権限・上限・落とし穴: [references/chrome-api.md](references/chrome-api.md)
→ MV3 の制約: [references/manifest-v3.md](references/manifest-v3.md)

## 権限変更時の注意

> **⚠️ 重要**: `permissions`/`host_permissions`変更後は**拡張機能の再読み込みでは不十分**。
> 削除→再インストールが必要。

## Key References

| トピック                    | リファレンス                                           |
| --------------------------- | ------------------------------------------------------ |
| Chrome API 詳細             | [references/chrome-api.md](references/chrome-api.md)   |
| Manifest V3                 | [references/manifest-v3.md](references/manifest-v3.md) |
| テスト                      | [references/testing.md](references/testing.md)         |
| 公開                        | [references/publishing.md](references/publishing.md)   |
| 提出の自動化（CWS API v2）  | [references/cws-api-v2.md](references/cws-api-v2.md)   |
| よくあるパターン            | [references/patterns.md](references/patterns.md)       |

## Done Criteria

- [ ] WXT プロジェクト構成が正しい
- [ ] 必要な権限が `wxt.config.ts` に設定されている
- [ ] Manifest V3 制限を考慮した実装
- [ ] 開発モードで動作確認済み
- [ ] ビルドエラーがない
