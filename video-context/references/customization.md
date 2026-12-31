# Customization

## 声 (edge-tts voice)

| voice                            | 性別/言語         | 印象                  |
| -------------------------------- | ----------------- | --------------------- |
| `ja-JP-NanamiNeural`             | 女性・日本語      | 落ち着き・標準 (既定) |
| `ja-JP-KeitaNeural`              | 男性・日本語      | やや低め・解説向き    |
| `en-US-AvaMultilingualNeural`    | 女性・英語/多言語 | 自然・推奨            |
| `en-US-AndrewMultilingualNeural` | 男性・英語/多言語 | 落ち着き              |

選択済みのオンライン経路でのみ、使用可能な声を確認する。上記は例。

## 配色変更

案件用の描画設定に合わせる。付属ツールの既定例は次のとおり。

```python
BG     = (15, 23, 42)    # 背景
ACCENT = (56, 189, 248)  # アクセント (帯・下線・ドット)
TEXT   = (241, 245, 249) # 本文
MUTED  = (148, 163, 184) # 補助テキスト
```

ブランドカラーで上書きすればOK。

## アスペクト比

付属ツールは横長専用。別の制作経路では解像度、テキスト配置、素材、字幕領域、最終合成を同時に合わせる。

- 16:9 横 (既定): `1920, 1080`
- 9:16 縦 (X/Reels): `1080, 1920`
- 1:1 正方形 (Instagram): `1080, 1080`

縦版は `bullets` を各20字程度から試し、実際の折り返しと読みやすさで調整する。

## フォント

環境変数 `SLIDE_FONT_BOLD` と `SLIDE_FONT_REGULAR` に使用するフォントのパスを指定する。Windows の例。

- BIZ UDGothic (既定)
- `YuGothB.ttc` / `YuGothR.ttc` (Yu Gothic)
- `meiryob.ttc` / `meiryo.ttc` (Meiryo)

## 字幕焼き込み / BGM ミックス

コマンドは [ffmpeg-advanced-filters.md](ffmpeg-advanced-filters.md) を参照。
