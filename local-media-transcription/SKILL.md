---
name: local-media-transcription
description: "Transcribe local MP4/M4A/MP3/WAV/WEBM audio or video with ffmpeg and Whisper, then optionally produce diarized transcripts, customer-facing meeting minutes, action items, and PPT-ready summaries. Use when: 文字起こし, transcription, transcribe mp4, meeting transcript, mp4から文字起こし, 録画から議事録, 顧客向け議事録, 話者分離, diarization, whisper CLI, ffmpeg."
argument-hint: "文字起こししたいファイルパス or 対象会議の説明"
user-invocable: true
license: CC BY-NC-SA 4.0
metadata:
  author: yamapan (https://github.com/aktsmm)
---

# Local Media Transcription

ローカルにある音声/動画ファイルを文字起こしし、必要に応じて議事録・アクションアイテム・PPT要点まで整理する skill。

## When to Use

- **文字起こし**, **transcription**, **transcribe mp4**, **meeting transcript**
- **mp4から文字起こし**, **録画から議事録**, **whisperで書き起こし**
- Teams録画、Screenpresso録画、会議音声から要点を抽出したいとき
- ローカル環境で完結させたいとき

## Supported Inputs / Outputs

- 入力: MP4 / M4A / MP3 / WAV / WEBM（日本語会議、社内ミーティング、顧客打合せ録画）
- 出力: 生書き起こし `.txt`、話者分離付き `.txt` / `.md`、議事録・顧客向け清書版議事録・アクションアイテム・PowerPoint用要点（`.md`）

## Workflow

1. **入力・ツール確認**: 対象ファイルの存在、長さ、サイズ、更新日時。`ffmpeg`, `ffprobe`, `whisper` CLI が使えるか確認し、使えなければ中断して代替案（Teams 文字起こしテキスト貼付、事前インストール）を提示する。
2. **メディア確認**: `ffprobe` で duration を取得し、長時間録画なら処理時間を見積もる。
3. **文字起こし実行**（日本語会議の基本形）:

   ```powershell
   $env:PYTHONIOENCODING='utf-8'
   whisper "<media-file>" --language Japanese --task transcribe --model turbo --fp16 False --verbose False --output_format txt --output_dir "<output-dir>"
   ```

4. **品質確認**: 出力 `.txt` が空でなく、先頭数十行が発話として読めるか確認する。
5. **必要に応じて話者分離**: 利用可能な diarization 手段を確認し、使えれば話者ラベル付きで生成。使えなければ、話者分離なしで進めるか制約を明示して中断する。
6. **必要に応じて整形**: 議事録 / 顧客向け清書版議事録 / アクションアイテム / PPT要点。断定しすぎず、音声認識揺れを補正して整理する。

## Decision Points

- 文字起こしだけでよい場合は `.txt` を出力して終了。会議整理まで必要なら議事録・顧客向け清書版・アクション・PPT要点を追加生成する。
- **話者分離**: `話者A / 話者B` などのラベルで一度出力する。名前が確定していない段階では推定名を断定しない。
- **顧客向け資料**: 固有名詞や音声認識誤りを目視補正する。曖昧な箇所は「〜との認識」「〜との説明」にする。内部会話、未確定情報、雑談は削り、「決定事項 / 検討事項 / 次回アクション」が一目で分かる形にする。

## Completion Criteria

- 入力メディアの存在確認が完了している
- 書き起こし `.txt` が生成されている
- 冒頭確認で致命的な破綻がない
- 話者分離が必要な依頼では、可否判定か分離済み出力のどちらかが明示されている
- 依頼があれば議事録 / 顧客向け清書版 / アクション / PPT要点まで生成されている

## Quality Rules

- 元音声にない断定を追加しない。数値・固有名詞は誤認識の可能性を意識する。
- 顧客向けでは、施策ありきで決めつけず、内部相談や未承認事項をそのまま残さない。
- 話者分離では、人名確定できないラベルを勝手に実名化しない。
- 長時間音声では、まず文字起こし成功を優先し、その後に整理へ進む。

## References

- [transcription-workflow.md](./references/transcription-workflow.md)
