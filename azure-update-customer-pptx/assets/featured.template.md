# Featured Updates Selection (template)

Re-post up to `max` visible Weekly updates right after the cover as the "注目のアップデート" section. The presenter narrows the list on the day.
`finalize_deck.py` scores each candidate with the JSON block below. Change the criteria here, not in the script. Replace every sample value before a customer delivery.

## Eligibility

- Only visible Weekly slides (retirements and priority 1). Appendix and hidden slides are excluded.
- A Preview that is not available in Japan is excluded.
- Announcements that only add regions other than Japan are excluded (`excludeTitle`).
- A retirement qualifies only when it matches an in-use service in the customer profile and ends within one year of the meeting date.

## Scoring

| Criterion                                                         | Points                              |
| ----------------------------------------------------------------- | ----------------------------------- |
| Retirement of an in-use service ending within one year            | +4 (always ranked first)            |
| Usable in Japan now (Japan East/West, global, region-independent) | +2 (one region only: +1)            |
| GA                                                                | +2                                  |
| Preview usable in Japan                                           | +1                                  |
| Matches an in-use service in the profile                          | +2                                  |
| Matches a current technology trend (`trends`)                     | `trendPoints`                       |
| Announced on an official blog or event (`official`)               | +1                                  |
| Matches a focus topic in the profile                              | +2                                  |
| Works without action / changes a default (`noAction`)             | +1                                  |

- At most `perCategory` items per category. Ties: GA first, then newest posting date.
- The score breakdown is written into the speaker notes of each re-posted slide.
- Review `trends` once a year against public sources (analyst technology trends, national threat rankings) and record the source in this file.

## Profile sections (optional `--profile`)

`profile.usedHeading` lists in-use services as a table `| service | regex |`; `profile.focusHeading` lists focus topics as `- label（照合: regex）`. Both are `###` headings in the customer profile.

## Config

`sectionOrder` is `weekly-first` (default) or `points-first`. Region prefixes may be overridden with `japanFullPrefixes`, `japanHalfPrefixes`, `japanUnavailablePrefixes`.

```json
{
  "max": 10,
  "perCategory": 3,
  "trendPoints": 3,
  "sectionOrder": "weekly-first",
  "profile": { "usedHeading": "利用確定", "focusHeading": "注目している技術・領域" },
  "excludeTitle": "提供リージョン|リージョンを.*拡大|リージョンに.*追加|リージョンで提供",
  "trends": [
    { "name": "AI agents and agent governance", "re": "AI ?エージェント|Agent ID|\\bAI agents?\\b|\\bMCP\\b|Copilot" },
    { "name": "Vulnerability auto-remediation", "re": "脆弱性|仮想パッチ|Update Manager|Hotpatch|ホットパッチ" },
    { "name": "Ransomware resilience and immutable backup", "re": "ランサム|不変|immutab|Backup|バックアップ|Site Recovery" },
    { "name": "Zero trust identity and traffic control", "re": "Entra|条件付きアクセス|Conditional Access|mTLS|WAF|Firewall|Private Link" },
    { "name": "Observability", "re": "OpenTelemetry|OTel|Azure Monitor|可観測|トレース" }
  ],
  "official": "techcommunity\\.microsoft\\.com|azure\\.microsoft\\.com/[a-z-]+/blog|devblogs\\.microsoft\\.com|Ignite",
  "noAction": "既定で有効|既定で|自動で|設定不要|追加設定なし"
}
```
