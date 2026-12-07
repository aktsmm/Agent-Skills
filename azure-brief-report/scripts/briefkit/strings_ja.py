"""Japanese wording shared by the Markdown and PowerPoint renderers (locale ja).

Advisor problem labels and priority actions live in assets/*.json so they can be edited per customer.
"""

from __future__ import annotations

# Run-rate wording
NO_COMPARISON = "比較対象なし。新規計上か利用開始日を確認"
FLAT_ASSESSMENT = "概ね横ばい。月末確定後に再確認"
NEW_OR_TIMING = "新規計上または請求タイミングを確認"
FLAT_SERVICE = "日数補正後は横ばい。大きな実需要変化は未検出"
SERVICE_CHECK = "利用量・SKU・稼働時間と請求計上を切り分けて確認"


def changed_assessment(increase: bool) -> str:
    return f"日数補正後も{'増加' if increase else '減少'}見込み。要因を確認"


def trend_label(projected: float, previous: float, threshold: float) -> str:
    if previous == 0:
        return "新規" if projected else "-"
    change_percent = (projected - previous) / previous * 100
    if abs(change_percent) <= threshold:
        return f"→ {change_percent:+.1f}% 横ばい"
    return f"{'▲' if change_percent > 0 else '▼'} {change_percent:+.1f}% {'増' if change_percent > 0 else '減'}"


def trend_header(label: str, latest_month: str, previous_month: str) -> list[str]:
    return [label, f"{latest_month[5:]}月実績", "月末換算", f"{previous_month[5:]}月確定", "前月比"]


def advisor_scope(count: int, high_count: int) -> str:
    high_detail = f"（High {high_count}）" if high_count else ""
    return f"{count}件{high_detail}"


def early_month_note(elapsed_days: int) -> str:
    return f"経過日数が{elapsed_days}日と少ないため、月末換算は参考値です。"


# Slide titles, subtitles and speaker notes without environment-specific values
COVER_SUBTITLE = "Azure Advisor 推奨事項 / コスト推移分析"
COVER_NOTE = "Azure Cost ManagementとAzure Advisorの同日取得値を使った月次レポートです。月途中のコストは確定請求額ではありません。"
SUMMARY_TITLE = "エグゼクティブサマリー"
SUMMARY_SUBTITLE = "Azure Advisorの実測値と月途中のコスト実績に基づく優先確認事項"
SUMMARY_NOTE = "Advisorの推奨件数は取得時点の値です。優先順位は件数順ではなく、影響度、実行容易性、必要な意思決定を基準にしています。"
COST_TREND_TITLE = "コスト推移・分析"
COST_TREND_FOOTNOTE = "※ 月途中の実績は前月確定値と直接比較せず、日割りランレートで比較します。確定請求額ではありません。"
SERVICES_NOTE = "サービス別に、当月の月途中実績を月末換算した値と前月確定値を比較しています。前月との差が5%以内は横ばい、それを超える場合は増加（▲）または減少（▼）としています。前月に大きく計上され当月に計上がないサービスも表に含めています。ここで示す増減は確認仮説であり、原因は月末確定後に利用量、SKU、稼働時間と請求計上タイミングを分けて判断します。"
SERVICES_DEFAULT_HYPOTHESIS = "日数補正後も差異が残る項目は、利用量・SKU・稼働時間と請求計上タイミングを明細で切り分けます。"

COST_OPT_TITLE = "コスト最適化"
COST_OPT_SUBTITLE = "低使用率VM、予約インスタンス、未接続ディスクをAzure Portalで精査"
COST_OPT_NOTE = "予約インスタンスの推奨は検索期間と期間別の組み合わせによって重複して見える場合があります。削減額と購入判断はAzure Portalの最新表示を正本とします。"
SECURITY_TITLE = "セキュリティ"
SECURITY_SUBTITLE = "更新管理、Encryption at host、Guest Configurationを優先して是正計画を作成"
SECURITY_NOTE = "Advisorの検出は構成や評価範囲の変化でも増減します。件数だけでリスク増減を断定せず、対象VMと現在の管理方式を確認して是正計画を作成します。"
RELIABILITY_TITLE = "信頼性・可用性"
RELIABILITY_SUBTITLE = "ゾーン整合性、ゾーン冗長化、VM Scale Sets Flexを可用性要件と合わせて評価"
RELIABILITY_NOTE = "可用性推奨はすべてを即時変更するものではありません。サービス停止、データ複製、ネットワーク設計、コストへの影響を含めて設計判断を行います。"
OPEX_TITLE = "オペレーショナルエクセレンス"
OPEX_SUBTITLE = "可視化、明示的なアウトバウンド、Trusted Launch、ネットワーク監視を整備"
OPEX_NOTE = "明示的アウトバウンドの設計は、NAT Gateway、Load Balancer、パブリックIPなどの選択肢と、既存のネットワーク境界・可観測性を合わせて評価します。"
ACTIONS_TITLE = "優先アクションと注意事項"
ACTIONS_SUBTITLE = "顧客向け対応計画の起点。数値は取得時点のAdvisor実測値"
ACTIONS_NOTE = "優先順位は件数順ではなく、影響度、実行容易性、必要な意思決定で設定しています。P1はセキュリティ基準の是正、P2は実行しやすいコスト最適化、P3以降は設計判断を要する可用性とネットワーク運用です。"
