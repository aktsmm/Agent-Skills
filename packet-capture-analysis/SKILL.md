---
name: packet-capture-analysis
description: "Use when analyzing pcap or pcapng files, triaging network captures, labeling IPs with evidence, generating PNG charts, or writing packet analysis reports. Keywords: pcap, pcapng, tshark, Wireshark, scapy, DNS, TLS SNI, RDAP, graph, matplotlib, gnuplot, packet capture."
argument-hint: "対象の pcap/pcapng ファイル、調査目的、欲しい出力形式"
user-invocable: true
license: CC BY-NC-SA 4.0
metadata:
  author: yamapan (https://github.com/aktsmm)
---

# Packet Capture Analysis

pcap / pcapng を読んで、全体像の把握、IP の意味付け、PNG 可視化、Markdown レポート化まで進めるための skill。

## When To Use

- `pcap` / `pcapng` の全体像把握、主要通信先・会話の特定、DNS / HTTP Host / TLS SNI / RDAP による IP の根拠付きラベル付け、PNG グラフ・Markdown レポート化。
- 暗号化通信が多く、本文ではなく行動特性から説明したいとき。

## Core Principles

- **まずキャプチャ品質を見る**。snaplen、時系列、件数、期間に問題があれば結論の強さを下げる（「傾向把握寄り」に落とす）。
- **最初の 3 手は固定**。`Protocol Hierarchy` → `Endpoints` → `Conversations`。
- **IP は生のまま並べない**。`HTTP Host -> DNS 応答 -> TLS SNI / gQUIC SNI -> RDAP -> reverse DNS` の順で意味付けし、`hostname` と `organization` など別種の根拠は混ぜない。所有者情報をサービス名と同一視しない。
- 上位 N 件から順にラベル付けし、全件一括の外部照会はしない。根拠が弱いものは `Unknown` のまま残す。
- **Expert Information は入口であって結論ではない**。前後の会話量、方向、再送、再組立てを見直す。
- **暗号化通信は行動特性（相手先、方向、量、時間帯、継続時間）で説明する**。
- **一次集計は CLI（`capinfos` / `tshark`）、派生集計・PNG・レポートは Python（`scapy` / `matplotlib`）**。大きいキャプチャを最初から Python で全件読込しない。

## Default Workflow

1. 調査目的を固定する。
2. キャプチャ品質（期間、件数、平均レート、時系列、snaplen、`pcapng` の名前解決情報）を確認する。
3. 全体像（支配的プロトコル、主要通信先、主要会話）を作る。
4. 主要通信先を意味付けする。
5. 行動特性と異常候補を `確認できたこと / 要再確認 / 未解決` で整理する（HTTP が見えるなら path / host / 方向 / 応答量）。
6. 可視化とレポート化: グラフに対象期間、集計単位、フィルタ条件、top N 基準を書く。レポートは 要約 → 主要表/グラフ → 所見 → 未解決点 の順。

## Minimum Outputs

- 短い要約、上位通信先表、上位会話表、根拠付き IP ラベル
- 少なくとも 2 枚の PNG（時間推移系 1 枚、ランキング系 1 枚）
- `確認できたこと / 要再確認 / 未解決` の整理

## Completion Checks

- キャプチャ品質確認が済んでいる
- 主要プロトコル、主要通信先、主要会話を説明できる
- 上位 IP または上位会話に根拠付きラベルがある
- 時間推移 PNG とランキング PNG が各 1 枚以上ある
- 異常候補が整理され、レポートにグラフ条件とラベル付け方針が書かれている
- 暗号化通信でも行動特性ベースの説明ができている

## References

- Wireshark `tshark` manual: https://www.wireshark.org/docs/man-pages/tshark.html
- Wireshark `capinfos` manual: https://www.wireshark.org/docs/man-pages/capinfos.html
- Wireshark User's Guide (Conversations / Endpoints / Protocol Hierarchy / Expert Information): https://www.wireshark.org/docs/wsug_html_chunked/
- RFC 7482: RDAP Query Format: https://datatracker.ietf.org/doc/html/rfc7482
