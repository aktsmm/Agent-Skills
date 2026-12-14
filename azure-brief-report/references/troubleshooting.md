# トラブルシューティング

| 症状 | 原因と対処 |
| --- | --- |
| Cost Management が HTTP 429 | 呼び出し制限。収集は自動で待って再試行する（`Retry-After` 優先）。続くときは時間をおき、失敗した環境だけ `--environment <key>` で再収集する。複数月の推移分析では総計クエリを繰り返さず、月次 × `ServiceName` 集計行の合算で検算し、`drill_cost_change.py` による ResourceGroup / ResourceId 深掘りはスパイク月・対象環境に絞って 1 回 1 クエリずつ実行する。 |
| `Unable to acquire an Azure Resource Manager token` | サインインしていない。`collect_azure_usage.py --login` を実行する。条件付きアクセスやブロックで失敗するときは、別経路（device code、アプリ認証）へ切り替えず、管理者に確認する。 |
| `check_access.py` が `missing-permission` | 対象サブスクリプションで Cost Management と Advisor の読み取り権限がない。権限を持つ人に依頼する。権限を取得できない環境は、その環境を除いて完成版にしない。 |
| `The cost window ... spans N days` | 取得期間が 364 日を超える。`collection.monthsBack` を減らす。 |
| `No cost rows exist for YYYY/MM yet` | 当月の Cost 行がまだない（月初は反映が遅れる）。時間をおいて収集し直す。 |
| `did not cover YYYY/MM` | ある環境の取得期間が、他の環境にある月を含んでいない。全環境を同じ日に収集し直す。 |
| `Cost data contains multiple currencies` | 環境間で通貨が異なる。通貨ごとに別レポートにするか、設定を分ける。 |
| `Cost Management returned more than 50 pages` | 結果が大きすぎる。取得期間か粒度を見直す。部分的なデータは使わない。 |
| `.../already holds a run` | 既存の収集結果を守る動作。やり直すときは、ユーザーの確認後に `--supersede` を付ける。 |
| `verify`: `provenance` が FAIL | 取得履歴のない過去 run。再現確認なら `--replay`（`REPLAY_PASS` は配布不可）。配布するなら新しく収集する。 |
| `verify`: `collected-date-consistency` / `category-date-consistency` / `window-consistency` が FAIL | 環境やカテゴリごとに収集日や期間が違う（日付をまたいだ収集を含む）。同じ日に全環境を再収集する（`--supersede`）。 |
| `verify`: `advisor-zero-verified` が FAIL | 原因で対処を分ける。`(count-mismatch)` は raw が健全なら `analyze_azure_usage.py` → `build_report.py` をやり直す。`(malformed)` や `advisorPages` 欠落（旧版 run の再利用）は、同日中なら `--environment <key>` で対象環境だけ再収集し、日付をまたぐ場合は収集日整合のため全環境を再収集する（`--supersede`）。 |
| `verify`: `raw-files` が FAIL / `Raw file is missing` | raw ファイルが欠けている。その環境を `collect_azure_usage.py --environment <key> --collect` で再収集し、analyze → build をやり直す。 |
| `verify`: `summary-matches-raw` / `report-matches-inputs` が FAIL | 分析または生成のあとで raw・summary・change-notes が変わった。`analyze_azure_usage.py` → `build_report.py` をやり直す。 |
| `verify`: `pdf-inspected` が FAIL | PyMuPDF（`pip install pymupdf`）がないか、PDF を読めない。本文検査なしの PDF は配布判定しない。 |
| `verify`: `pdf-paired-with-pptx` が FAIL | PDF または PPTX が、出力時に記録したものと違う（差し替え・再保存）。`build_report.py` で作り直す。 |
| `verify`: `environment-identity` が FAIL | 設定のテナントまたはサブスクリプションが、データ収集時と違う。設定を戻すか、新しい環境で収集し直す。 |
| `publish: archiving the previous files failed` | 新しい成果物は配置済み。旧ファイルの退避だけ失敗している。次の `build_report.py`（または公開の回復処理）が自動で完了する。 |
| 公開が途中で止まった（`.publish-journal.json` や `.prev` / `.new` が残る） | 次の `build_report.py` が先に自動で元の状態へ戻すか退避を完了する。手で削除しない。 |
| `verify`: `no-identifiers` / `customer-safe` が FAIL | 成果物に ID、社内語、コマンド、パスが入っている。`change-notes.json` やテンプレートの文言を直して作り直す。 |
| PDF が暗号化されている | PowerPoint の秘密度ラベルによる。ラベルを見直して PPTX を作り直す（配布してよいラベルを使う）。保護を外したり回避したりしない。 |
| `The report is already open` | 出力先の PPTX が PowerPoint で開いている。閉じてから `build_report.py` を実行する（保存していない変更がある場合は先に保存する）。 |
| `The PowerPoint template is protected` | テンプレートが組織の情報保護で暗号化されている（Office 形式のファイルを同期フォルダーに置くと起きる）。同梱の `assets/template.pptx.dat` は暗号化されないので、既定のままなら起きない。`--template` に渡したファイルなら、保護されていないコピーを同期フォルダーの外に作って渡す。保護を外したり回避したりしない。 |
| PowerPoint や PowerShell がない環境 | PDF を作れないため完成版にならない。`verify_report.py --allow-no-pdf` は `PARTIAL`（配布不可）。 |
| `Time zone data ... is unavailable` | `pip install tzdata`。 |
| 件数が Portal と合わない | Advisor は日々変動する。RI 推奨は重複して返る（`max_group` で数える）。Portal の表示を正本とし、取得日を明記する。 |
| 原因を説明したい | `drill_cost_change.py` で日次 → リソース別 → メーター別 → Azure アクティビティログの順に確認する。メーターが予約適用から従量課金に変わっていれば予約の終了を疑う。予約の満了日は購入者や請求管理者しか見られないことが多い。また、Backup / Recovery Services vault は削除要求後も `Deleting` や soft-delete retention（`scheduledPurgeTime`）待ちで残るが、保持状態と課金停止タイミングは一致しないことがあるため、削除状態と Cost Management 反映遅延後の利用日別コストを別々に確認する（証拠が揃わなければ削減効果は未確認とする）。確認できない点は `caveat` に残す。 |
