"""Markdown rendering of the monthly report for one to eight environments."""

from __future__ import annotations

from datetime import date

from .change_notes import change_notes_markdown
from .config import Config
from .formatting import percentage
from .model import Insights, service_change_hypothesis, service_trend_table
from .summarize import advisor_category_validated
from . import strings_ja as S

CATEGORIES = ("Cost", "Security", "Reliability", "OpEx")
NL = "\n"
QUOTE_BREAK = "> "  # blank quote line; the trailing space is kept so the output stays identical to earlier reports


def table_line(cells: list[str]) -> str:
    return "| " + " | ".join(cells) + " |"


def table_header(first: str, labels: list[str], with_total: bool) -> list[str]:
    columns = [first, *labels, *(["合計"] if with_total else [])]
    alignment = ["---"] + ["---:"] * (len(columns) - 1)
    return [table_line(columns), table_line(alignment)]


def render_markdown(config: Config, insights: Insights, report_date: date, change_notes: dict | None) -> str:
    envs = insights.envs
    labels = [env.label for env in envs]
    with_total = len(envs) > 1
    data_as_of = insights.data_as_of
    latest_month = insights.latest_month
    previous_month = insights.previous_month
    summaries = insights.summaries
    total_label = insights.total_label
    yen = insights.fmt

    costs = table_header("月", labels, with_total)
    for month in insights.months:
        values = [env.months_map[month] for env in envs]
        cells = [yen(value) for value in values] + ([yen(sum(values))] if with_total else [])
        costs.append(table_line([month, *cells]))

    advisor_rows = table_header("カテゴリ", labels, with_total)
    for category in CATEGORIES:
        advisors = [summary["advisor"][category] for summary in summaries]
        cells = [
            "0件 (未検証・要再収集)"
            if item["total"] == 0 and not advisor_category_validated(summary, category)
            else f"{item['total']}件 (High {item['high']})"
            for summary, item in zip(summaries, advisors)
        ]
        if with_total:
            total_count = sum(item["total"] for item in advisors)
            total_high = sum(item["high"] for item in advisors)
            any_unverified_zero = any(
                item["total"] == 0 and not advisor_category_validated(summary, category)
                for summary, item in zip(summaries, advisors)
            )
            if total_count == 0 and any_unverified_zero:
                cells.append("0件 (未検証・要再収集)")
            elif any_unverified_zero:
                cells.append(f"{total_count}件 (High {total_high}・一部未検証)")
            else:
                cells.append(f"{total_count}件 (High {total_high})")
        advisor_rows.append(table_line([category, *cells]))

    security_updates = insights.counter_total("updates")
    encryption = insights.counter_total("encryption")
    disks = insights.counter_total("zones")
    outbound = insights.counter_total("outbound")
    right_size = insights.counter_total("right_size")
    reservations = insights.counter_total("reservations")
    unattached_disks = insights.counter_total("unattached_disks")
    cost_summary = f"低使用率VM {right_size}件" if right_size else f"VM RI {reservations}件、未接続ディスク {unattached_disks}件の精査"

    run_rate_rows = [
        f"| 環境 | 前月 {previous_month} 確定値（{data_as_of.isoformat()} 再取得） | 当月実績 | 月末ランレート | 前月確定値比 | 判断 |",
        "| --- | ---: | ---: | ---: | ---: | --- |",
    ]
    for env in envs:
        key = env.key
        run_rate_rows.append(
            f"| {env.label} | {yen(insights.previous[key])} | {yen(insights.latest[key])} | {yen(insights.projection[key])} | "
            f"{percentage(insights.projection[key], insights.previous[key])} | {insights.assessment[key]} |"
        )

    service_change_rows = ["| 環境 | サービス | 月末ランレート | 前月比 | 確認仮説 |", "| --- | --- | ---: | ---: | --- |"]
    for env in envs:
        for driver in insights.drivers[env.key]:
            service_change_rows.append(
                f"| {env.label} | {driver['service']} | {yen(driver['projected'])} | {percentage(driver['projected'], driver['previous'])} | "
                f"{service_change_hypothesis(driver, insights.threshold)} |"
            )

    action_rows = ["| 優先度 | アクション | 影響度 | 実行容易性 | 対象 / 意思決定 | 目安 |", "| --- | --- | --- | --- | --- | --- |"]
    for action in insights.priority_actions:
        action_rows.append(
            f"| {action['priority']} | {action['action']} | {action['impact']} | {action['feasibility']} | {action['scope']}。{action['decision']} | {action['timing']} |"
        )

    def trend_block(env) -> str:
        table = service_trend_table(insights.trend[env.key], "サービス", latest_month, previous_month, insights.threshold, insights.fmt)
        return f"### {env.label}\n\n" + table_line(table[0]) + "\n| --- | ---: | ---: | ---: | --- |\n" + NL.join(table_line(row) for row in table[1:])

    latest_values = "、".join(f"{env.label} {yen(insights.latest[env.key])}" for env in envs)
    projection_values = "、".join(f"{env.label} {yen(insights.projection[env.key])}" for env in envs)
    early_note = f"- {S.early_month_note(data_as_of.day)}\n" if insights.early_month else ""

    return f"""# {config.display_name} Azure 環境 簡易月次レポート

> レポート作成日: {report_date.isoformat()}
{QUOTE_BREAK}
> データ取得日: {data_as_of.isoformat()}（Azure Cost Management / Azure Advisor）
>
> 通貨: {insights.currency}
{QUOTE_BREAK}
> 対象: Azure {insights.scope_label}サブスクリプション

## エグゼクティブサマリー

| 優先度 | 要点 | 根拠 |
| --- | --- | --- |
| 🔴 | 更新管理・暗号化の是正 | {total_label}: 更新管理 {security_updates}件、Encryption at host {encryption}件 |
| 🔴 | 可用性のゾーン整合性 | {total_label}: VM/ディスクのゾーン不整合 {disks}件 |
| 🟠 | コスト最適化 | {total_label}: {cost_summary} |
| 🟠 | 明示的なアウトバウンド方式 | {total_label}: Advisor 推奨 {outbound}件 |

## コスト推移

{NL.join(costs)}

- {latest_month} は {data_as_of.month}/{data_as_of.day} 時点の実績です。{latest_values}です。
- 月末単純推定は{projection_values}です。確定請求額ではありません。
- 月途中の実績と前月確定値を直接比較せず、以下では日割りの月末ランレートで比較します。
{early_note}
## 変化インサイト

### 前月確定値とのランレート比較

{NL.join(run_rate_rows)}

### サービス別の差分確認仮説

{NL.join(service_change_rows)}

ランレート差分は原因の断定ではありません。月末確定後に利用量、SKU、稼働時間と請求計上タイミングを明細で切り分けます。

{change_notes_markdown(change_notes)}
## {latest_month} の主なサービス（月末換算と前月比）

月末換算は {latest_month} 実績を経過日数で割り、月の日数を掛けた参考値です。前月確定値との差が ±{insights.threshold:.0f}% 以内は横ばいとしています。

{(NL + NL).join(trend_block(env) for env in envs)}

## Advisor サマリー

{NL.join(advisor_rows)}

## 優先アクション

優先順位は件数順ではなく、影響度と実行容易性、必要な意思決定を基準に設定しています。

{NL.join(action_rows)}

## 注意事項

- Azure Advisor の推奨件数・対象リソースは日々変動します。最新の状況は Azure Portal でご確認ください。
- コスト削減見込額は Azure Advisor の推定値に基づく概算値です。実際の削減額は、利用状況・価格改定・為替変動等により異なる場合があります。
- {latest_month} のコストは月途中の実績を含むため、確定請求額ではありません。
"""
