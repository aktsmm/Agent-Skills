"""PowerPoint rendering of the monthly report for one to eight environments.

Layout contract: two environments reproduce the established layout (side-by-side tables, one
ranking slide). One environment uses full-width tables. Three or more environments are split
into pages of two environments per slide and use tables instead of side-by-side run-rate cards.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path
from xml.sax.saxutils import escape

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.oxml import parse_xml
from pptx.oxml.ns import nsdecls
from pptx.util import Inches, Pt

from . import strings_ja as S
from .config import Config
from .formatting import percentage
from .model import EnvReport, Insights, service_trend_table
from .rules import japanese_problem, per_environment_counts
from .summarize import advisor_category_validated

DEFAULT_TEMPLATE = Path(__file__).resolve().parents[2] / "assets" / "template.pptx.dat"
OLE_HEADER = b"\xd0\xcf\x11\xe0"  # an Office file wrapped by information protection is no longer a ZIP package
SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)
NAVY = RGBColor(0x00, 0x32, 0x6E)
BLUE = RGBColor(0x00, 0x78, 0xD4)
RED = RGBColor(0xC0, 0x39, 0x2B)
ORANGE = RGBColor(0xE6, 0x7E, 0x22)
GREEN = RGBColor(0x10, 0x7C, 0x10)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
INK = RGBColor(0x33, 0x33, 0x33)
GRAY = RGBColor(0x66, 0x66, 0x66)
PALE_BLUE = RGBColor(0xD6, 0xEA, 0xF8)
PALE_RED = RGBColor(0xFA, 0xDB, 0xD8)
PALE_GREEN = RGBColor(0xD5, 0xF5, 0xE3)
PALE_ORANGE = RGBColor(0xFD, 0xEB, 0xD0)
PALE_GRAY = RGBColor(0xF0, 0xF0, 0xF0)
SUBTITLE_BLUE = RGBColor(0xB8, 0xD7, 0xF0)
LEFT_POSITIONS = (Inches(0.5), Inches(6.85))
PAGE_SIZE = 2


class Deck:
    """Builds slides with a shared font and collects the speaker notes in slide order."""

    def __init__(self, presentation, font_name: str, data_as_of: date, currency: str) -> None:
        self.presentation = presentation
        self.font_name = font_name
        self.data_as_of = data_as_of
        self.currency = currency
        self.notes: list[str] = []

    def new_slide(self):
        self.notes.append("")
        return self.presentation.slides.add_slide(self.presentation.slide_layouts[6])

    def set_note(self, text: str) -> None:
        self.notes[-1] = text

    def box(self, slide, left, top, width, height, color, rounded: bool = False):
        shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE, left, top, width, height)
        shape.fill.solid()
        shape.fill.fore_color.rgb = color
        shape.line.fill.background()
        return shape

    def text(self, slide, left, top, width, height, text: str, size: float = 12, bold: bool = False, color=INK, align=PP_ALIGN.LEFT, auto_fit: bool = True):
        textbox = slide.shapes.add_textbox(left, top, width, height)
        frame = textbox.text_frame
        frame.word_wrap = True
        frame.margin_left = Inches(0.05)
        frame.margin_right = Inches(0.05)
        frame.margin_top = Inches(0.04)
        frame.margin_bottom = Inches(0.04)
        frame.vertical_anchor = MSO_ANCHOR.TOP
        if auto_fit:
            frame.auto_size = MSO_AUTO_SIZE.TEXT_TO_FIT_SHAPE
        paragraph = frame.paragraphs[0]
        paragraph.text = text
        paragraph.alignment = align
        paragraph.font.name = self.font_name
        paragraph.font.size = Pt(size)
        paragraph.font.bold = bold
        paragraph.font.color.rgb = color
        return textbox

    def table(self, slide, left, top, width, height, rows: list[list[str]], font_size: int = 10, widths=None):
        table = slide.shapes.add_table(len(rows), len(rows[0]), left, top, width, height).table
        if widths:
            for index, column_width in enumerate(widths):
                table.columns[index].width = column_width
        for row_index, row in enumerate(rows):
            for column_index, value in enumerate(row):
                cell = table.cell(row_index, column_index)
                cell.text = str(value)
                cell.text_frame.word_wrap = True
                for paragraph in cell.text_frame.paragraphs:
                    paragraph.font.name = self.font_name
                    paragraph.font.size = Pt(font_size)
                    if row_index == 0:
                        paragraph.font.bold = True
                        paragraph.font.color.rgb = WHITE
                        paragraph.alignment = PP_ALIGN.CENTER
                    else:
                        paragraph.font.color.rgb = INK
                if row_index == 0:
                    cell.fill.solid()
                    cell.fill.fore_color.rgb = BLUE
                elif row_index % 2 == 0:
                    cell.fill.solid()
                    cell.fill.fore_color.rgb = PALE_GRAY
        return table

    def header(self, slide, title: str, subtitle: str) -> None:
        self.box(slide, 0, 0, SLIDE_W, Inches(1.0), NAVY)
        self.text(slide, Inches(0.5), Inches(0.15), Inches(12.1), Inches(0.42), title, 25, True, WHITE)
        self.text(slide, Inches(0.5), Inches(0.6), Inches(12.1), Inches(0.22), subtitle, 10, False, SUBTITLE_BLUE)

    def footer(self, slide) -> None:
        index = len(self.presentation.slides)
        self.box(slide, 0, Inches(7.14), SLIDE_W, Inches(0.22), PALE_GRAY)
        self.text(slide, Inches(0.4), Inches(7.17), Inches(11.5), Inches(0.12), f"データ取得日: {self.data_as_of.isoformat()} | 通貨: {self.currency} | Azure Cost Management / Azure Advisor", 7, False, GRAY, auto_fit=False)
        self.text(slide, Inches(12.3), Inches(7.16), Inches(0.5), Inches(0.12), str(index), 8, False, GRAY, PP_ALIGN.RIGHT, False)

    def card(self, slide, left, top, width, height, title, lines, fill, title_color=NAVY) -> None:
        self.box(slide, left, top, width, height, fill, rounded=True)
        self.text(slide, left + Inches(0.15), top + Inches(0.12), width - Inches(0.3), Inches(0.3), title, 12, True, title_color)
        self.text(slide, left + Inches(0.15), top + Inches(0.52), width - Inches(0.3), height - Inches(0.64), "\n".join(lines), 10.5, False, INK)


def set_notes_text(slide, text: str) -> None:
    notes_slide = slide.notes_slide
    text_frame = notes_slide.notes_text_frame
    if text_frame is not None:
        text_frame.text = text
        return
    body_placeholder = parse_xml(
        f"""<p:sp {nsdecls('p', 'a')}>
                    <p:nvSpPr>
                        <p:cNvPr id="2" name="Notes Placeholder 1"/>
                        <p:cNvSpPr txBox="1"/>
                        <p:nvPr><p:ph type="body" idx="1"/></p:nvPr>
                    </p:nvSpPr>
                    <p:spPr/>
                    <p:txBody>
                        <a:bodyPr/><a:lstStyle/>
                        <a:p><a:r><a:t>{escape(text)}</a:t></a:r></a:p>
                    </p:txBody>
                </p:sp>"""
    )
    notes_slide._element.cSld.spTree.append(body_placeholder)
    if notes_slide.notes_text_frame is None:
        raise RuntimeError("Unable to create the speaker-notes body placeholder.")


def check_template_readable(template: Path) -> None:
    """Fails with guidance when the template is missing or encrypted by information protection."""
    if not template.exists():
        raise FileNotFoundError(f"PowerPoint template is missing: {template}")
    with template.open("rb") as handle:
        if handle.read(4) == OLE_HEADER:
            raise ValueError(
                f"The PowerPoint template is protected (encrypted by organizational information protection) and cannot be read: {template}. "
                "Pass an unprotected copy outside the synced folder with --template, or use the bundled assets/template.pptx.dat."
            )


def new_presentation(template: Path) -> Presentation:
    check_template_readable(template)
    presentation = Presentation(str(template))
    for slide_id in list(presentation.slides._sldIdLst):
        presentation.part.drop_rel(slide_id.rId)
        presentation.slides._sldIdLst.remove(slide_id)
    presentation.slide_width = SLIDE_W
    presentation.slide_height = SLIDE_H
    return presentation


def pages(envs: tuple[EnvReport, ...]) -> list[tuple[EnvReport, ...]]:
    return [tuple(envs[index:index + PAGE_SIZE]) for index in range(0, len(envs), PAGE_SIZE)]


def page_title(title: str, page_index: int, page_count: int) -> str:
    return f"{title} ({page_index + 1}/{page_count})" if page_count > 1 else title


def group_rows(insights: Insights, env: EnvReport, category: str) -> list[list[str]]:
    rows = [[f"{env.label}の主な推奨", "件数", "High"]]
    for group in env.summary["advisor"][category]["groups"][:5]:
        rows.append([japanese_problem(insights.ruleset, group["problem"]), f"{group['count']}件", f"{group['highCount']}件"])
    if len(rows) == 1:
        label = "推奨なし（取得済み）" if advisor_category_validated(env.summary, category) else "推奨なし（未検証・要再収集）"
        rows.append([label, "0件", "0件"])
    return rows


def column_widths(first: float, count: int, available: float, cap: float) -> list:
    each = min(cap, available / count) if count else cap
    return [Inches(first)] + [Inches(each)] * count


def font_for(count: int, regular: int) -> int:
    return regular if count <= 3 else max(regular - 1, 9) if count == 4 else 9


def count_phrase(insights: Insights, counter_id: str, separator: str) -> str:
    counts = per_environment_counts(insights.ruleset, insights.summaries, counter_id)
    envs = insights.envs
    if len(envs) == 1:
        return f"{counts[0]}件"
    if len(envs) == 2:
        return separator.join(f"{env.short_label} {count}件" for env, count in zip(envs, counts))
    return f"合計 {sum(counts)}件"


def total_phrase(insights: Insights, counter_id: str) -> str:
    total = insights.counter_total(counter_id)
    envs = insights.envs
    if len(envs) == 1:
        return f"{total}件"
    prefix = "/".join(env.short_label for env in envs) if len(envs) == 2 else f"全{len(envs)}環境"
    return f"{prefix}合計 {total}件"


def build_presentation(config: Config, insights: Insights, report_date: date, change_notes: dict | None, output_path: Path, template: Path = DEFAULT_TEMPLATE) -> tuple[int, list[str]]:
    envs = insights.envs
    summaries = insights.summaries
    count = len(envs)
    with_total = count > 1
    data_as_of = insights.data_as_of
    latest_month = insights.latest_month
    previous_month = insights.previous_month
    threshold = insights.threshold

    totals = [sum(item["total"] for item in summary["advisor"].values()) for summary in summaries]
    highs = [sum(item["high"] for item in summary["advisor"].values()) for summary in summaries]

    def counts(counter_id: str) -> list[int]:
        return per_environment_counts(insights.ruleset, summaries, counter_id)

    right_size = counts("right_size")
    updates = counts("updates")
    encryption = counts("encryption")
    disks = counts("zones")
    outbound = counts("outbound")

    presentation = new_presentation(template)
    deck = Deck(presentation, config.font_name, data_as_of, insights.currency)
    yen = insights.fmt
    footnote = S.COST_TREND_FOOTNOTE + (f" {S.early_month_note(data_as_of.day)}" if insights.early_month else "")

    slide = deck.new_slide()
    deck.box(slide, 0, 0, SLIDE_W, Inches(4.15), NAVY)
    deck.box(slide, 0, Inches(5.85), SLIDE_W, Inches(1.55), BLUE)
    deck.text(slide, Inches(0.9), Inches(0.95), Inches(11.5), Inches(1.2), f"{config.display_name} Azure 環境\n簡易月次レポート", 31, True, WHITE)
    deck.text(slide, Inches(0.9), Inches(2.7), Inches(11.0), Inches(0.35), S.COVER_SUBTITLE, 17, False, SUBTITLE_BLUE)
    deck.text(slide, Inches(0.9), Inches(3.28), Inches(11.0), Inches(0.28), f"{insights.scope_label}のAzure利用状況を対象", 13, False, SUBTITLE_BLUE)
    deck.text(slide, Inches(0.9), Inches(6.15), Inches(11.0), Inches(0.25), f"レポート作成日: {report_date.isoformat()} / データ取得日: {data_as_of.isoformat()} / 通貨: {insights.currency}", 13, True, WHITE)
    deck.text(slide, Inches(0.9), Inches(6.62), Inches(11.0), Inches(0.2), f"{latest_month} は {data_as_of.month}/{data_as_of.day} 時点の月途中実績を含みます。", 10, False, WHITE)
    deck.set_note(S.COVER_NOTE)

    slide = deck.new_slide()
    deck.header(slide, S.SUMMARY_TITLE, S.SUMMARY_SUBTITLE)
    compact = count >= 4

    def metric_row(name: str, values: list[int]) -> list[str]:
        return [name, *[f"{value}件" for value in values], *([f"{sum(values)}件"] if with_total else [])]

    def advisor_cell(total: int, high: int) -> str:
        return f"{total}件 (H{high})" if compact else f"{total}件 (High {high})"

    summary_rows = [
        ["項目", *[env.label for env in envs], *(["合計"] if with_total else [])],
        ["Advisor 推奨", *[advisor_cell(total, high) for total, high in zip(totals, highs)], *([advisor_cell(sum(totals), sum(highs))] if with_total else [])],
        metric_row("更新管理", updates),
        metric_row("Encryption at host", encryption),
        metric_row("ゾーン不整合", disks),
        metric_row("明示的アウトバウンド", outbound),
    ]
    value_columns = count + (1 if with_total else 0)
    deck.table(slide, Inches(0.5), Inches(1.25), Inches(12.3), Inches(2.25), summary_rows, font_for(count, 11), column_widths(3.0, value_columns, 9.3, 2.2))
    deck.card(slide, Inches(0.5), Inches(4.0), Inches(3.9), Inches(2.3), "最優先: 更新と暗号化", [f"更新管理: {sum(updates)}件", f"Encryption at host: {sum(encryption)}件", "既存のパッチ・暗号化運用と対象VMを確認"], PALE_RED, RED)
    deck.card(slide, Inches(4.72), Inches(4.0), Inches(3.9), Inches(2.3), "可用性: ゾーン整合性", [f"VM/ディスクのゾーン不整合: {sum(disks)}件", "可用性要件と復旧手順を整理"], PALE_ORANGE, ORANGE)
    deck.card(slide, Inches(8.94), Inches(4.0), Inches(3.9), Inches(2.3), "コスト・運用", [f"低使用率VM: {sum(right_size)}件", f"明示的アウトバウンド: {sum(outbound)}件", "Portalで候補を精査し、対応計画を決定"], PALE_GREEN, GREEN)
    deck.footer(slide)
    deck.set_note(S.SUMMARY_NOTE)

    def cost_rows() -> list[list[str]]:
        rows = [["月", *[env.label for env in envs], *(["合計"] if with_total else [])]]
        for month in insights.months:
            values = [env.months_map[month] for env in envs]
            rows.append([month + ("※" if month == latest_month else ""), *[yen(value) for value in values], *([yen(sum(values))] if with_total else [])])
        return rows

    subtitle = f"比較対象: {previous_month} 確定値 / {data_as_of.isoformat()} 再取得。当月は月途中実績、推定は日割り参考値"
    cost_note = f"比較対象は{previous_month}の確定値で、{data_as_of.isoformat()}に当月値と同時に再取得しています。月途中の実績は前月確定値と直接比較せず、日割りランレートで比較しています。日数補正後に5%以内なら概ね横ばいとし、差異がある場合は月末に利用量、SKU、稼働時間と請求計上を切り分けます。"
    if count == 2:
        slide = deck.new_slide()
        deck.header(slide, S.COST_TREND_TITLE, subtitle)
        deck.table(slide, Inches(0.5), Inches(1.25), Inches(12.3), Inches(2.35), cost_rows(), 10, [Inches(1.6), Inches(2.4), Inches(2.4), Inches(2.4)])
        for left, env, fill in zip(LEFT_POSITIONS, envs, (PALE_BLUE, PALE_GREEN)):
            key = env.key
            deck.card(slide, left, Inches(4.05), Inches(5.95), Inches(2.0), f"{env.label}ランレート", [f"前月確定: {yen(insights.previous[key])}", f"月末単純推定: {yen(insights.projection[key])} ({percentage(insights.projection[key], insights.previous[key])})", insights.assessment[key]], fill)
        deck.text(slide, Inches(0.5), Inches(6.35), Inches(12.3), Inches(0.25), footnote, 9, False, GRAY)
        deck.footer(slide)
        deck.set_note(cost_note)
    else:
        rows = cost_rows()
        slide = deck.new_slide()
        deck.header(slide, S.COST_TREND_TITLE, subtitle)
        deck.table(slide, Inches(0.5), Inches(1.25), Inches(12.3), Inches(0.32 * len(rows)), rows, font_for(count, 10), column_widths(1.3, value_columns, 11.0, 2.4))
        deck.text(slide, Inches(0.5), Inches(1.25 + 0.32 * len(rows) + 0.2), Inches(12.3), Inches(0.25), footnote, 9, False, GRAY)
        deck.footer(slide)
        deck.set_note(cost_note)

        slide = deck.new_slide()
        deck.header(slide, "ランレート比較", subtitle)
        run_rate_rows = [["環境", "前月確定", "当月実績", "月末単純推定", "前月比", "判断"]]
        for env in envs:
            key = env.key
            run_rate_rows.append([env.label, yen(insights.previous[key]), yen(insights.latest[key]), yen(insights.projection[key]), percentage(insights.projection[key], insights.previous[key]), insights.assessment[key]])
        deck.table(slide, Inches(0.5), Inches(1.25), Inches(12.3), Inches(0.42 * len(run_rate_rows)), run_rate_rows, font_for(count, 10), [Inches(2.4), Inches(1.8), Inches(1.8), Inches(1.9), Inches(1.0), Inches(3.4)])
        deck.text(slide, Inches(0.5), Inches(1.25 + 0.42 * len(run_rate_rows) + 0.2), Inches(12.3), Inches(0.25), footnote, 9, False, GRAY)
        deck.footer(slide)
        deck.set_note(cost_note)

    env_pages = pages(envs)
    page_count = len(env_pages)
    trend_widths = [Inches(1.6), Inches(0.9), Inches(1.0), Inches(1.0), Inches(1.45)]
    single_trend_widths = [Inches(3.4), Inches(1.8), Inches(2.0), Inches(2.0), Inches(3.1)]
    for page_index, page in enumerate(env_pages):
        slide = deck.new_slide()
        deck.header(slide, page_title(f"{latest_month} の主なサービス", page_index, page_count), f"月途中実績を月末換算して {previous_month} 確定値と比較（上位6サービス）。▲増加 ▼減少 →横ばい（±{threshold:.0f}%以内）")
        for position, env in enumerate(page):
            left = Inches(0.5) if count == 1 else LEFT_POSITIONS[position]
            width = Inches(12.3) if count == 1 else Inches(5.95)
            service_rows = service_trend_table(insights.trend[env.key], f"{env.label}サービス", latest_month, previous_month, threshold, insights.fmt)
            service_table = deck.table(slide, left, Inches(1.3), width, Inches(2.9), service_rows, 9, single_trend_widths if count == 1 else trend_widths)
            for row_index in range(1, len(service_rows)):
                label = service_rows[row_index][4]
                trend_color = RED if label.startswith("▲") else GREEN if label.startswith("▼") else GRAY
                for paragraph in service_table.cell(row_index, 4).text_frame.paragraphs:
                    paragraph.font.bold = True
                    paragraph.font.color.rgb = trend_color
        deck.text(slide, Inches(0.5), Inches(4.4), Inches(12.3), Inches(0.22), f"※ 月末換算 = {latest_month} 実績 ÷ 経過日数（{data_as_of.day}日）× 月の日数（{insights.days_in_month}日）。確定請求額ではありません。", 9, False, GRAY)
        driver_text = " / ".join(
            f"{env.label}の差分上位: " + " / ".join(f"{item['service']}: {percentage(item['projected'], item['previous'])}" for item in insights.drivers[env.key][:2])
            for env in page
        )
        hypothesis_lines = [driver_text]
        use_notes = bool(change_notes) and page_index == 0
        if use_notes:
            hypothesis_lines += [f"・{item}" for item in change_notes["evidence"][:3]]
            hypothesis_lines.append("確認事項: " + " / ".join(change_notes["confirmations"]))
            hypothesis_lines.append(change_notes["caveat"])
            deck.card(slide, Inches(0.5), Inches(4.7), Inches(12.3), Inches(2.2), change_notes["title"], hypothesis_lines, PALE_ORANGE, ORANGE)
        else:
            hypothesis_lines.append(S.SERVICES_DEFAULT_HYPOTHESIS)
            deck.card(slide, Inches(0.5), Inches(4.8), Inches(12.3), Inches(1.5), "差分の確認仮説", hypothesis_lines, PALE_ORANGE, ORANGE)
        deck.footer(slide)
        deck.set_note(S.SERVICES_NOTE + (f" {change_notes['speakerNote']}" if use_notes and change_notes.get("speakerNote") else ""))

    def category_slides(title: str, subtitle: str, category: str, table_height: float, card_top: float, card_lines: list[str], fill, title_color, note: str) -> None:
        for page_index, page in enumerate(env_pages):
            slide = deck.new_slide()
            deck.header(slide, page_title(title, page_index, page_count), subtitle)
            for position, env in enumerate(page):
                left = Inches(0.5) if count == 1 else LEFT_POSITIONS[position]
                width = Inches(12.3) if count == 1 else Inches(5.95)
                widths = [Inches(8.4), Inches(2.0), Inches(1.9)] if count == 1 else [Inches(3.9), Inches(0.8), Inches(0.8)]
                deck.table(slide, left, Inches(1.25), width, Inches(table_height), group_rows(insights, env, category), 9, widths)
            if page_index == 0:
                deck.card(slide, Inches(0.5), Inches(card_top), Inches(12.3), Inches(1.55), "推奨アクション", card_lines, fill, title_color)
            deck.footer(slide)
            deck.set_note(note)

    cost_verified = all(advisor_category_validated(summary, "Cost") for summary in summaries)
    right_size_action = (
        (
            f"1. 低使用率VMを{count_phrase(insights, 'right_size', '、')}で棚卸しし、停止・サイズ変更候補を確定"
            + ("" if cost_verified else "（一部環境は Cost 収集未検証のため再収集後に確認）")
        )
        if sum(right_size)
        else (
            "1. 低使用率VMの推奨は0件。現時点では停止・サイズ変更候補なし"
            if cost_verified
            else "1. 低使用率VMは0件表示だが Cost 収集が未検証のため再収集後に確認"
        )
    )
    category_slides(S.COST_OPT_TITLE, S.COST_OPT_SUBTITLE, "Cost", 2.6, 4.3, [right_size_action, "2. 予約インスタンスは利用率・期間・台数をAzure Portalの最新推奨で精査", "3. 未接続ディスクは所有者・親リソース・タグ・削除ロック・復旧要件を確認して見直しを検討"], PALE_GREEN, GREEN, S.COST_OPT_NOTE)
    category_slides(S.SECURITY_TITLE, S.SECURITY_SUBTITLE, "Security", 2.65, 4.35, [f"1. 更新管理: {count_phrase(insights, 'updates', ' / ')}の対象VMと既存パッチ運用を確認", f"2. Encryption at host: {count_phrase(insights, 'encryption', ' / ')}を優先度順に是正", "3. Guest Configuration、診断ログ、ストレージアクセス制御を運用標準へ組み込む"], PALE_RED, RED, S.SECURITY_NOTE)
    category_slides(S.RELIABILITY_TITLE, S.RELIABILITY_SUBTITLE, "Reliability", 2.65, 4.35, [f"1. VM/ディスクのゾーン不整合: {count_phrase(insights, 'zones', ' / ')}を可用性要件に照らして確認", "2. ストレージのゾーン冗長化とSoft Deleteを、データ保護要件と復旧計画に合わせて評価", "3. VM Scale Sets FlexとAvailability Zonesは構成変更の影響を整理して計画的に検討"], PALE_ORANGE, ORANGE, S.RELIABILITY_NOTE)
    category_slides(S.OPEX_TITLE, S.OPEX_SUBTITLE, "OpEx", 2.65, 4.35, [f"1. VM Insights: {total_phrase(insights, 'vm_insights')}の可視化要件を確認", f"2. 明示的アウトバウンド: {count_phrase(insights, 'outbound', ' / ')}で出口設計を確認", "3. Trusted Launch、Firewallメトリクス、Connection Monitorを運用Runbookへ反映"], PALE_BLUE, BLUE, S.OPEX_NOTE)

    slide = deck.new_slide()
    deck.header(slide, S.ACTIONS_TITLE, S.ACTIONS_SUBTITLE)
    action_rows = [["優先", "アクション", "影響", "実行", f"対象 / 必要な意思決定（{insights.total_label}）"]]
    for action in insights.priority_actions:
        action_rows.append([action["priority"], action["action"], action["impact"], action["feasibility"], f"{action['scope']}\n{action['decision']}"])
    deck.table(slide, Inches(0.5), Inches(1.25), Inches(12.3), Inches(2.9), action_rows, 8, [Inches(0.8), Inches(2.95), Inches(0.8), Inches(0.9), Inches(6.85)])
    deck.card(slide, Inches(0.5), Inches(4.5), Inches(12.3), Inches(1.45), "判断基準と注意事項", ["優先順位は件数順ではなく、影響度と実行容易性、必要な意思決定で設定しています。", "コスト削減見込額はAzure Advisorの概算値です。推奨件数・対象リソースは日々変動するため、最新値はAzure Portalで確認します。", f"{latest_month} のコストは月途中の実績を含むため、確定請求額ではありません。"], PALE_GRAY, GRAY)
    deck.footer(slide)
    deck.set_note(S.ACTIONS_NOTE)

    for slide, note in zip(presentation.slides, deck.notes):
        set_notes_text(slide, note)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    presentation.save(str(output_path))
    return len(presentation.slides), list(deck.notes)
