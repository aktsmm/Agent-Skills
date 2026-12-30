# Operations

Use Windows, desktop Microsoft Japanese IME and PowerShell 7.2 or later. Run from a fresh process after updates. No GUI, Office or extra modules required. The CLI emits objects, and throws on failure. Do not log private values. Use absolute paths where possible.

## Commands

In the examples, set $cli to the absolute path of scripts/Invoke-ImeDictionary.ps1. $target is a trusted local absolute dictionary path. $out is a private existing directory outside the repo. Examples are synthetic.

```powershell
& $cli -Action Diagnose
& $cli Diagnose -Current
& $cli Diagnose -DictionaryPath $target
& $cli Search -DictionaryPath $target -Reading 'てすと'
& $cli Search -DictionaryPath $target -Word 'Test ' -Exact
& $cli List -DictionaryPath $target
& $cli Review -DictionaryPath $target
& $cli Backup -DictionaryPath $target
& $cli Export -DictionaryPath $target -OutputPath (Join-Path $out 'snapshot.json')
```

Use exactly one target per call except generic Diagnose. The same path with a different target mode requires a fresh plan. Search matches readings exactly and words by case-insensitive substring unless -Exact. Quote whitespace explicitly. Supported edits use 名詞 (100), 姓 (107) and 短縮よみ (913). A new entry has no comment. Replace keeps the comment and POS. Never guess a POS for an existing entry.

```powershell
$file = Join-Path $out 'preview.json'
$p = & $cli Add -DictionaryPath $target -Reading 'てすと' -Word 'Test ' -PartOfSpeech '短縮よみ' -OutputPath $file
$p.Steps
$p.PlanHash
```

Delete takes the same source fields. Replace also requires -NewWord and optionally -NewReading. For multiple requests use Plan -InputPath with a UTF-8 JSON array or CSV headed Action,Reading,Word,PartOfSpeech,NewWord,NewReading. JSON example:

```json
[
  {"Action":"Replace","Reading":"てすと","Word":"Test ","PartOfSpeech":"短縮よみ","NewWord":"Test A "},
  {"Action":"Add","Reading":"さもんぷる","Word":"Sample","PartOfSpeech":"名詞"}
]
```

IME TXT input accepts tab-separated reading, word and POS without comments, plus ! headers. It only adds. Use UTF-16LE with BOM or UTF-8. Export accepts .json (raw values including numeric POS, comment type and Base64 payload), .csv (display), or .txt (UTF-16LE with BOM). Snapshots are not change requests. Keep raw values for comparison. Do not use example paths to overwrite earlier runs.

Only after authorization, supply the SHA-256 from the actual preview. Never compute trust from a file received from elsewhere. An approved plan is bound to exact source state and target. No edits to plan bytes.

```powershell
$r = & $cli Apply -DictionaryPath $target -PlanPath $file -PlanHash $p.PlanHash -Apply
& $cli Verify -DictionaryPath $target -PlanPath $file -PlanHash $p.PlanHash
```

Use a trusted local -BackupRoot to override the default. A verified result means the complete user registration set matches, including raw comments. AlreadyApplied means the requested final state already exists. No change to ordering or learning data is promised.

## Validation

Run pwsh -NoProfile -File scripts/Test-ImeDictionary.ps1 -FixturePath <absolute-backup.dic> using a known-good local backup. The fixture is copied into a unique temporary directory. Select another fixture if the synthetic readings conflict. Never commit fixtures or runtime data.

Implementation uses MSIME.Japan.FEDict, IFEDictionary and byte-packed IMEWRD. The file path is ANSI. Stop if it cannot round-trip. Enumerate user records with GetWords / NextWords. Contracts from Microsoft Learn:
- [Open](https://learn.microsoft.com/ja-jp/windows/win32/api/msime/nf-msime-ifedictionary-open)
- [GetWords](https://learn.microsoft.com/ja-jp/windows/win32/api/msime/nf-msime-ifedictionary-getwords)
- [RegisterWord](https://learn.microsoft.com/ja-jp/windows/win32/api/msime/nf-msime-ifedictionary-registerword)
