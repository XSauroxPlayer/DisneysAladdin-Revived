# Builds the playable release: the game from the GOG installer, our patched ALADDIN.EXE, DOSBox Staging, the
# launcher, settings and readme.
# Usage: powershell -ExecutionPolicy Bypass -File tools/make_dist.ps1 [-Installer path\to\setup_disneys_aladdin_*.exe]
# Writes dist\Aladdin\ and dist\DisneysAladdin-Revived.zip. Needs Python 3, 7-Zip and Visual Studio 2022 (C++).
param([string]$Installer = "")
$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot
$dist = Join-Path $root "dist"
$game = Join-Path $dist "Aladdin"
$zip = Join-Path $dist "DisneysAladdin-Revived.zip"
$sevenZip = "$env:ProgramFiles\7-Zip\7z.exe"
if (-not (Test-Path $sevenZip)) { throw "7-Zip not found: $sevenZip" }

python (Join-Path $root "tools\get_deps.py")
if ($LASTEXITCODE) { throw "tools\get_deps.py failed" }
# build.bat takes the launcher icon from the unpacked installer: build the game folder first
$buildArgs = @("--out", $game)
if ($Installer) { $buildArgs += "--installer", $Installer }
Remove-Item $dist -Recurse -Force -ErrorAction SilentlyContinue
python (Join-Path $root "tools\build.py") @buildArgs
if ($LASTEXITCODE) { throw "tools\build.py failed" }
& (Join-Path $root "build.bat")
if ($LASTEXITCODE) { throw "build failed" }
Copy-Item (Join-Path $root "launcher\build\Release\Aladdin.exe") $game
Copy-Item (Join-Path $root "docs\README-Revived.txt") $game

# the release must be complete
foreach ($f in "Aladdin.exe", "aladdin.ini", "Manual.pdf", "README-Revived.txt", "dosbox\dosbox.exe",
               "dosbox\dosbox-staging.conf", "dosbox\LICENSE.txt", "aladdin\ALADDIN.EXE", "aladdin\SOUND.CFG",
               "lang\en\ALADDIN.EXE", "lang\it\ALADDIN.EXE", "lang\it\CSET.XUN", "lang\it\STALL.JAM") {
    if (-not (Test-Path (Join-Path $game $f))) { throw "missing in the release: $f" }
}

& $sevenZip a -tzip -mx=7 $zip $game | Out-Null
if ($LASTEXITCODE) { throw "zip failed" }
Write-Output "$zip ($([math]::Round((Get-Item $zip).Length / 1MB)) MB)"
