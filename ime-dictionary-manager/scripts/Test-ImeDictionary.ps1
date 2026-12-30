#requires -Version 7.2
[CmdletBinding()]
param([Parameter(Mandatory)][string]$FixturePath)
# Use a user's verified backup as a seed. The test changes only a new local clone.
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
$cli=Join-Path $PSScriptRoot 'Invoke-ImeDictionary.ps1'
$seed=(Get-Item -LiteralPath $FixturePath).FullName
$sha=(Get-FileHash -LiteralPath $seed).Hash
$root=Join-Path ([IO.Path]::GetTempPath()) ('ime-test-'+[guid]::NewGuid())
$null=[IO.Directory]::CreateDirectory($root)
$copy=Join-Path $root 'test.dic'
[IO.File]::Copy($seed,$copy,$false)
function Confirm-Test($ok,$context){if(!$ok){throw "Test failed: $context"}}
function Expect-Failure([scriptblock]$Call,[string]$Pattern){
    try {& $Call | Out-Null} catch {if($_.Exception.Message -like $Pattern){return};throw}
    throw "Expected failure: $Pattern"
}
function Invoke-TestPlan($Path,$Hash){
    & $cli Apply -DictionaryPath $copy -PlanPath $Path -PlanHash $Hash -Apply -BackupRoot $root
}
try {
    $start=& $cli Diagnose -DictionaryPath $copy
    $pos='短縮よみ'
    $reading='てすとたんしゅくよみ'
    $w=' Test Word '
    $w2=' Test  Word '+[char]::ConvertFromUtf32(0x1F680)
    $plan=Join-Path $root 'change.json'
    $inputFile=Join-Path $root 'requests.json'
    $rollback=Join-Path $root 'rollback.json'
    $extra=Join-Path $root 'extra.json'
    $argsList=@(
        @{Action='Add';Reading=$reading;Word=$w;PartOfSpeech=$pos}
        @{Action='Add';Reading=$reading;Word=$w2;PartOfSpeech=$pos}
    )
    ConvertTo-Json -InputObject $argsList | Set-Content -LiteralPath $inputFile -Encoding utf8
    $p=& $cli Plan -DictionaryPath $copy -InputPath $inputFile -OutputPath $plan
    Confirm-Test ($p.CountAfter -eq ($start.Count+2)) 'batch size'
    Expect-Failure {& $cli Apply -DictionaryPath $copy -PlanPath $plan -PlanHash $p.PlanHash} '*explicit*'
    Expect-Failure {Invoke-TestPlan $plan ('0'*64)} '*hash differs*'
    Confirm-Test ((Get-FileHash $copy).Hash -eq $sha) 'preview or rejection wrote data'
    $r=Invoke-TestPlan $plan $p.PlanHash
    Confirm-Test ($r.Status -eq 'Verified') 'batch apply'
    Confirm-Test ((Invoke-TestPlan $plan $p.PlanHash).Status -eq 'AlreadyApplied') 'idempotence'
    $found=@(& $cli Search -Reading $reading -DictionaryPath $copy)
    Confirm-Test ($found.Count -eq 2 -and $found.Word -ccontains $w2) 'multiple candidates'
    Expect-Failure {& $cli Add -DictionaryPath $copy -Reading $reading -Word $w -PartOfSpeech $pos} '*already present*'
    Expect-Failure {& $cli Delete -DictionaryPath $copy -Reading $reading -Word $w.Trim() -PartOfSpeech $pos} '*exact match*'
    $n=& $cli Add -DictionaryPath $copy -Reading 'てすとあとから' -Word 'Later' -PartOfSpeech 名詞 -OutputPath $extra
    $null=Invoke-TestPlan $extra $n.PlanHash
    Expect-Failure {Invoke-TestPlan $plan $p.PlanHash} '*Stale plan*'
    $undo=& $cli Restore -DictionaryPath $copy -PlanPath (Join-Path $r.Backup 'plan.json') -PlanHash $p.PlanHash -OutputPath $rollback
    $null=Invoke-TestPlan $rollback $undo.PlanHash
    $v=& $cli Verify -DictionaryPath $copy -PlanPath $rollback -PlanHash $undo.PlanHash
    Confirm-Test ($v.Count -eq ($start.Count+1)) 'recovery count'
    Confirm-Test ((& $cli Search -DictionaryPath $copy -Reading 'てすとあとから').Word -ceq 'Later') 'later edit lost'
    $items=[ImeManager.DictionaryApi]::Read($copy,4096)
    Confirm-Test ($items.Length -eq $v.Count) 'pagination'
    Confirm-Test ((Get-FileHash -LiteralPath $seed).Hash -eq $sha) 'seed changed'
    [pscustomobject]@{Status='Passed';Initial=$start.Count;Recovered=$v.Count;PreservedLaterEdit=$true}
} finally {
    if((Split-Path $root -Leaf) -match '^ime-test-[a-f0-9-]{36}$' -and
        [IO.Path]::GetFullPath((Split-Path $root -Parent)).TrimEnd('\') -eq [IO.Path]::GetTempPath().TrimEnd('\')){
        Remove-Item -LiteralPath $root -Force -Recurse
    }
}
