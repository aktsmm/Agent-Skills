# Setup

## Local build

Use the project's Python environment (3.9+), Pillow and imageio-ffmpeg. Install missing dependencies only where authorized. A motion insert also requires ffprobe on PATH. The renderer uses 1920×1080, 30fps and 24 kHz mono audio.

```sh
python -c "import PIL, imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_version())"
ffprobe -version
```

Check the chosen fonts before synthesis. The default filenames are `BIZ-UDGothicB.ttc` and `BIZ-UDGothicR.ttc`. Use `SLIDE_FONT_BOLD` and `SLIDE_FONT_REGULAR` for available alternatives. Preview the actual Japanese glyphs, line endings and safe area.

## Online speech

The local WAV and PNG preview routes require no online client. Only after explicit authorization for the service and all spoken text, including the opening, install `edge-tts` in the chosen environment if needed and use:

```sh
python scripts/build_video.py --project <project> --allow-edge --voice ja-JP-NanamiNeural --out <new-cut>
```

This sends the spoken lines to an external service. Do not combine with local audio. For preapproved pronunciation use finished WAVs. A denied request or a missing dependency is not permission to switch services.

## アバター(SadTalker)を使う場合の追加 PATH 注意

ffprobe が pydub に必要だが winget でインストールしてもセッションごとに PATH が引き継がれないことがある。スクリプト先頭で明示する:

```powershell
$ffdir = (Get-ChildItem "$env:LOCALAPPDATA\Microsoft\WinGet\Packages\Gyan.FFmpeg*" -Recurse -Filter ffmpeg.exe | Select-Object -First 1).Directory.FullName
$env:PATH = "$ffdir;$env:PATH"
```

Python から呼ぶ場合は `os.environ["PATH"] = FFMPEG_DIR + os.pathsep + os.environ["PATH"]` を実行ファイルの先頭で行う。

## トラブル

| 症状                                               | 対処                                                                                                    |
| -------------------------------------------------- | ------------------------------------------------------------------------------------------------------- |
| `edge-tts` で 401/403                              | 接続・許可とサービス側の応答を確認し、拒否時は停止                                                          |
| 音声が無音                                         | text が空文字。`narration` を確認                                                                       |
| ffmpeg `Conversion failed`                         | スライド PNG サイズ不一致。1920x1080 で再生成                                                           |
| 文字化け                                           | `script.json` を UTF-8 (BOM 無し) で保存                                                                |
| 日本語フォント崩れ                                 | `.ttc` パスを絶対指定、別フォントへフォールバック                                                       |
| concat で映像/音声ズレ                             | 最終MP4と timeline.json の場面境界、間の二重適用、字幕の開始位置を照合           |
| `uv venv` 直後の python で `No module named pip`   | `uv pip install --python <venv>\Scripts\python.exe <pkg>` を使う(`-m pip` ではなく `uv pip`)            |
| `pydub` が `FileNotFoundError: ffprobe`            | ffmpeg だけでは不足。ffprobe を含む完全版を winget でインストール (`Gyan.FFmpeg`) し、PATH を明示       |
| `Failed to initialize NumPy: _ARRAY_API not found` | torch 2.1.2 cu121 を入れると NumPy 2.x が自動で入る。`pip install "numpy==1.23.5"` で強制ダウングレード |
