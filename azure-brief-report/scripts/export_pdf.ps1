param(
    [Parameter(Mandatory)]
    [string]$PptxPath,
    [Parameter(Mandatory)]
    [string]$PdfPath,
    [switch]$RequireUnencrypted
)

$ErrorActionPreference = 'Stop'

if (-not (Test-Path -LiteralPath $PptxPath)) {
    throw "PowerPoint file was not found: $PptxPath"
}

$resolvedPptx = (Resolve-Path -LiteralPath $PptxPath).Path
$resolvedPdf = [System.IO.Path]::GetFullPath($PdfPath)
$runtimeDirectory = Join-Path ([System.IO.Path]::GetTempPath()) 'azure-brief-export'
$runtimePptx = Join-Path $runtimeDirectory ("export-" + [guid]::NewGuid().ToString() + '.pptx')
$application = $null
$presentation = $null
$initialPresentationCount = 0

function Test-PdfEncryption {
    param([Parameter(Mandatory)][string]$Path)

    $contents = [System.Text.Encoding]::ASCII.GetString([System.IO.File]::ReadAllBytes($Path))
    return $contents.Contains('/Encrypt')
}

try {
    New-Item -ItemType Directory -Force -Path $runtimeDirectory | Out-Null
    $canonicalHash = (Get-FileHash -LiteralPath $resolvedPptx -Algorithm SHA256).Hash
    Copy-Item -LiteralPath $resolvedPptx -Destination $runtimePptx -Force
    if (Test-Path -LiteralPath $resolvedPdf) {
        Remove-Item -LiteralPath $resolvedPdf -Force
    }

    $application = [Activator]::CreateInstance([type]::GetTypeFromProgID('PowerPoint.Application'))
    $initialPresentationCount = $application.Presentations.Count
    $presentation = $application.Presentations.Open($runtimePptx, $true, $false, $false)
    $presentation.SaveAs($resolvedPdf, 32)

    if (-not (Test-Path -LiteralPath $resolvedPdf)) {
        throw "PDF was not created: $resolvedPdf"
    }
    if ((Get-Item -LiteralPath $resolvedPdf).Length -le 0) {
        throw "PDF has no content: $resolvedPdf"
    }
    if ((Get-FileHash -LiteralPath $resolvedPptx -Algorithm SHA256).Hash -ne $canonicalHash) {
        throw "Canonical PPTX changed during PDF export: $resolvedPptx"
    }

    $encrypted = Test-PdfEncryption -Path $resolvedPdf
    if ($encrypted -and $RequireUnencrypted) {
        throw "PDF is encrypted. Update the PowerPoint sensitivity label, then export again: $resolvedPdf"
    }

    [PSCustomObject]@{
        byteLength = (Get-Item -LiteralPath $resolvedPdf).Length
        encrypted = $encrypted
        canonicalPptxSha256 = $canonicalHash
        canonicalHashUnchanged = ((Get-FileHash -LiteralPath $resolvedPptx -Algorithm SHA256).Hash -eq $canonicalHash)
    } | ConvertTo-Json -Compress
}
finally {
    if ($null -ne $presentation) {
        try {
            $presentation.Close()
        }
        catch {
            # A sensitivity-label dialog can reject Close after a successful PDF export.
        }
    }
    if ($null -ne $application -and $initialPresentationCount -eq 0 -and $application.Presentations.Count -eq 0) {
        try {
            $application.Quit()
        }
        catch {
            # Cleanup must not replace a validated export result with a modal-dialog error.
        }
    }
    if (Test-Path -LiteralPath $runtimePptx) {
        Remove-Item -LiteralPath $runtimePptx -Force
    }
}