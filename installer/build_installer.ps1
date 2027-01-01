param(
    [string]$Version = (Get-Content -LiteralPath (Join-Path $PSScriptRoot "..\VERSION") -Raw).Trim(),
    [string]$OutputDirectory = (Join-Path $PSScriptRoot "..\dist")
)

$ErrorActionPreference = "Stop"
if ($Version -ne (Get-Content -LiteralPath (Join-Path $PSScriptRoot "..\VERSION") -Raw).Trim()) {
    throw "Installer version must match VERSION."
}

$Directory = New-Item -ItemType Directory -Force -Path $OutputDirectory
$Standalone = Join-Path $Directory.FullName "DSTS_RU_Installer_v$Version.exe"
& (Join-Path $PSScriptRoot "build_gui_installer.ps1") -Output $Standalone -EmbedPayload
Get-FileHash -LiteralPath $Standalone -Algorithm SHA256
