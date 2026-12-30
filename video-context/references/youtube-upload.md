# YouTube Auto-Upload

定期配信の YouTube Data API v3 連携。制作の自動化と、外部公開操作の承認は分離する。

## Approval and State Gate

- Upload, metadata/caption changes, scheduling, publication, playlist changes and
  deletion require approval of exact target/content/state. Stage new videos as
  private for verification before separately approved publication/scheduling;
  do not infer consent from permission to render.
- Record file/revision hashes, video IDs, privacy, `publishAt`, duration and
  processing state. Journal writes by operation and ID. After an interruption or conflicting save, compare fresh state with prior and intended values, including fields to preserve. Record success if saved. Retry only confirmed missing work. Hold partial or ambiguous results.
- After upload and after the last metadata mutation, verify using
  `videos.list(part="status,contentDetails,processingDetails")`: expected
  visibility/schedule, nonzero duration matching the final local MP4, successful
  processing and no failure/rejection. A Studio row/video ID alone proves neither
  transferred bytes nor completed processing. A zero duration while still
  processing is pending, not automatic permission to delete/re-upload.
- Inspect update payloads: a helper resending `privacyStatus: private` can
  unpublish a public video; a status update omitting the prior schedule can clear
  it. Preserve/reassert only approved values, then re-read the final API state.
- Scheduling uses private + RFC3339 UTC `publishAt` and is limited to videos
  never previously public; check current API requirements and audit restrictions.
- For a public series, check the signed-out playlist after publication or reordering.
  Match each title link to its video ID, playlist ID and position. Keep duplicates.
  Exclude Play All and Shuffle. Check manual sorting if dates override positions.
  If a timestamp link stalls, open the video from the signed-out list, verify
  playback advances and seek in the player. Log route and sign-in state separately
  for list and playback checks. Verify end-screen targets and subscription channel.
  Expand the subscribe card to check overlap. For a playlist link, recheck the
  first playable video once all episodes are public.
- For replacements, record each playlist entry ID separately from the video ID.
  Verify all approved revisions before publishing. Read back visibility, switch
  the approved list and repeat the viewer check.
  Block retirement on any mismatch. Delete only explicitly approved, distinct
  old video IDs after checking ownership and excluding all replacements.
  Check other lists, descriptions and end screens for incoming links. Resolve them or get acceptance of broken links before retiring affected IDs. Get approval for out-of-scope edits. Verify saved targets, old ID absence and no ghost entries. A corrected draft has its own ID and scope.
- Read current project quotas and official method costs before a batch. Do not
  copy historical insert-cost numbers or switch API/browser route implicitly;
  on an approved mixed route, use one writer per operation and target ID. Reserve quota for final reads, playlist changes and retirement. Reconcile both routes by ID and report partial completion.

## いつ使うか

- 週次/隔週で動画を自動アップロードしたい
- 公開日時を予約しておきたい (例: 月曜 7:00 JST)
- サムネ + 概要欄 + タグ + プレイリストまで自動化したい

## 初回セットアップ (一度だけ)

1. **Google Cloud Console** で新規プロジェクト作成
2. **YouTube Data API v3** を有効化
3. **OAuth 同意画面**: 外部 / Testing でOK、自分の Google アカウントを test user に追加
4. **OAuth クライアント ID** 作成: アプリの種類 = **デスクトップアプリ**
5. `client_secret.json` ダウンロード → `secrets/client_secret.json` へ
6. 初回 Python 実行時にブラウザで認証 → `secrets/token.json` 生成
7. 以降は token 自動リフレッシュ

```powershell
pip install google-api-python-client google-auth-oauthlib google-auth-httplib2
```

## 公開予約コード (核)

The function below illustrates a **separately approved scheduling request**,
not the initial private-upload gate. Do not invoke it for an unapproved release.

```python
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from pathlib import Path

SCOPES = ["https://www.googleapis.com/auth/youtube.upload",
          "https://www.googleapis.com/auth/youtube"]

def get_youtube_client(secrets_dir: Path):
    token_path = secrets_dir / "token.json"
    creds = None
    if token_path.exists():
        creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)
    if not creds or not creds.valid:
        flow = InstalledAppFlow.from_client_secrets_file(
            str(secrets_dir / "client_secret.json"), SCOPES)
        creds = flow.run_local_server(port=0)
        token_path.write_text(creds.to_json(), encoding="utf-8")
    return build("youtube", "v3", credentials=creds)

def upload(yt, mp4: Path, title: str, description: str, tags: list[str],
           publish_at_utc: str, thumbnail: Path | None = None) -> str:
    body = {
        "snippet": {
            "title": title,
            "description": description,
            "tags": tags,
            "categoryId": "28",  # Science & Technology
            "defaultLanguage": "ja",
        },
        "status": {
            "privacyStatus": "private",     # 予約は private + publishAt
            "publishAt": publish_at_utc,    # RFC3339, e.g. "2026-06-22T22:00:00Z" = JST 月7:00
            "selfDeclaredMadeForKids": False,
        },
    }
    media = MediaFileUpload(str(mp4), chunksize=-1, resumable=True)
    req = yt.videos().insert(part="snippet,status", body=body, media_body=media)
    resp = req.execute()
    video_id = resp["id"]
    if thumbnail and thumbnail.exists():
        yt.thumbnails().set(videoId=video_id,
                            media_body=MediaFileUpload(str(thumbnail))).execute()
    return video_id
```

## 字幕 (captions) を API でアップロード

API接続が既に承認済みで正確な `.srt` を載せたい場合はData APIを使える。
Studio UIも利用可能だが、ネイティブfile chooserで詰まる場合があるため、保存後の
手動トラック本文/タイミングを読み戻す。UI不調だけを理由に新規API権限を取得しない。

**スコープが別**: 動画 insert は `youtube.upload` だが、**captions は `youtube.force-ssl` が必要**。captions も使うなら token をその両スコープで取り直す。

```python
SCOPES = ["https://www.googleapis.com/auth/youtube.force-ssl"]  # captions 操作に必須

def check_caption(items, video_id, lang, name, track_id=None):
    matches = []
    for item in items:
        s = item["snippet"]
        if (s["videoId"], s["language"], s["name"]) != (video_id, lang, name):
            continue
        kind = str(s.get("trackKind", "")).casefold()
        if kind == "asr":
            continue
        if kind != "standard":
            raise ValueError("Inspect unexpected caption type")
        matches.append(item)
    if not matches and not track_id:
        return "NO_MATCH"
    if len(matches) != 1 or (track_id and matches[0]["id"] != track_id):
        raise ValueError("Reconcile missing, changed or ambiguous track")
    s = matches[0]["snippet"]
    if s["status"] == "failed":
        raise ValueError("Inspect caption failure before retry")
    return "SERVING" if s["status"] == "serving" and s["isDraft"] is False else "PENDING"

def insert_first_caption(yt, video_id, lang, name, srt_path):
    # Only after approval, NO_MATCH and reconciliation of prior requests.
    from googleapiclient.http import MediaFileUpload
    snippet = dict(videoId=video_id, language=lang, name=name, isDraft=False)
    media = MediaFileUpload(srt_path, mimetype="application/octet-stream", resumable=False)
    return yt.captions().insert(part="snippet", body={"snippet": snippet},
                                media_body=media).execute()["id"]
```

- 対象動画の `captions.list(part="snippet")` の全件を渡す。動画の字幕有無と食い違う場合も[字幕トラック](https://developers.google.com/youtube/v3/docs/captions)を直接確認し、一覧表示だけで再投入しない。
- 初回の `NO_MATCH` で転送履歴もなければ、承認済みの時刻付き SRT を `captions.insert` で送る。返却 ID を保存し、再照合時は必ず渡す。中断時は先に転送結果を照合する。
- `PENDING` は公開保留。`SERVING` でも、保存した手動字幕の ID を指定し、承認済みの手段で取り直す。承認済み SRT と全区間の本文・折り返し・開始終了時刻を照合し、件数と最大時刻差を記録する。取得できなければ未確認とする。差し替えは対象 ID と許可を確認し、同名トラックを一括削除しない。
- クォータ: `captions.insert` = 400 units/本（通常バケット 10,000 units/日から消費）。

## カスタムサムネは別の認証ゲート

`thumbnails().set` も、Studio UI 手動も、**「ワンタイム認証 / 上級者向け機能」**（自撮り動画 or 身分証、審査 ~24h）が未完了だと使えない。これは**長尺動画用の電話認証とは別物**。未認証だとサムネは数枚だけ通って以降ブロックされることがある。サムネが効かないときはまずこの verification 状態を疑う。

## AI 開示 (改変/合成コンテンツ) の判定

VOICEVOX 等の**合成音声 + イラストキャラ + AI 制作支援(台本/サムネ/字幕生成)**は、YouTube の「開示**不要**」例に該当するので `AI の使用 = いいえ` でよい。開示が要るのは「実在人物が言っていないことを言ったように見せる」「実際の出来事を改変」など写真リアルで誤解を招くもの。合成音声を使っている旨は概要欄クレジットで別途明示すれば誠実性も担保できる。参照: https://support.google.com/youtube/answer/14328491

## クォータと制約

| 項目                          | 値                                                                                                                |
| ----------------------------- | ----------------------------------------------------------------------------------------------------------------- |
| 1日のクォータ                 | **10,000 units** (デフォルト、`videos.insert` と `search.list` 以外)                                              |
| videos.insert                 | 専用バケット **100 回/日** (1 回 1 消費)                                                                          |
| thumbnails.set                | 50 units                                                                                                          |
| captions.insert               | 400 units                                                                                                         |
| 動画あたり最大                | 256GB or 12時間                                                                                                   |
| **未監査の API プロジェクト** | 2020-07-28 以降に作成した未監査プロジェクトからのアップロードは private 固定 (監査申請で解除。予約公開も効かない) |

→ 週1〜3本のチャンネルなら問題なし。最新値は https://developers.google.com/youtube/v3/determine_quota_cost で確認。

## 公開時刻の指定 (JST → UTC 変換)

```python
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

# 例: 月曜 7:00 JST の次の発生
jst = ZoneInfo("Asia/Tokyo")
target_jst = datetime(2026, 6, 22, 7, 0, tzinfo=jst)
publish_at_utc = target_jst.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
```

## メタデータのベストプラクティス

| 項目              | 戦略                                                                      |
| ----------------- | ------------------------------------------------------------------------- |
| タイトル          | 60字以内、`【AI週報 #12】` 等の固定 prefix で連番感                       |
| 概要欄            | 1行目で結論、2行目以降にタイムスタンプ + 元URLリスト                      |
| タグ              | 5〜15個。固定 ("AI","Copilot","Azure") + 当週固有                         |
| categoryId        | `28` = Science & Technology                                               |
| defaultLanguage   | `ja`                                                                      |
| AI/合成音声の明示 | 概要欄クレジットで任意に明示。YouTube の開示要否は上の「AI 開示」節で判定 |

## タイムスタンプ自動生成 (SRTから)

```python
def srt_to_chapters(srt_path: Path, headings: list[str]) -> str:
    """SRT から各スライドの開始秒を抜き出して "00:00 タイトル" 形式に。"""
    lines = []
    cur = 0.0
    for i, h in enumerate(headings):
        ts = f"{int(cur//60):02d}:{int(cur%60):02d}"
        lines.append(f"{ts} {h}")
        # 各スライドの長さは srt から計算 ...
    return "\n".join(lines)
```

上の関数は未完成の例で、そのままでは全章が `00:00` になるため公開に使用しない。
実MP4の場面開始を検証し、同期確認済みSRTなどから実時刻を割り当てる。
YouTubeの現行チャプター要件も確認し、表示された章を保存後に読み戻す。

## 失敗時のフェイルセーフ

| 失敗箇所                | 対処                                                                 |
| ----------------------- | -------------------------------------------------------------------- |
| OAuth token 期限切れ    | `creds.refresh(Request())` で自動更新。失敗時はフロー再実行          |
| upload 中ネットワーク断 | `resumable=True` で resumable upload。`req.next_chunk()` でリトライ  |
| クォータ超過 (403)      | 対象の書き込みを止める。枠の回復後に同じIDを再照合し、未反映分だけ再開する。必要なら増枠を提案する |
| メタデータ拒否 (400)    | タイトル 100字超 / カテゴリ無効 等。lint してから insert             |
| 動画削除されたい        | `yt.videos().delete(id=video_id).execute()` (1日のクォータ 50 units) |

## 通知

成功/失敗を Teams に投げる場合は Workflows の webhook を使う（旧 Office 365 コネクタの Incoming Webhook は 2026-04-30 に廃止）。payload は Adaptive Card:

```python
import requests
card = {"type": "AdaptiveCard", "version": "1.4", "body": [
    {"type": "TextBlock", "wrap": True,
     "text": f"公開予約完了: {title}\nhttps://youtube.com/watch?v={video_id}\n予定: {publish_at_jst}"}]}
requests.post(TEAMS_WORKFLOW_URL, json={"type": "message", "attachments": [
    {"contentType": "application/vnd.microsoft.card.adaptive", "content": card}]})
```

## 倫理 / コンプライアンス

- AI 制作であることを概要欄で明示する（誠実性のため。YouTube の開示義務とは別）
- 元記事 URL を概要欄に必ず掲載
- 本文丸読みは避けて要約 + 引用範囲に留める
- 顧客名・社内情報を含めない
- 全動画で実メディアと内容のレビューを完了してから公開する。月1本の抜き取りだけで全話の承認を代替しない。
