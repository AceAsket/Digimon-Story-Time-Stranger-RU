param([Parameter(Mandatory)][string]$ArchivePath)

$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.IO.Compression.FileSystem
$Expected = @{ "INSTALL_RU.txt" = (Join-Path $PSScriptRoot "INSTALL_RU.txt") }
foreach ($File in (& (Join-Path $PSScriptRoot "translation_files.ps1"))) {
    $Folder = if ($File.StartsWith("addcont_")) { "DLC" } else { "gamedata" }
    $Expected["$Folder/$File"] = Join-Path $PSScriptRoot "payload\$File"
}

$Archive = [IO.Compression.ZipFile]::OpenRead((Resolve-Path -LiteralPath $ArchivePath).Path)
try {
    foreach ($Entry in $Archive.Entries) {
        $Name = $Entry.FullName
        if ($Name -cnotin $Expected.Keys) { throw "Unexpected or duplicate entry: $Name" }
        $Source = Get-Item -LiteralPath $Expected[$Name]
        if ($Entry.Length -ne $Source.Length -or $Entry.Length -eq 0) { throw "Wrong length: $Name" }
        $Stream = $Entry.Open()
        try {
            $Actual = (Get-FileHash -InputStream $Stream -Algorithm SHA256).Hash
        } finally {
            $Stream.Dispose()
        }
        if ($Actual -ne (Get-FileHash -LiteralPath $Source.FullName -Algorithm SHA256).Hash) {
            throw "Content mismatch: $Name"
        }
        $Expected.Remove($Name)
    }
    if ($Expected.Count) { throw "Missing entries: $($Expected.Keys -join ', ')" }
} finally {
    $Archive.Dispose()
}
Write-Host "Verified manual ZIP contents and SHA-256 hashes."
