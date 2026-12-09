param(
    [string]$OutputDirectory = (Join-Path $PSScriptRoot "..\dist"),
    [switch]$Replace
)

$ErrorActionPreference = "Stop"

$Version = (Get-Content -LiteralPath (Join-Path $PSScriptRoot "..\VERSION") -Raw).Trim()
if ($Version -notmatch '^\d+\.\d+\.\d+$') {
    throw "Invalid package version: $Version"
}

$Payload = Join-Path $PSScriptRoot "payload"
$Files = @(
    "app_text01.dx11.mvgl",
    "patch_text01.dx11.mvgl",
    "addcont_01_text01.dx11.mvgl",
    "addcont_02_text01.dx11.mvgl",
    "addcont_03_text01.dx11.mvgl",
    "addcont_05_text01.dx11.mvgl",
    "addcont_07_text01.dx11.mvgl",
    "addcont_12_text01.dx11.mvgl",
    "addcont_17_text01.dx11.mvgl"
)

foreach ($File in $Files) {
    if (-not (Test-Path -LiteralPath (Join-Path $Payload $File) -PathType Leaf)) {
        throw "Translation archive is missing: $File"
    }
}

Add-Type -AssemblyName System.IO.Compression.FileSystem
$Directory = New-Item -ItemType Directory -Force -Path $OutputDirectory
$ArchivePath = Join-Path $Directory.FullName "DSTS_RU_Manual_v$Version.zip"
if ((Test-Path -LiteralPath $ArchivePath) -and -not $Replace) {
    throw "Package already exists: $ArchivePath"
}

$TemporaryPath = Join-Path $Directory.FullName ([Guid]::NewGuid().ToString("N") + ".tmp")
$OutputStream = [IO.File]::Open($TemporaryPath, [IO.FileMode]::CreateNew, [IO.FileAccess]::Write)
try {
    $Archive = [IO.Compression.ZipArchive]::new(
        $OutputStream, [IO.Compression.ZipArchiveMode]::Create, $true
    )
    try {
        foreach ($File in $Files) {
            [IO.Compression.ZipFileExtensions]::CreateEntryFromFile(
                $Archive,
                (Join-Path $Payload $File),
                "payload/$File",
                [IO.Compression.CompressionLevel]::Optimal
            ) | Out-Null
        }
    } finally {
        $Archive.Dispose()
    }
    $OutputStream.Dispose()
    if ($Replace -and (Test-Path -LiteralPath $ArchivePath -PathType Leaf)) {
        [IO.File]::Replace($TemporaryPath, $ArchivePath, $null)
    } else {
        [IO.File]::Move($TemporaryPath, $ArchivePath)
    }
} finally {
    $OutputStream.Dispose()
    if (Test-Path -LiteralPath $TemporaryPath) {
        Remove-Item -LiteralPath $TemporaryPath
    }
}

Get-FileHash -LiteralPath $ArchivePath -Algorithm SHA256
