# UltraPack External Tools Installer (Windows PowerShell)
# Author: Erol Dizdar (https://www.eroldizdar.tr)

$ErrorActionPreference = "Continue"

Write-Host "=== UltraPack Harici Arac Kurulumu / External Tool Installer ===" -ForegroundColor Cyan

$winget = Get-Command winget -ErrorAction SilentlyContinue
if (-not $winget) {
    Write-Host "[HATA/ERROR] winget bulunamadi. Lutfen Microsoft Store uzerinden 'App Installer' yukleyin." -ForegroundColor Red
    exit 1
}

$packages = @(
    @{ Id = "Gyan.FFmpeg"; Name = "FFmpeg + FFprobe (AV1 / HEVC / Video & Audio)" },
    @{ Id = "7zip.7zip"; Name = "7-Zip + 7z.sfx (Ultra LZMA2 & SFX .exe)" },
    @{ Id = "Facebook.Zstandard"; Name = "Zstandard (zstd)" }
)

foreach ($pkg in $packages) {
    Write-Host "`nKuruluyor / Installing: $($pkg.Name) [$($pkg.Id)]..." -ForegroundColor Yellow
    winget install --id $pkg.Id -e --source winget --accept-package-agreements --accept-source-agreements
}

Write-Host "`n--- Opsiyonel Modern Gorsel Araclari / Optional Modern Image Tools ---" -ForegroundColor Cyan
Write-Host "1. oxipng (Kayipsiz PNG / Lossless PNG): winget install shssoichiro.oxipng" -ForegroundColor Gray
Write-Host "   veya / or: https://github.com/shssoichiro/oxipng/releases" -ForegroundColor Gray
Write-Host "2. cjxl / djxl (JPEG XL): https://github.com/libjxl/libjxl/releases" -ForegroundColor Gray
Write-Host "3. avifenc (AVIF): https://github.com/AOMediaCodec/libavif/releases" -ForegroundColor Gray
$binDir = Join-Path $PSScriptRoot "bin"
Write-Host "`nNot: Indirilen .exe dosyalarini '$binDir' klasorune veya PATH'e ekleyebilirsiniz." -ForegroundColor Green
Write-Host "Kurulum tamamlandiktan sonra terminali/uygulamayi yeniden baslatin." -ForegroundColor Green
