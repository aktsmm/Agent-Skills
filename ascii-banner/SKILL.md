---
name: ascii-banner
description: "Generate ASCII-art text banners for terminals, READMEs, and CLI startup messages. Use when a user asks for an ASCII banner, text art, バナー, アスキーアート, or a decorative header for a script/README."
argument-hint: "バナーにしたい文字列、用途（README / CLI 起動メッセージなど）"
user-invocable: true
license: CC BY-NC-SA 4.0
metadata:
  author: yamapan (https://github.com/aktsmm)
---

# ASCII Banner

短い文字列を ASCII アートのバナーへ変換する。

## When to Use

- README の見出しや CLI 起動メッセージに装飾バナーを入れたいとき（`ASCII banner`, `テキストアート`, `アスキーアート`, `バナー`）

## How to Generate

1. `pyfiglet` が使えるなら最優先: `python -c "import pyfiglet; print(pyfiglet.figlet_format('TEXT'))"`。未導入なら `pip install pyfiglet` を提案する（ユーザー確認後）。
2. `figlet` CLI が使えるなら次点。
3. どちらも無ければ、`=` / `|` / 角 `+` の枠で中央寄せした簡易バナーを自前で作る（横幅は文字列長 + 左右パディング 4 以上）。

## Output Rules

- 生成結果は ` ```text ` コードブロックで囲み、どの方式で生成したかを 1 行添えるだけにする
