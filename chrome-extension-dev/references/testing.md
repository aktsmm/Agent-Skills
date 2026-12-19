# テストガイド

ブラウザ拡張機能のテスト戦略（Vitest + Playwright）。

## Vitest（WXT）

`chrome` を手書きで `vi.stubGlobal` するより、WXT の Vitest プラグイン `WxtVitest()`（`wxt/testing/vitest-plugin`、`vitest.config.ts` の `plugins` に追加）を使う（[Unit Testing](https://wxt.dev/guide/essentials/unit-testing)）。

- `browser` が `@webext-core/fake-browser` のインメモリ実装で polyfill されるので、`storage` などはモックせずに実際の挙動で検証できる。テストごとに `fakeBrowser.reset()`（`wxt/testing/fake-browser`）。
- `wxt.config.ts` の Vite 設定、auto-import、`import.meta.env.BROWSER` などのグローバル、`@/*` エイリアスも反映される。
- `#imports` 由来の関数をモックするときは実パスを指定する（例: `vi.mock("wxt/utils/inject-script")`）。実パスは `.wxt/types/imports-module.d.ts` で確認する（無ければ `wxt prepare`）。
- fake browser は実ブラウザの制約（シリアライズ、権限、SW 終了）を再現しない。境界は E2E で確認する（下記）。

## Playwright E2E

- 拡張は `launchPersistentContext` でのみ読み込める。Chrome / Edge 本体はサイドロード用フラグを削除済みなので、Playwright 同梱の Chromium を使う。
- `channel: "chromium"` を指定すれば headless でも拡張が動く（headed も可）。
- 拡張 ID は SW の URL から取る（`context.serviceWorkers()` が空なら `waitForEvent("serviceworker")`）。
- MV3 SW は約 30 秒で停止・再起動されるが、Playwright の Worker ハンドルは再起動をまたいで有効。停止の瞬間に実行中だった `evaluate()` は `Service worker restarted` で失敗し得る。

- Playwright の `launchPersistentContext("", { channel: "chromium", args: ["--disable-extensions-except=<build>", "--load-extension=<build>"] })`（`<build>` は `.output/chrome-mv3`）をフィクスチャ化し、`context.close()` で後始末する。

- ポップアップやサイドパネルは `chrome-extension://<id>/<page>.html` を直接開いて検証する。実際のサイドパネル UI の開閉は自動化に制約がある。
- CI では `npm run build` の後に E2E を走らせ、失敗時は `playwright-report/` を artifact として保存する。

## WXT Typecheck

WXT の生成型を含めた型検査は、root `tsconfig.json` や `.wxt/tsconfig.json` だけでは不足することがある。専用 `tsconfig.typecheck.json` を用意し、`.wxt/wxt.d.ts` と必要な browser API 型を include する。

```json
{
  "extends": "./tsconfig.json",
  "compilerOptions": {
    "noEmit": true,
    "types": ["wxt/client", "chrome"],
    "jsx": "react-jsx"
  },
  "include": ["**/*.ts", "**/*.tsx", ".wxt/wxt.d.ts"]
}
```

`entrypoints/` 配下に補助 `.d.ts` を置くと WXT が entrypoint と誤認することがあるため、shim は root か型専用フォルダに置く。

## テスト Tips

### 実ブラウザ境界のテスト

- 一覧に操作を追加する拡張は、対応サイトごとに画像の遅延読込や行の並べ替えを再現する。同じ項目の再描画でボタンが重複せずフォーカスが保たれるか、別項目への行の再利用で古い操作が残らないかを見る。保存機能があれば、押した項目の識別子と値を詳細画面・再読込後の保存先まで照合する。
- `chrome.scripting.executeScript({ args })` に `undefined` を渡すと実 MV3 では引数のシリアライズで失敗し得る。mock の成功だけで完了にせず、未承認操作を含む実拡張テストで注入できることを確かめる。
- `chrome.downloads.download()` が返す ID は保存完了ではない。対象 ID の `onChanged` と初期 `search` で `complete` / `interrupted` を判定し、期限を設ける。E2E では保存本文と推奨ファイル名を確認し、一時ブラウザの GUID 名や汎用アイコンで利用者プロファイルの保存結果を判定しない。
- E2E フィクスチャが `chrome.storage` へ入れる初期値は現行スキーマに合わせる。保存形式を変えたら、旧形式の移行は単体テスト、新形式は E2E で確かめる。古い種はアプリではなく文言の assertion で落ちる。
- UI の構造（折りたたみ・移動）や裏の自動動作を変えたら、単体テストが通っても実拡張の E2E を回す。折りたたんだ要素は期待どおり見えず、パネルを通常タブとして開く E2E では「アクティブなタブを読む」処理がパネル自身を対象にして状態表示が消えることがある。対象タブを前面に戻し、状態が出てから計測する。
- Node ESM のスクリプトが別フォルダの Playwright を絶対パスで import すると、Windows では `ERR_UNSUPPORTED_ESM_URL_SCHEME`（`d:` を scheme と解釈）になる。`file:///` の URL で import する。
