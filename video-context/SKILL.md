---
name: video-context
description: "Turn source material into narrated slide-based MP4s, including YouTube educational series, certification lessons and quizzes, with subtitles and optional VOICEVOX mascot or avatar. Use for 動画化, ブログを動画に, 記事を動画化, PRを動画で説明, 議事録を動画化, 資格解説動画, YouTube教材, 模擬試験動画, ずんだもん動画, VOICEVOX読み確認, or context to video. Not for HTML motion graphics, demo-recording commentary, translation/revision of existing videos, or browser-only uploads."
argument-hint: "入力(URL/テキスト/PR/メモ)、視聴者・言語、任意で掲載先・続編/視聴順・既存の見本・尺、確認問題の置き場所・デザイン・字幕・音声（ローカル合成/VOICEVOX・既存音声・オンラインTTS）・アバターの希望、読み照合は発話JSONL・規則JSON（任意で台本・確認済み発話JSONL）、出力先、公開操作の承認範囲(任意)"
user-invocable: true
license: CC BY-NC-SA 4.0
metadata:
  display-name: 文章から動画化
  author: yamapan (https://github.com/aktsmm)
---

# 文章から動画化（video-context）

任意の入力コンテキストを、ナレーション+スライド+字幕+(任意で)アバター付きの mp4 に変換する。

## When to Use

- `動画化`, `解説動画作って`, `ブログを動画に`, `記事を動画化`, `explainer video`, `context to video`
- リリースブログ / PR 説明 / 議事録 / 設計メモ / リリースノート / 学習コンテンツを短尺動画化したい
- YouTube / 社内勉強会 / Teams / X 向けの素材を時短で量産したい

## Production Gates

- 単発・試作・順不同・講座内・定期更新・発表用を区別し、見本・視聴者・目的で範囲を決める。表示の読み方には検証済みの実画面を優先し、拡大や身近な例と注目点をそろえた比較を提案する。初出はマスク済みの全景でタブなどを目印に対象を囲み、同じ画像から拡大する。別の欄へ移るときは全景に戻るか、位置が分かる縮図を添える。字幕で余白が目立つなら、要点を上や横に寄せ、背景や画面の続きを下まで見せてもよい。探す時間と読む時間を取り、文字の比較には読める切り抜きを並べる。AIの回答と一次資料が紛らわしければ、拡大後も出典名を添え、対応箇所を強調する案がある。途中から無音で見ても、誰の回答でどこまで裏付けられたか分かるか。操作中心なら録画向きの制作経路を提案する。
- 方針を変える未決事項だけを短くまとめ、具体案とおすすめの理由を添える。例にない条件や別案も検討し、既決・委任事項は聞き直さない。確認は必要な工程の前に行う。
- 教材は[講座設計と確認問題](references/educational-series.md)に沿い、各講義の最初の画面と第一声で主題と到達点を伝える。初学者向けや用語解説は、各回で教える略語と原語の正式名を音声生成前に照合する。単発や非教材に講座マップや設問を自動で加えない。依頼された単発クイズには該当する検査を使う。
- **VOICEVOX**: [全発話の読み確認・試聴と立ち絵の口パク](references/voiced-mascot.md)。全発話を台本順に原文と合成用の発音かなで突き合わせ、未登録語・複合語の末尾・直後の助詞まで確認する。[自動照合](scripts/check_voicevox_readings.py) の合格だけで済ませない。修正した語は全出現を前後ごと再確認し、変更箇所を完成音声で試聴する。未確認範囲は明記する。
- Before rendering, inspect every production PNG and listen to each line at delivery speed. Verify the final MP4 frames, sound and timing beyond automated checks. Use [production-qa.md](references/production-qa.md).
- Keep local rendering/review separate from upload, schedule, publication, deletion, paid resources and changed quality criteria; external mutations require approval of exact target/content/state. A render completion marker is never a review approval.
- These extended checks are workflow requirements, not bundled implementations: discover the project's renderer/validators first; do not assume project-only fields or scripts exist here.

## Input Sources

ブログ/記事 URL（本文取得）、貼り付けテキスト、PR / commit diff（`gh pr view` + `gh pr diff`）、議事録・設計メモ、リリースノート、自由プロンプトのいずれも可。ソース取得後は共通で、LLM が `notes/script.json` を書く。

## 音声を選んでスライドを動画にする

講座で採用した話者・話速・合成方法を引き継ぐ。ローカル合成や収録済み音声を使う場合は、それに対応する案件の制作コマンドを確認し、確定済み音声は等速で配置する。使える経路がなければ音声工程を保留し、外部サービスへの変更は依頼者に確認する。

同梱の `build_video.py` は表紙と全スライドの台詞をオンラインの `edge-tts` に送り、各音声を毎回生成する。**この送信が承認された場合のみ**下記を使う。スライド描画（Pillow）と動画合成（FFmpeg）はローカルで行い、SRTを併せて出力する。[セットアップ](references/setup.md)・[台本スキーマ](references/script-schema.md)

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

## 同梱スクリプトの仕様と短い紹介動画の例

- 同梱版は1920×1080・30fps固定。用途・視聴端末と異なる場合は実現可能な経路を先に選ぶ。以下の枚数・配色・尺は作例。
- 同梱のオンライン合成での候補: `ja-JP-NanamiNeural`（既定）、`ja-JP-KeitaNeural`
- スライド数: 表紙 + 本編 5〜7 枚 (合計 6〜8 枚)
- 配色: slate-900 / sky-400 / BIZ UDGothic
- 1スライドあたり 15〜25 秒、合計 2〜4 分

声・配色・フォント・アスペクト比変更: [references/customization.md](references/customization.md)

## Production Use

顧客配布や常時運用では選んだ音声の利用条件を確認する。オンライン合成を選ぶ場合の Azure Speech・TTS Avatar の構成例は[本番向けの音声設定](references/production-upgrade.md)を参照。

## Common Variants

- **9:16 ショート版**では縦型対応の描画・合成経路で組み直す。幅と高さだけを変えると同梱版の最終変換で横長になる。
- **字幕焼き込み**: ffmpeg `subtitles=final.srt` フィルタで動画に焼く ([ffmpeg-advanced-filters.md](references/ffmpeg-advanced-filters.md))
- **BGM 追加**: 別 mp3 を低音量でミックス ([ffmpeg-advanced-filters.md](references/ffmpeg-advanced-filters.md))
- **講座・資格教材・模試**: script.json を章で分割。共通の見た目と各回の導入は[設計・審査](references/educational-series.md)を参照
- **長尺・連続制作の実メディアQA/再開**: [production-qa.md](references/production-qa.md)
- **多言語版**: `voice` 切替 + script を翻訳
- **チャンネル固定キャラ生成**: SDXL でマスコット作って seed 保存 ([avatar-generation-sdxl.md](references/avatar-generation-sdxl.md))
- **円形アバターワイプ**: ffmpeg geq filter で円形マスク + アクセントリング ([ffmpeg-advanced-filters.md](references/ffmpeg-advanced-filters.md))
- **YouTube 自動配信**: API で公開予約 + サムネ ([youtube-upload.md](references/youtube-upload.md))
- **PoC → 定期配信チャンネル昇格**: ディレクトリ再設計 ([scale-up-production.md](references/scale-up-production.md))

## Done Criteria

- [ ] `<out>/output/final.mp4` (またはアバター版) が再生でき、音声と映像がズレない
- [ ] 想定端末で見出し・本文・図の注目点と字幕を必要な時間読める
- [ ] ナレが入力の主要メッセージを正しく反映
- [ ] 選んだ字幕表示を再生確認し、配布する字幕はナレーションと同期
- [ ] 入力ソースの著作権を侵害していない (本文丸読みでなく要約 + 引用範囲)
- [ ] (アバター時) GPU メモリ溢れ無く完走、口パクが極端にズレていない
- [ ] 長尺・教材・量産の完成版は全PNG・発話・動画内の設問と解説・実MP4を確認し、現行の入出力ハッシュに紐付ける。見本や合意した抜き取り確認は範囲と未確認点を記録し、生成と承認を区別する
