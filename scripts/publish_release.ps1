param(
    [string]$Version = (Get-Content -LiteralPath (Join-Path $PSScriptRoot "..\VERSION") -Raw).Trim(),
    [string]$NotesFile = "",
    [switch]$WithInstaller,
    [switch]$CheckLocal,
    [switch]$Prerelease,
    [switch]$ValidateOnly
)

$ErrorActionPreference = "Stop"

$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$Version = $Version.Trim().TrimStart('v', 'V')
if ($Version -notmatch '^\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?$') {
    throw "Invalid release version: $Version"
}

$Tag = "v$Version"
$Title = "DSTS RU $Tag"
if ([string]::IsNullOrWhiteSpace($NotesFile)) {
    $NotesFile = Join-Path $RepoRoot "docs\RELEASE_NOTES_v$Version.md"
}
$NotesFile = [System.IO.Path]::GetFullPath($NotesFile)

$Manual = Join-Path $RepoRoot "dist\DSTS_RU_Manual_v$Version.zip"
$Assets = @($Manual)
if ($WithInstaller) {
    $Installer = Join-Path $RepoRoot "dist\DSTS_RU_Installer_v$Version.exe"
    $Assets += $Installer
}

if (-not (Test-Path -LiteralPath $NotesFile -PathType Leaf)) {
    throw "Release notes were not found: $NotesFile"
}
$Checksums = Get-Content -LiteralPath (Join-Path $RepoRoot "CHECKSUMS.sha256")
$Notes = Get-Content -LiteralPath $NotesFile -Raw -Encoding UTF8
foreach ($Asset in $Assets) {
    if (-not (Test-Path -LiteralPath $Asset -PathType Leaf)) {
        throw "Release asset was not found: $Asset"
    }
    $Digest = (Get-FileHash -LiteralPath $Asset -Algorithm SHA256).Hash
    if ("$Digest  dist/$(Split-Path -Leaf $Asset)" -notin $Checksums) {
        throw "Release checksum mismatch: $Asset"
    }
    if ($Asset -eq $Manual -and $Notes -match '(?i)\b[0-9a-f]{64}\b' -and $Notes -notmatch $Digest) {
        throw "Update the manual ZIP checksum in the release notes."
    }
}
& (Join-Path $RepoRoot "installer\verify_manual_package.ps1") -ArchivePath $Manual
if ($WithInstaller) {
    if ((Get-Item -LiteralPath $Installer).VersionInfo.FileVersion -ne "$Version.0") {
        throw "Wrong installer version."
    }
    $Signature = Get-AuthenticodeSignature -LiteralPath $Installer
    if ($Signature.Status -ne "Valid") {
        Write-Warning "Installer signature status: $($Signature.Status). Default publication includes only the manual ZIP."
    }
}
if ($CheckLocal) {
    Write-Host "Local files verified for $Title"
    $Assets | ForEach-Object { Write-Host (Split-Path -Leaf $_) }
    return
}

& gh auth status | Out-Null
if ($LASTEXITCODE -ne 0) {
    throw "GitHub CLI is not authenticated."
}

& git rev-parse --verify --quiet "refs/tags/$Tag" | Out-Null
if ($LASTEXITCODE -ne 0) {
    throw "Create and push tag $Tag before publishing the release."
}

$PreviousErrorActionPreference = $ErrorActionPreference
$ErrorActionPreference = "SilentlyContinue"
$ExistingJson = & gh release view $Tag --json tagName,name,isDraft,isPrerelease 2>$null
$ReleaseViewExitCode = $LASTEXITCODE
$ErrorActionPreference = $PreviousErrorActionPreference
$ReleaseExists = $ReleaseViewExitCode -eq 0
if ($ReleaseExists -and $ValidateOnly) {
    $Existing = $ExistingJson | ConvertFrom-Json
    if ($Existing.tagName -ne $Tag -or $Existing.name -ne $Title -or $Existing.isDraft) {
        throw "Existing release metadata does not match the required format."
    }
    Write-Host "Validated existing release $Title and $($Assets.Count) local assets."
    return
}
if ($ReleaseExists) {
    throw "GitHub Release $Tag already exists."
}

if ($ValidateOnly) {
    Write-Host "Validated unpublished release $Title and $($Assets.Count) local assets."
    return
}

$Arguments = @("release", "create", $Tag)
$Arguments += $Assets
$Arguments += @("--verify-tag", "--title", $Title, "--notes-file", $NotesFile)
if ($Prerelease) {
    $Arguments += "--prerelease"
}

& gh @Arguments
if ($LASTEXITCODE -ne 0) {
    throw "Failed to publish GitHub Release $Tag."
}

$Published = & gh release view $Tag --json tagName,name,isDraft,isPrerelease | ConvertFrom-Json
if ($Published.tagName -ne $Tag -or $Published.name -ne $Title -or $Published.isDraft) {
    throw "Published release metadata does not match the required format."
}

Write-Host "Published $Title with $($Assets.Count) assets."
