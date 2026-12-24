<p align="center">
  <img src="assets/logo.svg" alt="UltraPack Logo" width="120" height="120"/>
</p>

<h1 align="center">UltraZip v1.4.3</h1>

<p align="center">
  <strong>Türkçe | English</strong><br/>
  Hibrit Maksimum Sıkıştırma ve Paketleme Aracı / Hybrid Maximum Compression &amp; Packaging Utility
</p>

<p align="center">
  Geliştirici / Developer: <strong>Erol Dizdar</strong> — <a href="https://www.eroldizdar.tr">https://www.eroldizdar.tr</a><br/>
  Lisans / License: MIT
</p>

---

## Türkçe (TR)

**UltraPack**, yerel bilgisayarınızda çalışan, dosya kalitesini koruyarak en küçük boyutu hedefleyen hibrit bir sıkıştırma ve paketleme uygulamasıdır (Masaüstü GUI + CLI). Standart WinRAR/WinZip arşivleyicilerin küçültemediği fotoğraf ve videoları modern kodeklerle ön-sıkıştırır, ardından tüm dosyaları tek bir `.7z` (LZMA2 Ultra) arşivine veya kurulumsuz açılan kendi kendini açan **`.exe` (SFX)** paketine dönüştürür.

<p align="center">
  <img src="docs/screenshots/compress_tr.png" alt="UltraPack Ana Ekran" width="760"/><br/><br/>
  <img src="docs/screenshots/guide_tr.png" alt="UltraPack Kullanım Rehberi" width="760"/>
</p>

### Temel Özellikler ve Garantiler
- **Video Çözünürlük ve FPS Kilidi:** Videolarda çözünürlük ve FPS değerleri **kesinlikle düşürülmez**. İşlem sonrası `ffprobe` ile birebir piksel ve FPS doğrulaması yapılır; uyuşmazlık varsa geçici dosya silinir ve orijinal korunur.
- **Akıllı Otomatik Seçim ve Canlı Açıklamalar:** Klasör/dosya eklediğinizde içerik türü (`Video`, `Fotoğraf`, `Karma`, `Genel`) otomatik algılanır; tüm açılır menülerin altında seçili seçeneğin açıklaması canlı gösterilir.
- **Kalite ve Boyut Koruması:** Modern format dönüşümü (`AV1`/`HEVC`, `JPEG XL`/`AVIF`/`WebP`) isteğe bağlıdır. Çıktı küçülmüyorsa veya boyut büyüyorsa yeni dosya silinir ve orijinal dosya korunur.
- **Atomik Yazma ve Hata Toleransı:** Önce geçici dosyaya yazılır, bütünlük doğrulaması (`ffprobe`, `Pillow`, `djxl`, `zstd -t`, `7z t`) geçildikten sonra hedefe taşınır. Bozuk/kilitli dosyalarda toplu işlem durmaz; hata `ultrapack.log` dosyasına kaydedilip devam edilir.
- **3 Çıktı Modu:**
  1. `Kendi Kendini Açan .exe (SFX Paketi)`: Medyayı ön-sıkıştırıp kurulumsuz açılan tek `.exe` üretir.
  2. `Tek Paket .7z`: Medyayı ön-sıkıştırıp tek `.7z` (LZMA2 Ultra) arşivine toplar.
  3. `Yerinde / Klasöre Optimize Et`: Arşivlemeden doğrudan dosyaları en küçük boyuta indirir.
- **Önizleme (Dry-Run) ve Kazanç Raporu:** Dosyalara dokunmadan planı gösterir; işlem sonrası JSON ve CSV kazanç raporu üretir.
- **Çift Dil ve Güncelleme:** `TR` / `EN` arayüz ve GitHub Releases üzerinden otomatik/manuel güncelleme kontrolü.

> **İpucu:** En küçük video boyutunu istiyorsanız (hız yerine maksimum sıkıştırma) **GPU Hızlandırma** kutusunu kapatın; CPU `libx265`, GPU `NVENC`'e göre aynı kalitede **%10–20 daha küçük** dosya üretir.

### Detaylı Kullanım Rehberi
1. **Taşınabilir `.exe` ile Sıfır Kurulum (Windows):** [Releases](https://github.com/edizdar/UltraZip/releases) sayfasından `UltraZip-v1.4.3-win64.exe` dosyasını indirip çalıştırın. `ffmpeg`, `ffprobe`, `7z`, `7z.sfx`, `cjxl`, `djxl`, `avifenc`, `oxipng` ve `zstd` araçlarının tamamı içine gömülüdür.
2. **Linux Paketi:** `UltraZip-v1.4.3-linux.tar.gz` dosyasını açıp `./install_linux.sh` çalıştırın; ardından `./ultrazip.sh` veya uygulama menüsünden **UltraZip**'i başlatın.
2. **Klasör veya Dosya Ekleyin:** *Klasör Ekle* / *Dosya Ekle* butonlarıyla veya sürükle-bırak ile seçim yapın.
3. **Ayarları Gözden Geçirin:**
   - **Video:** Varsayılan **HEVC (x265 / NVENC)** hızlı ve yüksek sıkıştırma sağlar. En küçük dosya için *GPU Hızlandırma* kutusunu kapatın.
   - **Fotoğraf:** Varsayılan **Auto** modu JPEG'leri `cjxl --lossless_jpeg=1` ile **%100 kayıpsız** küçültür, PNG/BMP/HEIC dosyalarını `AVIF`/`WebP` ile optimize eder.
4. **Önizleme veya Başlat:** Önce *Önizleme (Dry-Run)* ile planı görebilir, ardından *Başlat* ile işlemi yürütebilirsiniz.
5. **Arşiv Çıkarma:** *Arşiv Çıkar* sekmesinden `.7z`, `.exe`, `.zip`, `.zst` veya `.xz` dosyalarını güvenle çıkarabilirsiniz.

### Beklenen Sıkıştırma Oranları
| Tür | Yöntem | Beklenen Kazanç |
|---|---|---|
| Video (kamera / ekran kaydı) | `libx265` / `hevc_nvenc` / `AV1` (Çözünürlük & FPS birebir) | **%40 – %70** |
| JPEG Fotoğraf | `cjxl --lossless_jpeg=1` (Bit-birebir kayıpsız) | **%15 – %22** |
| JPEG / PNG / BMP / TIFF / HEIC | `AVIF` / `WebP` / `oxipng` | **%30 – %80** |
| Metin, JSON, CSV, Log, PDF | `7z` LZMA2 Ultra / `zstd -19` | **%40 – %90** |

*Not: **HEIC**, Apple cihazların kullandığı HEVC tabanlı modern fotoğraf formatıdır; UltraPack `.heic` dosyalarını otomatik tanır.*

### Kaynak Koddan Çalıştırma ve Derleme
```powershell
pip install -r requirements.txt
powershell -ExecutionPolicy Bypass -File .\install_tools.ps1
python main.py
```
Tek dosya `.exe` derlemek için:
```powershell
powershell -ExecutionPolicy Bypass -File .\build_exe.ps1
```

---

## English (EN)

**UltraPack** is a local hybrid compression and packaging application (Desktop GUI + CLI) targeting minimum file size while preserving quality. Unlike standard WinRAR/WinZip tools that barely shrink media, UltraPack pre-compresses photos and videos with modern codecs and optionally packs everything into a single `.7z` (LZMA2 Ultra) archive or standalone self-extracting **`.exe` (SFX)**.

<p align="center">
  <img src="docs/screenshots/tools_tr.png" alt="UltraPack Bundled Tools" width="760"/>
</p>

### Core Guarantees & Features
- **Exact Video Resolution & FPS Lock:** Video resolution and FPS are **never** downscaled or reduced. Post-encode `ffprobe` verification asserts exact display dimensions and FPS parity.
- **Smart Auto-Detection & Inline Help:** Automatically detects Video, Photo, Mixed, or General content on selection and displays live explanations beneath every dropdown.
- **Quality & Strict Size Guard:** Modern format conversion (`AV1`/`HEVC`, `JPEG XL`/`AVIF`/`WebP`) is toggleable. If output is not smaller than the original, the temp file is deleted and the original is preserved.
- **Atomic Writes & Fault Tolerance:** Writes to temporary files first, verifies integrity (`ffprobe`, `Pillow`, `djxl`, `zstd -t`, `7z t`), and atomically replaces. Corrupt or locked files are logged to `ultrapack.log` without halting the batch.
- **3 Output Modes:** `sfx_exe` (self-extracting `.exe`), `archive_7z` (hybrid `.7z` Ultra), and `optimize` (in-place/folder).
- **Dry-Run & Reports:** Preview plans with zero file mutations and export JSON/CSV savings reports.
- **Bilingual (`TR` / `EN`) & Update Check:** Full TR/EN UI and non-blocking GitHub Releases update check.

> **Tip:** If you want the smallest possible video size (maximum compression over speed), uncheck **GPU Acceleration**; CPU `libx265` produces **10–20% smaller** files than GPU `NVENC` at the same visual quality.

### CLI Examples
```powershell
python main.py --check-tools
python main.py "D:\Media" --dry-run
python main.py "D:\Media" --mode sfx_exe -o "D:\Backup\bundle.exe" --report-json report.json
python main.py --extract "D:\Backup\bundle.exe" -o "D:\Restored"
```

---

## License
MIT License — Copyright (c) 2026 **Erol Dizdar** ([https://www.eroldizdar.tr](https://www.eroldizdar.tr))
