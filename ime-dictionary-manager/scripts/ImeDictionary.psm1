#requires -Version 7.2
# Each operation starts in a fresh PowerShell process. Never load external code from a plan.
Set-StrictMode -Version Latest
$ErrorActionPreference='Stop'
if (!$IsWindows) {throw 'Microsoft IME requires Windows.'}
if (!('ImeManager.DictionaryApi' -as [type])) {Add-Type -Path (Join-Path $PSScriptRoot 'ImeDictionaryInterop.cs')}
$labels=@{'100'='名詞';'107'='姓';'913'='短縮よみ'}
$ordinal=[StringComparer]::Ordinal

function Get-Digest([string]$Value) {
    [Convert]::ToHexString([Security.Cryptography.SHA256]::HashData([Text.Encoding]::UTF8.GetBytes($Value)))
}
function Write-Fresh([string]$Path,[string]$Content) {
    $stream=[IO.File]::Open($Path,'CreateNew','Write','None')
    try {$bytes=[Text.UTF8Encoding]::new($false,$true).GetBytes($Content);$stream.Write($bytes,0,$bytes.Length)}
    finally {$stream.Dispose()}
}
function Resolve-ImeFile([string]$Path) {
    if (!$Path -or $Path -notmatch '^[a-z]:\\[^:]+\.dic$') {throw 'Specify a full local .dic path.'}
    $item=Get-Item -LiteralPath $Path -Force
    if ($item.PSIsContainer -or $item.LinkType -or $item.Attributes.HasFlag([IO.FileAttributes]::ReparsePoint)) {throw 'Expected an ordinary dictionary file.'}
    $item.FullName
}
function New-Record($Reading,$Text,$Pos,$Kind=0,$Comment='') {
    if ($Reading -isnot [string] -or $Text -isnot [string] -or
        [string]::IsNullOrWhiteSpace($Reading) -or [string]::IsNullOrEmpty($Text) -or
        $Reading -match '[\x00\r\n\t]' -or $Text -match '[\x00\r\n\t]') {throw 'Invalid word or reading.'}
    if ($Comment -isnot [string] -or [string]$Kind -notmatch '^[0123]$') {throw 'Invalid comment.'}
    $null=[Convert]::FromBase64String($Comment)
    if ([uint32]$Pos -eq 0) {throw 'Invalid POS.'}
    [pscustomobject][ordered]@{Reading=$Reading;Text=$Text;Pos=[uint32]$Pos;Kind=[int]$Kind;Comment=$Comment}
}
function Get-Identity($Row) {
    $Row.Reading+[char]0+$Row.Text+[char]0+$Row.Pos
}
function New-Index {
    [Collections.Generic.Dictionary[string,object]]::new($ordinal)
}
function Read-Index($Path) {
    [ImeManager.DictionaryApi]::Index($Path)
}
function Get-StateId($Index) {
    # Ignore display order, never case, width, whitespace, POS or raw comment bytes.
    [string[]]$keys=@($Index.Keys)
    [Array]::Sort($keys,$ordinal)
    $s=[Text.StringBuilder]::new()
    foreach($k in $keys) {
        $r=$Index[$k]
        $null=$s.Append($k).Append([char]0).Append($r.Kind).Append(':').Append($r.Comment).Append([char]0)
    }
    Get-Digest $s.ToString()
}
function Assert-State($Path,$Expected) {
    if ((Get-StateId (Read-Index $Path)) -cne $Expected) {throw 'Unexpected dictionary state. Stop and reconcile before retrying.'}
}
function Copy-Checked($Source,$Dest) {
    $hash=(Get-FileHash -LiteralPath $Source).Hash
    [IO.File]::Copy($Source,$Dest,$false)
    if ((Get-FileHash -LiteralPath $Dest).Hash -ne $hash -or (Get-FileHash -LiteralPath $Source).Hash -ne $hash) {throw 'Unstable copy.'}
    return $hash
}
function Get-ImeSnapshot($Path) {
    # Opening a .dic can change its timestamp. Enumerate a private disposable copy.
    $tmp=Join-Path ([IO.Path]::GetTempPath()) ('ime-'+[guid]::NewGuid()+'.dic')
    try {
        $null=Copy-Checked $Path $tmp
        Read-Index $tmp
    } finally {
        foreach($file in $tmp,($tmp+'_bak')) {if([IO.File]::Exists($file)){[IO.File]::Delete($file)}}
    }
}
function Get-RowView($Row) {
    $note=if($Row.Kind -eq 2){[Text.Encoding]::Unicode.GetString([Convert]::FromBase64String($Row.Comment)).TrimEnd([char]0)}
          elseif($Row.Kind){'[binary]'}else{''}
    [pscustomobject]@{Reading=$Row.Reading;Word=$Row.Text;PartOfSpeech=($labels[[string]$Row.Pos] ?? [string]$Row.Pos);Comment=$note}
}
function Get-PosNumber($Name) {
    foreach($key in $labels.Keys){if($labels[$key] -ceq $Name -or $key -ceq $Name){return [int]$key}}
    throw 'Use 名詞, 短縮よみ or 姓 for new entries.'
}
function New-Delta($Index,$Requests) {
    $add=[Collections.Generic.List[object]]::new()
    $remove=[Collections.Generic.List[object]]::new()
    $seen=[Collections.Generic.HashSet[string]]::new($ordinal)
    foreach($op in $Requests){
        $r=New-Record $op.Reading $op.Word (Get-PosNumber $op.PartOfSpeech)
        $k=Get-Identity $r
        if(!$seen.Add($k)){throw 'Overlapping operations.'}
        if($op.Action -ceq 'Add'){
            if($Index.ContainsKey($k)){throw 'Already present.'}
            $add.Add($r)
        } elseif($op.Action -cin 'Delete','Replace'){
            if(!$Index.ContainsKey($k)){throw 'No exact match.'}
            $old=$Index[$k]
            $remove.Add($old)
            if($op.Action -ceq 'Replace'){
                $y=if($op.PSObject.Properties['NewReading'] -and $op.NewReading){$op.NewReading}else{$old.Reading}
                $new=New-Record $y $op.NewWord $old.Pos $old.Kind $old.Comment
                $nk=Get-Identity $new
                if($Index.ContainsKey($nk) -or !$seen.Add($nk)){throw 'Destination exists. For a merge, review deletion of the obsolete entry only.'}
                $add.Add($new)
            }
        }else{throw 'Unknown change.'}
    }
    @($add | ForEach-Object {[pscustomobject]@{Action='Add';Row=$_}})
    @($remove | ForEach-Object {[pscustomobject]@{Action='Delete';Row=$_}})
}
function Update-Index($Index,$Step) {
    $x=$Step.Row
    $r=New-Record $x.Reading $x.Text $x.Pos $x.Kind $x.Comment
    $k=Get-Identity $r
    if($r.Kind -notin 0,2 -or ($r.Kind -eq 0 -and $r.Comment)){throw 'Unverified comment format.'}
    if($r.Kind -eq 2 -and ($r.Comment.Length -gt 8192 -or ![Text.Encoding]::Unicode.GetString([Convert]::FromBase64String($r.Comment)).EndsWith([string][char]0,[StringComparison]::Ordinal))){throw 'Unsupported comment encoding.'}
    if($Step.Action -ceq 'Add'){$Index.Add($k,$r)}
    elseif($Step.Action -ceq 'Delete' -and $Index.ContainsKey($k) -and $Index[$k].Kind -eq $r.Kind -and $ordinal.Equals($Index[$k].Comment,$r.Comment)){$null=$Index.Remove($k)}
    else{throw 'Invalid or stale operation.'}
}
function Invoke-Steps($Path,$Steps,$Start,$End) {
    $current=Read-Index $Path
    if((Get-StateId $current) -cne $Start){throw 'Stale baseline.'}
    $done=0
    foreach($step in $Steps) {
        $r=$step.Row
        $prior=Get-StateId $current
        Update-Index $current $step
        Assert-State $Path $prior
        [ImeManager.DictionaryApi]::Change($Path,($step.Action -ceq 'Add'),$r.Reading,$r.Text,$r.Pos,$r.Kind,$r.Comment)
        Assert-State $Path (Get-StateId $current)
        $done++
    }
    Assert-State $Path $End
    if($done -ne $Steps.Count){throw 'Step count mismatch.'}
}
function Test-Changes($Path,$Plan) {
    $tmp=Join-Path ([IO.Path]::GetTempPath()) ('ime-'+[guid]::NewGuid()+'.dic')
    try {
        $null=Copy-Checked $Path $tmp
        Invoke-Steps $tmp $Plan.Steps $Plan.Before $Plan.After
    }finally{
        foreach($file in $tmp,($tmp+'_bak')){if([IO.File]::Exists($file)){[IO.File]::Delete($file)}}
    }
}
function Save-Backup($Path,$Folder,$Expected) {
    if(!$Folder){$Folder=Join-Path ([Environment]::GetFolderPath('LocalApplicationData')) 'ImeDictionaryManager/Backups'}
    if($Folder -notmatch '^[a-z]:\\[^:]+$'){throw 'Use an absolute local backup folder.'}
    $dest=Join-Path $Folder ((Get-Date -Format 'yyyyMMdd-HHmmss')+'-'+[guid]::NewGuid())
    $null=[IO.Directory]::CreateDirectory($dest)
    $copy=Join-Path $dest 'before.dic'
    $sha=Copy-Checked $Path $copy
    if((Get-StateId (Get-ImeSnapshot $copy)) -cne $Expected){throw 'Backup content mismatch.'}
    Write-Fresh (Join-Path $dest 'sha256.txt') $sha
    $dest
}
function Read-Plan($PlanPath,$PlanHash,$Target) {
    if(!$PlanPath -or $PlanHash -notmatch '^[A-Fa-f0-9]{64}$'){throw 'Specify reviewed plan path and SHA-256.'}
    $payload=[IO.File]::ReadAllBytes($PlanPath)
    if([Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($payload)) -ne $PlanHash){throw 'Plan hash differs.'}
    $plan=[Text.UTF8Encoding]::new($false,$true).GetString($payload) | ConvertFrom-Json -Depth 8
    if($plan.Version -ne 1 -or $plan.Target -cne $Target -or $plan.Steps -isnot [array] -or !$plan.Steps.Count){throw 'Wrong target or plan format.'}
    $plan
}
function New-Recovery($Index,$Original) {
    # Undo only touched keys, preserving edits made to unrelated entries since then.
    $restore=@();$delete=@()
    foreach($step in $Original.Steps) {
        $r=$step.Row
        $key=Get-Identity $r
        if($Index.ContainsKey($key)){
            if($Index[$key].Kind -ne $r.Kind -or !$ordinal.Equals($Index[$key].Comment,$r.Comment)){throw 'Comment conflict.'}
            if($step.Action -ceq 'Add'){$delete+=[pscustomobject]@{Action='Delete';Row=$r}}
        }elseif($step.Action -ceq 'Delete'){$restore+=[pscustomobject]@{Action='Add';Row=$r}}
    }
    $restore+$delete
}
function Get-Review($Index) {
    $maps=@{}
    foreach($name in 'SameReading','SameWord','Variant'){$maps[$name]=New-Index}
    foreach($r in $Index.Values) {
        foreach($name in $maps.Keys){
            $key=switch($name){SameReading{$r.Reading} SameWord{$r.Text} Variant{($r.Text.Normalize('FormKC').Trim() -replace '\s+',' ').ToUpperInvariant()}}
            $map=$maps[$name]
            if(!$map.ContainsKey($key)){$map.Add($key,[Collections.Generic.List[object]]::new())}
            $map[$key].Add($r)
        }
    }
    foreach($r in $Index.Values) {
        $flags=@()
        if($r.Text.Trim().Length -ne $r.Text.Length){$flags+='EdgeSpace'}
        if($r.Text -match ' {2,}'){$flags+='RepeatedSpace'}
        if($r.Text -match '^\s*#'){$flags+='Tag'}
        if($maps.SameReading[$r.Reading].Count -gt 1){$flags+='SameReading'}
        if($maps.SameWord[$r.Text].Count -gt 1){$flags+='SameWord'}
        $norm=($r.Text.Normalize('FormKC').Trim() -replace '\s+',' ').ToUpperInvariant()
        if($maps.Variant[$norm].Count -gt $maps.SameWord[$r.Text].Count){$flags+='Variant'}
        if($flags.Count){
            $item=Get-RowView $r
            $item | Add-Member NoteProperty Flags ($flags -join ',') -PassThru
        }
    }
}
