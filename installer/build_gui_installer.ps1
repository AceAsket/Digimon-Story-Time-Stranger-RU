param(
    [string]$Output = (Join-Path $PSScriptRoot "DSTS-RU-Installer.exe"),
    [switch]$EmbedPayload
)

$ErrorActionPreference = "Stop"

$InstallerDir = $PSScriptRoot
$Source = Join-Path $InstallerDir "gui\DSTS.RU.Installer.cs"
$PayloadDir = Join-Path $InstallerDir "payload"
$AssetsDir = Join-Path $InstallerDir "assets"
$Icon = Join-Path $AssetsDir "dsts_ru_icon.ico"
$Banner = Join-Path $AssetsDir "dsts_ru_installer_banner.png"
$VersionFile = Join-Path $InstallerDir "..\VERSION"

$candidates = @(
    "$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319\csc.exe",
    "$env:WINDIR\Microsoft.NET\Framework\v4.0.30319\csc.exe"
)

$csc = $candidates | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
if (-not $csc) {
    throw "csc.exe from .NET Framework 4.x was not found."
}
if (-not (Test-Path -LiteralPath $Icon)) {
    throw "Installer icon was not found: $Icon"
}
if (-not (Test-Path -LiteralPath $Banner)) {
    throw "Installer banner was not found: $Banner"
}
if (-not (Test-Path -LiteralPath $VersionFile)) {
    throw "Version file was not found: $VersionFile"
}

New-Item -ItemType Directory -Force -Path (Split-Path -Parent $Output) | Out-Null

$compilerArgs = @(
    "/nologo",
    "/target:winexe",
    "/platform:anycpu",
    "/optimize+",
    "/codepage:65001",
    "/reference:System.dll",
    "/reference:System.Core.dll",
    "/reference:System.Drawing.dll",
    "/reference:System.Windows.Forms.dll",
    "/win32icon:$Icon",
    "/resource:$Banner,DstsRuInstaller.banner.png",
    "/resource:$VersionFile,DstsRuInstaller.version.txt",
    "/out:$Output",
    $Source
)

$Version = (Get-Content -LiteralPath $VersionFile -Raw).Trim()
if ($Version -notmatch '^\d+\.\d+\.\d+$') { throw "Invalid VERSION." }
$Files = & (Join-Path $InstallerDir "translation_files.ps1")
$Hashes = foreach ($File in $Files) {
    $Path = Join-Path $PayloadDir $File
    if ($EmbedPayload) {
        $compilerArgs += "/resource:$Path,DstsRuPayload.$File"
    }
    $Hash = Get-FileHash -LiteralPath $Path -Algorithm SHA256
    "$($Hash.Hash)  $File"
}

$BasePath = Join-Path (Split-Path -Parent $Output) ([guid]::NewGuid().ToString("N"))
$Manifest = "$BasePath.sha256"
$Metadata = "$BasePath.cs"
try {
    [IO.File]::WriteAllLines($Manifest, [string[]]$Hashes, [Text.Encoding]::ASCII)
    [IO.File]::WriteAllLines($Metadata, [string[]]@(
        'using System.Reflection;',
        '[assembly: AssemblyTitle("Digimon Story Time Stranger RU")]',
        '[assembly: AssemblyProduct("DSTS RU - offline translation installer")]',
        ('[assembly: AssemblyVersion("{0}.0")]' -f $Version),
        ('[assembly: AssemblyFileVersion("{0}.0")]' -f $Version)
    ), [Text.Encoding]::ASCII)
    & $csc @compilerArgs "/resource:$Manifest,DstsRuInstaller.sha256" $Metadata
    if ($LASTEXITCODE -ne 0) { throw "GUI installer build failed." }
} finally {
    foreach ($Path in @($Manifest, $Metadata)) {
        if (Test-Path -LiteralPath $Path) { Remove-Item -LiteralPath $Path }
    }
}

$mode = if ($EmbedPayload) { "standalone" } else { "external-payload" }
Write-Host "Built $Output ($mode)"
