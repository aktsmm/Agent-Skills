param(
    [Parameter(Mandatory)]
    [string]$PptxPath
)

$ErrorActionPreference = 'Stop'

if (-not (Test-Path -LiteralPath $PptxPath)) {
    exit 0
}

$resolvedPptx = (Resolve-Path -LiteralPath $PptxPath).Path
$targetName = [System.IO.Path]::GetFileName($resolvedPptx)
$application = $null

try {
    try {
        $application = [System.Runtime.InteropServices.Marshal]::GetActiveObject('PowerPoint.Application')
    }
    catch {
        Add-Type -AssemblyName Microsoft.VisualBasic -ErrorAction SilentlyContinue
        $application = [Microsoft.VisualBasic.Interaction]::GetObject($null, 'PowerPoint.Application')
    }

    for ($index = $application.Presentations.Count; $index -ge 1; $index--) {
        $presentation = $application.Presentations.Item($index)
        $fullName = [string]$presentation.FullName
        $isTarget = [string]::Equals($fullName, $resolvedPptx, [System.StringComparison]::OrdinalIgnoreCase) -or
            [string]::Equals([string]$presentation.Name, $targetName, [System.StringComparison]::OrdinalIgnoreCase)
        if ($isTarget) {
            if (-not [bool]$presentation.Saved) {
                throw "The report is open with unsaved changes: $targetName"
            }
            throw "The report is already open; close it manually before rebuilding: $targetName"
        }
    }
}
catch {
    if ($_.Exception.Message -like 'The report is open with unsaved changes:*' -or
        $_.Exception.Message -like 'The report is already open;*') {
        throw
    }
}
finally {
    if ($null -ne $application) {
        [void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($application)
    }
}