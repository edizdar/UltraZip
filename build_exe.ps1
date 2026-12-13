# Build standalone single-file portable UltraPack executable (Windows x64)
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path

python -m PyInstaller `
  --noconfirm `
  --clean `
  --onefile `
  --windowed `
  --name UltraPack-v1.0.0-win64 `
  --icon "$root\assets\icon.ico" `
  --paths "$root\src" `
  --add-data "$root\assets;assets" `
  --add-data "$root\bin;bin" `
  --add-data "$root\install_tools.ps1;." `
  --distpath "$root\dist" `
  --workpath "$root\build" `
  --specpath "$root" `
  "$root\main.py"

Write-Host "`nBuilt standalone executable: $root\dist\UltraPack-v1.0.0-win64.exe" -ForegroundColor Green
