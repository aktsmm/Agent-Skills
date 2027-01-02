# 準備と実行例

Python 3.12を想定。コマンドはスキル直下で実行し、例の入力名はリポジトリ外のUTF-8ファイルの絶対パスに置き換える。単発の読み上げは1〜240文字。長文、対話、結合、字幕、速度調整、部分修正は[長文と対話](narration.md)を参照。動画化は別工程。

## 同梱音声

`assets/voices/catalog.json` に収録した話者を、元の番号または英字名で選ぶ。名前の大文字小文字と番号の先頭のゼロは問わない。名前は架空の識別子で、声の説明は設計時の目安。収録した6人は合成音声で、実在人物の録音は含まない。

| # | 名前 | 声のイメージ |
|---|---|---|
| 02 | KEI | 知的なエンジニア |
| 06 | REN | 爽やかな男性アナウンサー |
| 07 | YUU | 若手男性エンジニア |
| 05 | MIO | 爽やかな女性講師 |
| 09 | AYA | 明るい女性エンジニア |
| 10 | RIN | 落ち着いた女性講師 |

```sh
python scripts/voice.py presets
python scripts/voice.py preview demo
python scripts/voice.py preview pair --builtins 06 mio
python scripts/voice.py speak first --builtin 02 --text line.txt
python scripts/voice.py compare all-six --text line.txt --builtins
python scripts/voice.py compare pair-new --text line.txt --builtins ren 05 --batch-size 1
```

- `preview` はPython標準ライブラリで同梱原音を埋め込み、画面の「1.0倍」で原音の1.1倍を再生する。`speak` と `compare` は新しく読む発話にローカルFFmpegでこの標準を適用し、保存済みのVOICEVOX話速や明示指定を優先する。生成音声は等速で聴く。別工程で調速する場合は `--tempo 1` で原速の区間を渡す。
- `--builtin` と `--builtins` は個人用の `--profile` や `--cast` とは独立している。個人用の登録、モデル学習、参照文の入力は不要。指定した話者を見つけられない場合は別の声で代用しない。破損検出時は配布元からスキル一式を復元する。
- 新しい文では下記の合成モデルを用意し、読みや語尾を再試聴する。
- 収録元は [Qwen3-TTS VoiceDesign](https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign) で生成したオリジナル音声。KEIだけはその合成音声を参照して [Base](https://huggingface.co/Qwen/Qwen3-TTS-12Hz-0.6B-Base) で再生成した。モデル本体は同梱しない。

## 既存の声を使う

[VOICEVOX Engine](https://github.com/VOICEVOX/voicevox_engine) を同じPCで起動する。CPU版でもよい。標準ライブラリのみ使用し、信頼できる 127.0.0.1 のポート50021に台本を渡す。ローカルの他プロセスやエンジンのアクセスログにも注意する。

```sh
python scripts/voice.py doctor
python scripts/voice.py speakers
python scripts/voice.py speak original --speaker 2 --text line.txt
python scripts/voice.py preset calm --speaker 2 --speed 0.95 --pitch -0.035 --intonation 0.85
python scripts/voice.py speak adjusted --profile calm --text line.txt
python scripts/voice.py speak next --profile calm --text next.txt
python scripts/voice.py check "$HOME/.voice-generator/output/adjusted.wav"
```

2は例。実際の話者IDとスタイルを一覧から選ぶ。速度0.5〜2、音高−0.15〜0.15、抑揚0〜2。設定を変える場合は別名で保存する。checkには生成時に返ったWAVのフルパスを渡す。

## 合成モデルの選択

`speak`、`compare`、`narrate.py` で日本語を読む録音・同梱音声は Irodori-TTS v5 Small（通常40ステップ）が既定。高速指定時だけ `--engine pdd` でDeNAの専用4ステップ版を使う。通常版のステップ数だけを減らさない。従来の0.6B Baseは `--engine qwen`。VOICEVOXのプリセットと新規の声設計は専用の経路を維持する。

```sh
python scripts/voice.py speak example --builtin 02 --text line.txt --device cuda:0
python scripts/voice.py speak example-fast --builtin 02 --text line.txt --device cuda:0 --engine pdd
```

`doctor` の `missing` は方式別の不足項目。実動確認は未使用名で短文を生成し `check` で読み戻す。Irodoriは一発話ずつ生成し、48 kHzから編集用24 kHzモノラルPCM16へ変換する。長文は `narrate.py` で分割する。自動音量補正なしの参照音声を使い、SilentCipher未導入時は電子透かしが入らない。共有前に音声と各モデルの利用条件を確認する。

### 英語と出力形式

- 新規の英語は `--language en`。未指定・モデル指定なしなら、英字を含み漢字・かなのない本文を英語と推定する。日本語の製品名だけの行は `--language ja`、混在原稿は言語別に分ける。1回に1モデル。VOICEVOXと新規の声設計は日本語用。
- 通常は [OmniVoice](https://huggingface.co/k2-fsa/OmniVoice/tree/3fc979d1cd72492cd679c5ac2611e0d7ac047ba1)（重みはCC BY-NC）。商用・収益化向けは `--commercial` を加える。[VoxCPM2](https://huggingface.co/openbmb/VoxCPM2/tree/7936080b41163874f38610f46f438e2c0757f9fd)（Apache-2.0）を単独で指定する場合は `--engine voxcpm2`。モデルとスキル自体のライセンス、台本・話者の権利は別に確認する。
- 音声用Pythonで `python scripts/voice.py speak example-en --language en --profile guide --text english.txt --tempo 1 --device cuda:0`。許諾範囲に応じて話者・出力名を置き換える。参照文は録音と同じ言語のまま使う。
- 検証済み構成は個人用 `~/.voice-generator/models/english-v1/` 直下。上記の固定版からモデル・設定・トークナイザーを `omni/`（audio_tokenizerも含む）と `vox/`（audiovae.pthも含む）へ用意する。リモートのPythonコードを実行しない。信頼できる配布元のハッシュと照合する。
- GPU用Pythonの依存関係を保ち、専用の `--target` と `--no-deps` で `olib/` に omnivoice 0.2.1、transformers 5.12.0、huggingface-hub 1.19.0、別の `vlib/` に voxcpm 2.0.3 を置く。推論はオフライン。外部サーバーは起動しない。OmniVoiceは32ステップ、VoxCPM2は参照音声モード10ステップ。編集用は24 kHzモノラルPCM16に統一する。
- 合成後にFFmpegで160 kbpsのMP3を作成し、再デコードを確認する。単発は `output/名前.mp3` と同名WAV、比較はHTMLと番号ごとのMP3・WAV、長文は完成版だけ `jobs/名前/audio.mp3` と `audio.wav`。登録用録音や中間素材は変換しない。`--wav-only` でMP3を省略。失敗・同名衝突時は `mp3_warning` と新しいWAVを案内する。

## 日本語のローカル検査

- 日本語の `speak`・`compare`・`narrate.py` で自動実行。単発・比較は完成した発話、長文は再利用分も含む原速の区間別WAVを使う。参照録音・登録・同梱音声の `preview` は対象外。`check` は従来の簡易WAV検査。
- 一次検査は [chibi-asr-v2](https://github.com/simulacra-inc/chibi-asr-v2)（CPU、探索幅1、フィラー保持）と波形の検査。文字起こしと読みを発音に変換し、差が3文字以上（短文はより小さい差）、数字の不一致、または音声認識が空なら要確認。語尾・音量・飽和・内部の無音・繰り返し・高い純音などの候補も拾う。数字・単位・固有名詞・短い重要語・同音語は機械判定だけで確定しない。
- 読みか波形に警告が出た区間だけWhisper CLIとFFmpegで二次検査する。既定は信頼できるローカルの `~/.cache/whisper/small.pt`。長文は `--asr` でパスを変更できる。二次検査が一致しても元の警告を残す。`--no-asr` は音声認識を省き、波形と話者の確認は維持する。
- 参照音声のある話者は、既存のQwen3-TTS Baseの話者エンコーダーをCPUで使う。検査時だけ音量を補正し、主に1.6秒の窓と末尾0.8秒を参照音声と照合。類似度が暫定閾値（1.6秒は0.97、短い窓は0.96）を下回れば警告する。短すぎる発話、無音、参照なし、エンコーダー未導入は評価できない。警告は試聴の目安に限る。特徴量は保存しない。
- `quality` の `primary`・`wave`・`secondary`・`speaker` を確認する。比較は番号別、長文はmanifest.jsonの各発話にも記録する。未検査・検査失敗は `unchecked` や `error` で示す。検査できない場合も既存のWAVを保持し、復旧前に合格と報告しない。

### 検査環境の準備

1. `python scripts/voice.py doctor` の `japanese_quality` を確認。動作済みなら再配置しない。CPUで動くPyTorch、NumPy、SciPy、soundfile、safetensorsを既存の音声用Pythonで用意する。話者比較だけに必要なqwen-ttsと0.6B-Baseは任意。
2. 個人領域の同じ準備フォルダーに[固定版コード](https://codeload.github.com/simulacra-inc/chibi-asr-v2/zip/e0b702a37f97b2567bd35551c280220d480543dc)を `source.zip`、[固定版モデル](https://huggingface.co/simulacra-inc/chibi-asr-v2/tree/b4aaf888ca997553c1ffb1d7929d094a7c6bbc5b)の `config.json`・`model.safetensors` と [Janome 0.5.0](https://pypi.org/project/Janome/0.5.0/) の `Janome-0.5.0-py2.py3-none-any.whl` を置く。
3. `python scripts/prepare_quality.py 準備フォルダー` でハッシュを照合し `~/.voice-generator/models/quality-v1/` に新規配置する。既存領域の上書きや自動ダウンロードは行わない。短文で一次結果を確認し、二次検査は要確認区間で確かめる。

### Irodoriのローカル準備

既存環境を優先する。検証構成はPython 3.12、[依存一覧](../scripts/irodori-requirements.txt)を参照。新規準備では配布元、ライセンス、既知の脆弱性を確認し、以下を非共有の作業領域に用意する。録音やプロファイルは取得先へ渡さない。

- [公式実装の固定版](https://codeload.github.com/Aratako/Irodori-TTS/zip/671c62b078acc6477662488d12da8e5814029e45)を `src.zip`、[日本語コーデック](https://huggingface.co/Aratako/Semantic-DACVAE-Japanese-32dim/tree/2ad9673b0a5e8c81a387e50fe5a83b5d9af97444)を `weights.pth` として置く。
- [通常版](https://huggingface.co/Aratako/Irodori-TTS-v5-Small/tree/041d283300abd513046421c706165700e0b2c1dd)と[高速版](https://huggingface.co/dena-ai/Irodori-TTS-v5-Small-PDD-4step/tree/a18e2a2f21398e3b870af86110804d551a6d216c)はそれぞれリポジトリ名のフォルダーに `model.safetensors` と `tokenizer/` を置く。
- [DACVAE固定版](https://github.com/facebookresearch/dacvae/tree/414c20785fc3a28373073ea8ef7a1316eeeaca6e)を別のフォルダーに展開する。固定ハッシュと一致する原本を使う。
- `python scripts/prepare_irodori.py --source 作業領域 --codec DACVAEのルート --apply` で検証後に個人用モデル領域へ配置する。学習用ツールへの依存を除いた推論用コピーを使う。既存先には上書きしない。引数なしでは重みとトークナイザーを再検査する。

## 新しい声と本人音声の準備

モデル取得時のみネットワークを使用する。ダウンロードは数GB以上になる。対応する[PyTorch](https://pytorch.org/get-started/locally/)とtorchaudioを同じ環境に入れる。必要に応じてSoXを導入する。GPU使用時にはCUDA対応ビルドとドライバーを確認。専用仮想環境の例を示す。

```sh
uv venv --python 3.12 "$HOME/.voice-generator/venv"
# macOS/Linux
source "$HOME/.voice-generator/venv/bin/activate"
# Windows PowerShellでは上のsourceの代わりに次の行を使う
# & "$HOME/.voice-generator/venv/Scripts/Activate.ps1"
# この環境にPyTorchを導入した後に実行
uv pip install -r scripts/requirements.txt
hf download Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign --revision 5ecdb67327fd37bb2e042aab12ff7391903235d3 --local-dir "$HOME/.voice-generator/models/1.7B-VoiceDesign"
hf download Qwen/Qwen3-TTS-12Hz-0.6B-Base --revision 5d83992436eae1d760afd27aff78a71d676296fc --local-dir "$HOME/.voice-generator/models/0.6B-Base"
```

仮想環境はスキル外に作成する。上記のBase取得は従来のQwenを使う場合のみ。実行時はローカルモデルのみを読む。[公式のモデル別機能とセットアップ](https://github.com/QwenLM/Qwen3-TTS) を参照。

## 候補を作って選ぶ

brief-a.txtには声の説明、line.txtには3〜30秒程度になる試聴用の文章を書く。同じ文章で条件を一つ変えて比較する。以下のGPU指定を外すとCPU実行になる。

```sh
python scripts/voice.py design a --brief brief-a.txt --text line.txt --device cuda:0
python scripts/voice.py design b --brief brief-b.txt --text line.txt --device cuda:0
```

利用者が試聴し選んだ候補だけを登録する。実際に聞こえた内容と一致する参照文を渡す。誤読や欠落があれば先に作り直す。

```sh
python scripts/voice.py register guide --candidate a --transcript line.txt --auditioned
python scripts/voice.py profiles
python scripts/voice.py speak guide-next --profile guide --text next.txt --device cuda:0
```

## 本人録音を使う

1. 「録音の準備」なら待機画面まで。Windows では Tk と DirectShow 対応の FFmpeg を確認し、通常の表示環境で `python scripts/record.py` を起動する。本人が実際のマイクを選び「録音開始」を押す。静かな場所で音楽なし、一人で例文を自然に10〜15秒読む。停止時か20秒で非共有ホームの `.voice-generator/recordings` に別名保存。本人が「聞き返す」で確認する。入力が見えない場合は権限と実行環境を確認し、別の入力で勝手に録らない。他の環境では端末の録音アプリも使える。文字だけの音声入力では声を再現できない。
2. 本人が指定した録音を使う。候補が複数なら特定してから進む。入力はモノラルPCM16 WAV、16〜48 kHz、3〜30秒、16 MiB以内。原本を保ち、必要ならローカルで別名変換する。下の own.wav は実際の録音パスに置き換える。
3. 例文をそのまま転記せず、発話どおりの spoken.txt を用意する。導入済みのローカル音声認識（Whisper 等）で照合できる。冒頭の欠けや言い直しがあれば本人と確認し、文境界で音声と参照文を一緒に切りそろえる。不明なら録り直す。加工後の録音も本人が試聴する。
4. 本人が所有し、試聴して今回の合成と出力保存を認めた場合だけ確認フラグを使う。単発なら別文 next.txt を等速で読み、参照音声・文字起こしをプロファイルに複製しない。入力ファイルと合成WAVは残る。CPUが既定で、GPUを使う場合だけ `--device cuda:0` を加える。

```sh
python scripts/voice.py check own.wav
python scripts/voice.py speak trial --own own.wav --transcript spoken.txt --confirm-own --auditioned --text next.txt --tempo 1
```

元の録音と出力を聞き比べ、読み・声質・語尾を別々に確認する。必要なら原音を残して試聴用の音量を調整し、再度 `check` する。認識一致は声の類似度を示さない。CPU動作を検証するなら同梱音声で短文を実際に生成し、モデル読込込みの時間と音声の長さを区別する。

継続用に録音と参照文を保存し再利用する明示的な同意がある場合だけ登録する。

```sh
python scripts/voice.py check own.wav
python scripts/voice.py register personal --own own.wav --transcript spoken.txt --confirm-own --auditioned
python scripts/voice.py speak take-one --profile personal --text next.txt --tempo 1
```

## 許諾済みの第三者の声

試聴も含め、話者本人が合成を明示的に許可した根拠を確認し、今回の台本・用途・視聴者・公開や収益化の予定・期限と照合する。録音・出演・公開・登録だけでは許可とみなさない。不明・範囲外・失効・撤回時は該当役を保留する。本人の発言や推薦と誤認させず、納品時に合成音声と明示する。

- 本人録音と同じ形式で発話と参照文を一致させ、利用者の試聴と許諾確認後に `--own` と区別して `--authorized` を使う。フラグは確認の申告で、同意の証拠にはならない。許諾資料を台本やログに入れない。
- 単発なら最初のコマンドだけを使う。生成WAVは残る。録音と参照文の保存・再利用も許可された場合だけ、別途 `register` を使う。プロファイルには許諾の範囲や証拠を保存しない。
- 登録後も毎回、用途を照合し、話者ごとに `--consent-for 登録名` を指定する。`speak`、`cast --members`、`compare --cast`、`narrate.py`（再生成を含む）が対象。台本や以前の設定、他の話者の許諾で代用しない。

```sh
python scripts/voice.py speak guest-trial --authorized guest.wav --transcript spoken.txt --auditioned --confirm-consent --text next.txt --tempo 1
python scripts/voice.py register guest --authorized guest.wav --transcript spoken.txt --auditioned --confirm-consent --confirm-storage
python scripts/voice.py speak guest-next --profile guest --consent-for guest --text other.txt --tempo 1
```

## 個人用OneDriveへのバックアップと復元

単発の `speak --own` は登録を作らない。登録のみなら案内にとどめる。復元だけの依頼は[別PCでの復元手順](#別pcでの復元手順)へ進む。

1. `python scripts/voice.py profiles` で登録名を照合する。コピー元はホームの `.voice-generator/profiles/<登録名>.json`。録音系のJSONには声と参照文が入っている。本人が指定した対象、個人用OneDriveへの保存、追加暗号化の要否を確認する。前の声の許可を別の声に流用しない。第三者の録音・設定は、話者本人がその保存先への外部保存や別端末への移行も許可している場合に限る。
2. 同期アプリで個人用アカウントと同期ルートを確認する。Windowsでは `$env:OneDriveConsumer` と個人用アカウントの設定を照合する。職場・学校用や共有フォルダー、リンク先が不明な場所には置かない。識別できない場合は保存を保留する。
3. 個人用ルートの `AI-Private-Assets/voice-generator/<登録名>/` を保存先とする。既存の同一バックアップは再利用し、差分がある場合は別の日時付きフォルダーにする。非共有の一時領域に `profiles/<登録名>.json` をコピーし、原本は残す。録音も指定された場合だけ、出所を確認できた原本と登録区間を `recordings/original.wav` と `recordings/reference.wav` に保存する。モデル、他の声、生成結果は含めない。
4. 下記の復元手順を実際の登録名とファイル構成に合わせて `README.md` に書く。対象ファイルと手順書のSHA-256を相対パス付きで `SHA256SUMS.txt` に記録する。追加暗号化なしの指定なら一式を保存先にコピーする。暗号化する場合は同期前にまとめて暗号化し、暗号化済みのものだけをコピーする。鍵は同梱しない。
5. コピー元と保存先の内容を照合し、空の非共有フォルダーに復元してJSONと参照音声の読み込みを確認する。VOICEVOXは設定のみ。同期アプリで全ファイルの完了を確認し、保存先と検証範囲を報告する。照合後は作成した一時コピーだけを片付ける。同期未確認ならローカル保存と区別し、再実行前に既存のファイルと同期状態を調べる。

### 別PCでの復元手順

- 個人用OneDriveから取得し、必要なら非共有領域で復号する。対象の登録名と相対パスを照合し、保存先の外を指すパスやリンク、ハッシュ不一致があれば復元を止める。スキルと[モデル環境](#新しい声と本人音声の準備)または元のVOICEVOX話者を用意する。
- ホームの `.voice-generator/profiles/` に対象のJSONだけをコピーする。同名で内容が同じならそのまま使い、違う場合は別名にして以後その名前で指定する。再録音や再登録は不要。
- スキル直下で `python scripts/voice.py doctor` と `python scripts/voice.py profiles` を確認後、guide を復元名、next.txt を非共有領域に用意した別文のUTF-8ファイルの絶対パスに置き換え、未使用の出力名で `python scripts/voice.py speak restore-test --profile guide --text next.txt --tempo 1` を実行する。実際に別文を聞き、声と語尾を確かめる。第三者の声なら対応版のスキルを使用し、試聴の許諾も照合して `--consent-for 復元名` を加える。VOICEVOXの保存済み話速を使う場合は `--tempo 1` を外す。

## 採用した声のグループ

登録済みの声だけを指定する。番号は1〜999で、表示の先頭のゼロは省略できる。下記の名前と番号は例。実際に採用した組み合わせを使う。

```sh
python scripts/voice.py profiles
python scripts/voice.py cast favorites --members 02=guide 07=calm
python scripts/voice.py cast
python scripts/voice.py cast favorites
python scripts/voice.py speak opening --cast favorites --number 02 --text next.txt
python scripts/voice.py compare listening --cast favorites --text next.txt
```

- グループは最大99人。castsには番号、登録名、登録時のプロファイルのハッシュだけを保存する。既存名や重複は拒否する。プロファイルの差し替えを検知したら再試聴して別名でグループを作る。元のグループは自動で変更しない。
- 比較は最大12人。同じ台本を全員で再合成し、参照録音を含まない単体HTMLをoutputに作る。出力は個人用で、録音の登録許可から配布許可を推測しない。合成に失敗した場合は不完全なページを残さない。
- Qwen利用時はモデルと必要パッケージが入った仮想環境を選び、GPUを使う場合は `--device cuda:0` を付ける。比較では一度に最大6人を生成する。メモリ不足時は同時生成数を `--batch-size 1` まで下げられる。
- 個別に再生成するときは番号ごとに異なる出力名で `speak` を実行する。比較音声に加えた速度や語尾の編集はプロファイルに含まれない。

## 保存先と復旧

ホームの .voice-generator 配下に candidates（設計した候補）、profiles（設定）、output（完成WAV）、models（モデル）を分離する。共有や自動同期のない利用者専用ホームとハードリンク対応のファイルシステムを使う。録音系のJSONには音声そのものと参照文が含まれ、暗号化されていない。候補を消しても登録済みの音声は残る。削除を依頼された場合は元録音・候補・設定・完成物・バックアップを区別して対象を確認する。

名前は英小文字で始め、英小文字・数字・ハイフン・下線のみ48文字以内。衝突時は未使用の名前を選ぶ。CUDA不足時は他の処理を確認し、CPUで短い区間を再試行する。依存関係やモデルが欠けた場合は検出結果と不足分を伝える。話者が変わった場合は一覧を再取得し、選び直す。
