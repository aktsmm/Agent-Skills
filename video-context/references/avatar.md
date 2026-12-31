# Avatar Mode (SadTalker)

承認済みの顔素材と手元の環境を使い、SadTalker で右下にアバターを足す例。下記のセットアップは既存の環境がない時だけ検討し、外部取得やインストールの範囲を確認する。

## 版と音声を合わせる

`--project` は試写した版の出力ルート。直下の `avatar/` に承認済みの素材と利用環境を用意する。立ち絵を使う案件で既存の合成方法がある場合はそちらを優先する。

```sh
python scripts/add_avatar.py --project <build-root> --face <approved-face>
python scripts/ellipse_overlay.py --project <build-root>
```

`output/timeline.json` の映像・音声ハッシュと場面順に従う。各WAVは末尾の間を含む。生成した表情を場面のフレーム数に合わせるため、口が早く止まらないか完成動画で確認する。既存のクリップを上書きしない。旧形式のMP3だけの案件は音声順と映像との対応を事前に確認し、別の版を混ぜない。

## 制約 / 期待値

- フォトリアル顔は若干違和感がある(SadTalker 256px の限界)。`--size 512 --enhancer gfpgan` で改善するが処理時間 2〜3 倍
- 顔は **正面・笑顔・髪が顔にかかっていない** ものほど安定
- イラスト/アニメ顔も使えるが、SadTalker は実写最適化なので口パクの自然さは下がる

## 初回セットアップ (30〜40分)

```powershell
# 1. Python 3.10 用意 (SadTalker は 3.10 まで。3.12 は不可)
uv python install 3.10

# 2. 専用 venv
Set-Location -LiteralPath "<build-root>\avatar"
uv venv --python 3.10 .\venv
$py = ".\venv\Scripts\python.exe"

# 3. torch CUDA 12.1 (大: ~2GB)。uv venv には pip が無いので uv pip を使う
uv pip install --python $py torch==2.1.2 torchvision==0.16.2 torchaudio==2.1.2 --index-url https://download.pytorch.org/whl/cu121

# 4. numpy ダウングレード (torch 2.1.2 は NumPy 1.x 必須)
uv pip install --python $py "numpy==1.23.5"

# 5. SadTalker 依存
uv pip install --python $py face_alignment==1.3.5 imageio==2.19.3 imageio-ffmpeg==0.4.7 librosa==0.9.2 numba pydub==0.25.1 scipy==1.10.1 kornia==0.6.8 tqdm yacs==0.1.8 pyyaml joblib==1.1.0 scikit-image==0.19.3 basicsr==1.4.2 facexlib==0.3.0 gfpgan av safetensors resampy==0.3.1

# 6. SadTalker 本体
git clone --depth 1 https://github.com/OpenTalker/SadTalker.git

# 7. ffmpeg + ffprobe (pydub が ffprobe を呼ぶので両方必要)
winget install --id Gyan.FFmpeg -e

# 8. チェックポイントDL (2.3GB) → see scripts/download_models.ps1
```

## チェックポイントDL

`scripts/download_models.ps1` を実行(本リポジトリに同梱)。中身は SadTalker 公式の bash 版を PowerShell に翻訳したもので、以下を `SadTalker/checkpoints/` と `SadTalker/gfpgan/weights/` に配置する:

- mapping_00109-model.pth.tar (149MB)
- mapping_00229-model.pth.tar (148MB)
- SadTalker_V0.0.2_256.safetensors (692MB)
- SadTalker_V0.0.2_512.safetensors (692MB)
- alignment_WFLW_4HG.pth, detection_Resnet50_Final.pth, GFPGANv1.4.pth, parsing_parsenet.pth (計700MB)

## 顔画像の選び方

| # | 出所 | 使用前に確認すること |
| --- | --- | --- |
| 1 | 写真 | 撮影者の利用許諾と、本人が顔の加工・口パク・公開範囲に同意していること |
| 2 | 生成した顔 | 入力素材・モデル・配布元の条件、既存の人物やキャラクターへの類似 |
| 3 | 配布画像やイラスト | 加工、動画利用、収益化、帰属表示や素材の再配布に関する条件 |

採用した素材とモデルの出所、条件と確認日を記録する。不明ならその素材の利用を保留する。

## 前処理: SD 生成顔は要パディング

Stable Diffusion などで生成した「顔アップ」画像をそのまま渡すと、SadTalker の `--preprocess full` が OpenCV ROI assertion で失敗する。

**対処**: 元画像を 720x720 にリサイズし、1024x1024 白背景にセンター配置してから渡す。

```python
from PIL import Image
src = Image.open(SRC).convert("RGB").resize((720, 720), Image.LANCZOS)
pad = Image.new("RGB", (1024, 1024), "white")
pad.paste(src, ((1024 - 720) // 2, (1024 - 720) // 2))
pad.save(FACE_JPG, quality=95)
```

加えて、SD 生成のヘッドショットには **`--preprocess crop`** のほうが安定する (`full` は背景含む全身想定)。

## 推奨コマンド (style別)

| 元画像タイプ                         | preprocess          | 備考                              |
| ------------------------------------ | ------------------- | --------------------------------- |
| 普通の証明写真風                     | `full`              | デフォルト                        |
| SD 生成ヘッドショット (バストアップ) | `crop` + パディング | OOM/ROIエラー回避                 |
| 全身ポートレート                     | `full`              | 動きを許容するなら `--still` 外す |
| イラスト/アニメ                      | `crop`              | 口パクの自然さは下がる            |

## 推論コマンド

```powershell
# <build-root>/avatar で実行。試写の出力先を本番の clips から分ける。
$py = (Resolve-Path -LiteralPath ".\venv\Scripts\python.exe").Path
$trial = New-Item -ItemType Directory -Path ("trial-" + [guid]::NewGuid())
Push-Location -LiteralPath ".\SadTalker"
try {
  & $py inference.py `
    --driven_audio "..\..\audio\audio_00.wav" `
    --source_image "..\input\face.jpg" `
    --result_dir $trial.FullName `
    --still --preprocess full --size 256
  if ($LASTEXITCODE) { throw "Trial failed" }
} finally { Pop-Location }
```

オプション:

- `--still`: 頭の動きをほぼ止める(安定優先)。外すと頭が動くが破綻リスク上昇
- `--preprocess full`: 元画像全体を残して顔領域だけ動かす (`--still` と併用)。`crop` は顔周辺だけ切り出す
- `--size 512 --enhancer gfpgan`: 高解像度+顔修復 (処理 2〜3 倍)

## ffmpeg 楕円マスク合成

スクエア overlay の代わりに円形ワイプにする。実装は `scripts/ellipse_overlay.py`、filter graph と落とし穴は [ffmpeg-advanced-filters.md](ffmpeg-advanced-filters.md)。

## 推論時間の目安 (RTX 4060 Ti 16GB)

| ナレ長 | 256px   | 512px+GFPGAN |
| ------ | ------- | ------------ |
| 5 秒   | 〜90 秒 | 〜3 分       |
| 15 秒  | 〜2 分  | 〜5 分       |
| 30 秒  | 〜3 分  | 〜8 分       |

→ 8スライド 2分動画で約 20〜25 分(256px)

## トラブル

| 症状                                            | 対処                                                                                    |
| ----------------------------------------------- | --------------------------------------------------------------------------------------- |
| `FileNotFoundError: ffprobe`                    | `winget install Gyan.FFmpeg` + PATH 通す。`pydub` は ffprobe 必須                       |
| `UserWarning: Failed to initialize NumPy`       | `pip install "numpy==1.23.5"` で 1.x に固定                                             |
| `face_alignment` インストール失敗 (Python 3.12) | Python 3.10 を使う (`uv python install 3.10`)                                           |
| OpenCV ROI assertion failure                    | SD ヘッドショットを `--preprocess full` で渡している。`crop` + 1024x1024 白パディングへ |
| 顔が検出されない                                | `--preprocess crop` に変更 / 顔がはっきり写った写真に差し替え                           |
| 口パクが完全に外れる                            | 音声が極端に短い (<1秒) と起きやすい。短いセグメントは結合                              |
| OOM                                             | `--size 256` に下げる / 1音声ずつ処理 (本リポの `add_avatar.py` 実装済み)               |
| 単発で exit code 3221226505                     | 一時的な CUDA blip。同じ引数で単体リトライすれば通ることが多い                          |
| OpenCV MP4V タグ警告                            | 無視可 (出力 mp4 は正常)                                                                |

## 商用代替

無料 SadTalker は **品質・SLA・商用ライセンス** で限界がある。本格運用は:

- **Azure TTS Avatar** (Standard avatar Lisa 等、$0.30/分〜) → [production-upgrade.md](production-upgrade.md)
- **HeyGen / D-ID / Synthesia** (SaaS、月額)
- **Microsoft Foundry の TTS Avatar GUI** (ノーコード)
