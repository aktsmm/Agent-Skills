#requires -Version 7.2
[CmdletBinding()]
param(
    [Parameter(Mandatory)][ValidateSet('Diagnose','List','Search','Review','Export','Backup','Add','Delete','Replace','Plan','Apply','Verify','Restore')][string]$Action,
    [string]$DictionaryPath,[switch]$Current,
    [string]$Reading,[string]$Word,[string]$NewWord,[string]$NewReading,
    [string]$PartOfSpeech,[string]$InputPath,[string]$OutputPath,
    [string]$PlanPath,[string]$PlanHash,[string]$BackupRoot,
    [switch]$Apply,[switch]$Exact
)
Set-StrictMode -Version Latest
$ErrorActionPreference='Stop'
# Validate the request before touching COM or dictionary files.
if($Apply -and $Action -ne 'Apply'){throw 'Only Apply accepts -Apply.'}
if($Action -eq 'Apply' -and !$Apply){throw 'Use the explicit -Apply switch.'}
if($Current -and $DictionaryPath){throw 'Select one dictionary.'}
if($Action -ne 'Diagnose' -and !$Current -and !$DictionaryPath){throw 'Specify -DictionaryPath or -Current.'}
if($Action -in 'Add','Delete','Replace' -and (!$Reading -or !$Word -or !$PartOfSpeech -or ($Action -eq 'Replace' -and !$NewWord))){throw 'Specify reading, word, POS and replacement when applicable.'}
if($Action -eq 'Search' -and !$Reading -and !$Word){throw 'A search term is required.'}
if($Action -eq 'Plan' -and !$InputPath){throw 'Specify -InputPath.'}
if($Action -in 'Verify','Restore','Apply' -and (!$PlanPath -or !$PlanHash)){throw 'Missing plan or hash.'}
if($Action -eq 'Export' -and !$OutputPath){throw 'Output required.'}
if($OutputPath -and (Test-Path -LiteralPath $OutputPath)){throw 'Refusing to overwrite output.'}
Import-Module (Join-Path $PSScriptRoot 'ImeDictionary.psm1') -DisableNameChecking
if($Action -eq 'Diagnose' -and !$Current -and !$DictionaryPath){
    [pscustomobject]@{Available=$null -ne [type]::GetTypeFromProgID('MSIME.Japan.FEDict');PowerShell=$PSVersionTable.PSVersion.ToString();Bits=[IntPtr]::Size*8}
    return
}
$requests=@()
if($Action -in 'Add','Replace','Delete'){
    $requests=@([pscustomobject]@{Action=$Action;Reading=$Reading;Word=$Word;PartOfSpeech=$PartOfSpeech;NewWord=$NewWord;NewReading=$NewReading})
}
if($Action -eq 'Plan'){
    $requestFile=(Resolve-Path -LiteralPath $InputPath).ProviderPath
    $requests=@(switch([IO.Path]::GetExtension($requestFile)){
        '.json' {Get-Content -LiteralPath $requestFile -Raw -Encoding utf8 | ConvertFrom-Json -Depth 6}
        '.csv' {Import-Csv -LiteralPath $requestFile -Encoding utf8}
        '.txt' {
            foreach($line in [IO.File]::ReadAllLines($requestFile)){
                if(!$line -or $line.StartsWith('!')){continue}
                $f=$line.Split([char]9)
                if($f.Count -notin 3,4 -or ($f.Count -eq 4 -and $f[3])){throw 'TXT imports require three fields and no comment.'}
                [pscustomobject]@{Action='Add';Reading=$f[0];Word=$f[1];PartOfSpeech=$f[2]}
            }
        }
        default {throw 'Expected JSON, CSV or IME TXT.'}
    })
    if(!$requests.Count){throw 'Empty input.'}
}
foreach($op in $requests){
    if($op.Action -cnotin 'Add','Delete','Replace'){throw 'Invalid action.'}
    $null=New-Record $op.Reading $op.Word (Get-PosNumber $op.PartOfSpeech)
    if($op.Action -ceq 'Replace' -and !$op.NewWord){throw 'Missing NewWord.'}
}
if($OutputPath){$OutputPath=$ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($OutputPath)}
if($PlanPath){$PlanPath=(Resolve-Path -LiteralPath $PlanPath).ProviderPath}
if($Current){$DictionaryPath=[ImeManager.DictionaryApi]::Current()}
$path=Resolve-ImeFile $DictionaryPath
# Serialize our calls. Other applications may still edit the file, so compare content too.
$target=Get-Digest ($path.ToUpperInvariant()+'|'+[bool]$Current)
$lock=[Threading.Mutex]::new($false,('Local\ImeManager-'+(Get-Digest $path.ToUpperInvariant())))
$held=$false
try{
    $held=$lock.WaitOne(0)
    if(!$held){throw 'Dictionary busy.'}
    if($Action -in 'Apply','Verify','Restore'){$plan=Read-Plan $PlanPath $PlanHash $target}
    $index=Get-ImeSnapshot $path
    $baseline=Get-StateId $index
    switch($Action){
        Diagnose {[pscustomobject]@{Path=$path;Count=$index.Count;State=$baseline};return}
        List {foreach($r in $index.Values){Get-RowView $r};return}
        Search {
            foreach($r in $index.Values){
                if($Reading -and !$r.Reading.Equals($Reading,[StringComparison]::Ordinal)){continue}
                if($Word -and $(if($Exact){!$r.Text.Equals($Word,[StringComparison]::Ordinal)}else{!$r.Text.Contains($Word,[StringComparison]::OrdinalIgnoreCase)})){continue}
                Get-RowView $r
            }
            return
        }
        Review {Get-Review $index;return}
        Export {
            $views=@(foreach($row in $index.Values){Get-RowView $row})
            $data=switch([IO.Path]::GetExtension($OutputPath)){
                '.json' {ConvertTo-Json -InputObject @($index.Values) -Depth 5}
                '.csv' {
                    $safe=foreach($v in $views){
                        foreach($p in $v.PSObject.Properties){if($p.Value -match '^\s*[=+@-]'){$p.Value="'"+$p.Value}}
                        $v
                    }
                    [char]0xfeff + (($safe|ConvertTo-Csv -NoTypeInformation) -join [Environment]::NewLine)
                }
                '.txt' {
                    $lines=foreach($v in $views){
                        if($v.Comment -match '[\t\r\n]' -or $v.Comment -eq '[binary]' -or $v.PartOfSpeech -match '^\d+$'){throw 'Use JSON for this data.'}
                        @($v.Reading,$v.Word,$v.PartOfSpeech,$v.Comment) -join [char]9
                    }
                    [char]0xfeff + ($lines -join [Environment]::NewLine)
                }
                default {throw 'Unsupported format.'}
            }
            if([IO.Path]::GetExtension($OutputPath) -eq '.txt'){
                $bytes=[Text.Encoding]::Unicode.GetBytes($data)
                $stream=[IO.File]::Open($OutputPath,'CreateNew','Write','None')
                try{$stream.Write($bytes,0,$bytes.Length)}finally{$stream.Dispose()}
            }else{Write-Fresh $OutputPath $data}
            return
        }
        Backup {Save-Backup $path $BackupRoot $baseline;return}
        Verify {
            if($baseline -cne $plan.After){throw 'Plan result mismatch.'}
            [pscustomobject]@{Status='Verified';Count=$index.Count};return
        }
        Apply {
            if($baseline -ceq $plan.After){[pscustomobject]@{Status='AlreadyApplied';Count=$index.Count};return}
            if($baseline -cne $plan.Before){throw 'Stale plan. Generate a fresh preview.'}
            foreach($step in $plan.Steps){Update-Index $index $step}
            if((Get-StateId $index) -cne $plan.After){throw 'Inconsistent plan.'}
            Test-Changes $path $plan
            $folder=Save-Backup $path $BackupRoot $baseline
            $saved=Join-Path $folder 'plan.json'
            [IO.File]::Copy($PlanPath,$saved,$false)
            if((Get-FileHash -LiteralPath $saved).Hash -ne $PlanHash){throw 'Plan changed.'}
            if($Current -and (Resolve-ImeFile ([ImeManager.DictionaryApi]::Current())) -cne $path){throw 'Current IME changed.'}
            try{
                Invoke-Steps $path $plan.Steps $baseline $plan.After
                if((Get-StateId (Get-ImeSnapshot $path)) -cne $plan.After){throw 'Reopen failed.'}
            }catch{throw "Stop. Reconcile with $folder before retrying. $($_.Exception.Message)"}
            [pscustomobject]@{Status='Verified';Count=$index.Count;Backup=$folder;PlanHash=$PlanHash}
            return
        }
        Restore {
            $folder=Split-Path -LiteralPath $PlanPath
            $copy=Join-Path $folder 'before.dic'
            if((Get-FileHash -LiteralPath $copy).Hash -cne [IO.File]::ReadAllText((Join-Path $folder 'sha256.txt'))){throw 'Backup hash mismatch.'}
            $original=Get-ImeSnapshot $copy
            if((Get-StateId $original) -cne $plan.Before){throw 'Wrong backup.'}
            foreach($step in $plan.Steps){Update-Index $original $step}
            if((Get-StateId $original) -cne $plan.After){throw 'Invalid backup plan.'}
            $steps=@(New-Recovery $index $plan)
        }
        default {$steps=@(New-Delta $index $requests)}
    }
    if(!$steps.Count){[pscustomobject]@{Status='NoChange'};return}
    foreach($step in $steps){Update-Index $index $step}
    $preview=[ordered]@{Version=1;Target=$target;Before=$baseline;After=(Get-StateId $index);Steps=$steps}
    if($OutputPath){
        if([IO.Path]::GetExtension($OutputPath) -ne '.json'){throw 'Output plan must be JSON.'}
        Write-Fresh $OutputPath (ConvertTo-Json -InputObject $preview -Depth 8)
    }
    [pscustomobject]@{Status='Preview';CountAfter=$index.Count;Steps=$steps;PlanHash=$(if($OutputPath){(Get-FileHash -LiteralPath $OutputPath).Hash})}
}finally{
    if($held){$lock.ReleaseMutex()}
    $lock.Dispose()
}
