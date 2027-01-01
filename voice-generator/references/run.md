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
- 新しい文には下記のBaseモデルと依存環境が必要。GPUなら `--device cuda:0` を指定する。メモリ不足時は `--batch-size 1` で1人ずつ比較できる。新しい台本の読みや語尾は再試聴する。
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

仮想環境はスキル外に作成する。本人音声だけならBaseだけでよい。実行時はローカルモデルのみを読む。[公式のモデル別機能とセットアップ](https://github.com/QwenLM/Qwen3-TTS) を参照。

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
- 個別にファイルが必要なら番号ごとに異なる出力名で `speak` を実行する。比較音声に加えた速度や語尾の編集はプロファイルに含まれない。

## 保存先と復旧

ホームの .voice-generator 配下に candidates（設計した候補）、profiles（設定）、output（完成WAV）、models（モデル）を分離する。共有や自動同期のない利用者専用ホームとハードリンク対応のファイルシステムを使う。録音系のJSONには音声そのものと参照文が含まれ、暗号化されていない。候補を消しても登録済みの音声は残る。削除を依頼された場合は元録音・候補・設定・完成物・バックアップを区別して対象を確認する。

名前は英小文字で始め、英小文字・数字・ハイフン・下線のみ48文字以内。衝突時は未使用の名前を選ぶ。CUDA不足時は他の処理を確認し、CPUで短い区間を再試行する。依存関係やモデルが欠けた場合は検出結果と不足分を伝える。話者が変わった場合は一覧を再取得し、選び直す。
