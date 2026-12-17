---
name: video-context
description: "Turn source material into narrated slide-based MP4s, including YouTube educational series, certification lessons and quizzes, with subtitles and optional VOICEVOX mascot or avatar. Use for 動画化, ブログを動画に, 記事を動画化, PRを動画で説明, 議事録を動画化, 資格解説動画, YouTube教材, 模擬試験動画, ずんだもん動画, VOICEVOX読み確認, or context to video. Not for HTML motion graphics, demo-recording commentary, translation/revision of existing videos, or browser-only uploads."
argument-hint: "入力(URL/テキスト/PR/メモ)、視聴者・言語、単発/シリーズと尺、声(TTS/VOICEVOX)・アバター要否、読み照合は発話JSONL・規則JSON（任意で台本・確認済み発話JSONL）、出力先、公開操作の承認範囲(任意)"
user-invocable: true
license: CC BY-NC-SA 4.0
metadata:
  display-name: 文章から動画化
  author: yamapan
---

# 文章から動画化（video-context）

任意の入力コンテキストを、ナレーション+スライド+字幕+(任意で)アバター付きの mp4 に変換する。

## When to Use

- `動画化`, `解説動画作って`, `ブログを動画に`, `記事を動画化`, `explainer video`, `context to video`
- リリースブログ / PR 説明 / 議事録 / 設計メモ / リリースノート / 学習コンテンツを短尺動画化したい
- YouTube / 社内勉強会 / Teams / X 向けの素材を時短で量産したい
- 顧客向けに出すなら **TTS は Azure Speech 正規版に差し替える** (既定は edge-tts 無料エンドポイント)

## Production Gates

- Educational series: freeze episode count, role, target length, sources and package completion criteria before scripts/rendering; use [educational-series.md](references/educational-series.md) for product-scope and quiz review. Short PoC defaults below do not override an agreed course.
- **VOICEVOX**: [全発話の読み確認・試聴と立ち絵の口パク](references/voiced-mascot.md)。全発話を台本順に原文と合成用の発音かなで突き合わせ、未登録語・複合語の末尾・直後の助詞まで確認する。[自動照合](scripts/check_voicevox_readings.py) の合格だけで済ませない。修正した語は全出現を前後ごと再確認し、変更箇所を完成音声で試聴する。未確認範囲は明記する。
- Review every production PNG and narration before a long render, then inspect actual final-MP4 frames and audio/timeline evidence; JSON/Auto QA or file existence is insufficient. Use [production-qa.md](references/production-qa.md).
- Keep local rendering/review separate from upload, schedule, publication, deletion, paid resources and changed quality criteria; external mutations require approval of exact target/content/state. A render completion marker is never a review approval.
- These extended checks are workflow requirements, not bundled implementations: discover the project's renderer/validators first; do not assume project-only fields or scripts exist here.

## Input Sources

ブログ/記事 URL（本文取得）、貼り付けテキスト、PR / commit diff（`gh pr view` + `gh pr diff`）、議事録・設計メモ、リリースノート、自由プロンプトのいずれも可。ソース取得後は共通で、LLM が `notes/script.json` を書く。

## Stack (all free, local)

台本は LLM、スライドは Pillow（BIZ UDGothic 等）、ナレーションは `edge-tts`（非公式・無料）、動画合成は `ffmpeg`（`imageio-ffmpeg` 同梱バイナリ可）、字幕は `.srt` 自動生成、アバター（任意）は SadTalker（GPU 推奨）+ ffmpeg 楕円マスク。

## Quick Workflow (no avatar)

依存の導入は [references/setup.md](references/setup.md)。台本スキーマは [references/script-schema.md](references/script-schema.md)。

```powershell
# 1. 入力から notes/script.json を生成 (LLM)
# 2. 動画生成 → output\final.mp4 + final.srt
python scripts\build_video.py --project <project-dir>
```

## Avatar Mode (talking-head in corner)

GPU(VRAM 8GB+)があるなら、SadTalkerで右下にアバターを足せる。
**初回セットアップは別 venv (Python 3.10) で 30〜40分**、以降は 1動画あたり +20〜30分。

```powershell
# 既存動画 + 8音声 → アバター合成
python scripts\add_avatar.py --project <project-dir> --face <face.jpg>
# 楕円マスク版を作る
python scripts\ellipse_overlay.py --project <project-dir>
# → output\final_with_avatar.mp4 と final_with_avatar_ellipse.mp4
```

セットアップ・落とし穴・キャラ選び: [references/avatar.md](references/avatar.md)

## Output Layout

```
<project>/
├── notes/script.json                  台本 (LLM が書く)
├── slides/slide_XX.png                1920x1080
├── audio/audio_XX.mp3                 スライドごとのナレ
├── avatar/                            (任意)
│   ├── input/face.jpg                 アバター元写真
│   ├── SadTalker/                     repo + checkpoints
│   ├── venv/                          Python 3.10 + torch cu121
│   └── clips/audio_XX.mp4             各ナレぶんアバター動画
└── output/
    ├── final.mp4                      無印 (スライド+ナレ)
    ├── final.srt                      字幕
    ├── final_with_avatar.mp4          (任意) アバター矩形
    └── final_with_avatar_ellipse.mp4  (任意) アバター円形ワイプ
```

## Defaults

- 解像度: 1920x1080 30fps (16:9)
- 音声: `ja-JP-NanamiNeural` (女性・落ち着き)。男性なら `ja-JP-KeitaNeural`
- スライド数: 表紙 + 本編 5〜7 枚 (合計 6〜8 枚)
- 配色: slate-900 / sky-400 / BIZ UDGothic
- 1スライドあたり 15〜25 秒、合計 2〜4 分

声・配色・フォント・アスペクト比変更: [references/customization.md](references/customization.md)

## Production Use

無料 `edge-tts` は **非公式・SLA なし・商用グレー**。顧客配布や常時運用には:

- ナレーション → **Azure Speech (Neural TTS)** に差し替え
- アバター付き商用 → **Azure TTS Avatar** (Lisa等・公式・$0.30/分〜)

詳細: [references/production-upgrade.md](references/production-upgrade.md)

## Common Variants

- **9:16 ショート版** (X/Reels): `W,H = 1080, 1920`、ナレを 60 秒に圧縮
- **字幕焼き込み**: ffmpeg `subtitles=final.srt` フィルタで動画に焼く ([ffmpeg-advanced-filters.md](references/ffmpeg-advanced-filters.md))
- **BGM 追加**: 別 mp3 を低音量でミックス ([ffmpeg-advanced-filters.md](references/ffmpeg-advanced-filters.md))
- **章/コース化** (学習教材): script.json を章単位に分割、共通イントロ/アウトロ
- **資格教材・模試の設計/審査**: [educational-series.md](references/educational-series.md)
- **長尺・連続制作の実メディアQA/再開**: [production-qa.md](references/production-qa.md)
- **多言語版**: `voice` 切替 + script を翻訳
- **チャンネル固定キャラ生成**: SDXL でマスコット作って seed 保存 ([avatar-generation-sdxl.md](references/avatar-generation-sdxl.md))
- **円形アバターワイプ**: ffmpeg geq filter で円形マスク + アクセントリング ([ffmpeg-advanced-filters.md](references/ffmpeg-advanced-filters.md))
- **YouTube 自動配信**: API で公開予約 + サムネ ([youtube-upload.md](references/youtube-upload.md))
- **PoC → 定期配信チャンネル昇格**: ディレクトリ再設計 ([scale-up-production.md](references/scale-up-production.md))

## Done Criteria

- [ ] `<out>/output/final.mp4` (またはアバター版) が再生でき、音声と映像がズレない
- [ ] スライド本文 28pt 以上 / タイトル 56pt 以上で可読
- [ ] ナレが入力の主要メッセージを正しく反映
- [ ] `final.srt` がナレーションと同期
- [ ] 入力ソースの著作権を侵害していない (本文丸読みでなく要約 + 引用範囲)
- [ ] (アバター時) GPU メモリ溢れ無く完走、口パクが極端にズレていない
- [ ] 長尺/教材は全PNG・問題/解説・実MP4のレビューが現在の入力/出力ハッシュに対応し、生成済みと承認済みを区別している
