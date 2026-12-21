# PROJE HAFIZASI — UltraPack
Son güncelleme: 2026-12-21 | Sürüm: v1.1.0 | Branch: main

## 1. Amaç
Yerel Windows bilgisayarda video, fotoğraf ve genel dosyaları kaliteyi koruyarak en küçük boyuta indiren hibrit sıkıştırma ve paketleme uygulaması (GUI + CLI).
Medyayı modern kodeklerle ön-sıkıştırıp tek `.7z` (LZMA2 Ultra) veya kurulumsuz açılan `.exe` (SFX) paketine dönüştürür.
Geliştirici: Erol Dizdar (`https://www.eroldizdar.tr`), Lisans: MIT, Repo: `https://github.com/edizdar/UltraPack`.

## 2. Teknoloji ve Çalıştırma
- Teknoloji: Python 3.10.6, PySide6, Pillow, PyInstaller 6.22.2
- Gömülü harici araçlar (`bin/` — 9/9 mevcut): `ffmpeg`, `ffprobe`, `7z` (`7z.dll`), `7z.sfx`, `cjxl`, `djxl`, `avifenc`, `oxipng`, `zstd`
- GUI başlat: `python main.py` veya `run_gui.bat`
- CLI örnek: `python main.py --check-tools` | `python main.py --version`
- Testler: `python -m unittest discover -s tests -v` (14/14 geçti)
- Tek dosya `.exe` derle: `powershell -ExecutionPolicy Bypass -File .\build_exe.ps1`

## 3. Dosya Haritası
| Dosya / Klasör | Görevi |
|---|---|
| `main.py` | Giriş noktası; Python 3.10 otomatik yönlendirme, donmuş (frozen) hata yakalama |
| `src/ultrapack/constants.py` | Sabitler, sürüm (`1.1.0`), PyInstaller `_MEIPASS` yol desteği, `GITHUB_REPO` |
| `src/ultrapack/models.py` | Veri modelleri ve enum'lar (`OutputMode`, `VideoCodec`, `ImageFormat`, `separate_packages`, `archive_paths`) |
| `src/ultrapack/i18n.py` | TR/EN çift dil sözlükleri, canlı dropdown açıklamaları ve Kullanım Rehberi HTML |
| `src/ultrapack/tools.py` | Araç algılama (`bin/`, PATH, WinGet) ve iptal edilebilir `Popen` (`run_silent`) |
| `src/ultrapack/verifier.py` | `ffprobe` çözünürlük/FPS/rotasyon doğrulama, `djxl` DEVNULL, `zstd -t`/`lzma` testi |
| `src/ultrapack/compressors.py` | Video (HEVC/AV1), Görsel (JXL/AVIF/WebP/oxipng), Genel dosya sıkıştırıcıları |
| `src/ultrapack/packager.py` | `.7z` LZMA2 Ultra / SFX `.exe` paketleme, Zip Slip korumalı çıkarma |
| `src/ultrapack/engine.py` | Toplu tarama (`os.walk`), tek/ayrı paketleme, klasör adına dayalı çakışmasız isimlendirme, Dry-Run, log (`ultrapack.log`), JSON/CSV rapor |
| `src/ultrapack/updater.py` | GitHub Releases API güncelleme kontrolü (`edizdar/UltraPack`) |
| `src/ultrapack/gui.py` | PySide6 arayüz (Sıkıştır & Paketle, Paketleme tek/ayrı seçici, Arşiv Çıkar, Araçlar, Kullanım Rehberi) |
| `src/ultrapack/cli.py` | `argparse` CLI (`--separate-packages`, UTF-8 çıktı, hatada exit code 1) |
| `tests/test_engine.py` | 14 birim testi (tek/ayrı paket, isim çakışması, noktalı çıktı dizini, boş klasör, görüntü, Zip Slip, dry-run, video parity, updater) |
| `docs/screenshots/` | README için yerel Windows Qt ile alınmış TR ekran görüntüleri |
| `assets/` | `logo.svg`, `icon.png`, `icon.ico` |
| `build_exe.ps1` / `install_tools.ps1` | Tek dosya PyInstaller derleme ve harici araç kurulum betikleri |

## 4. Alınan Kritik Kararlar
- Videoda çözünürlük ve FPS kilidi: `-fps_mode passthrough`, `-map 0:V:0`, `ffprobe` doğrulaması (küçülmezse orijinal korunur).
- RTX 3050 Ti için varsayılan video: `HEVC (x265 / NVENC)` + GPU açık; en küçük boyut için GPU kapatılıp CPU `libx265` önerilir (%10–20 daha küçük).
- Varsayılan çıktı modu: `Kendi Kendini Açan .exe (SFX Paketi)`.
- Tüm 9 harici araç PyInstaller `--add-data` ile tek dosya `.exe` içine gömülür; `bin/`, `dist/`, `build/`, `*.spec` `.gitignore` ile Git dışında tutulur.
- `ImageFormat.AUTO`: JPEG → kayıpsız `cjxl`, PNG → `avifenc`/`cjxl`, BMP/TIFF → geçici PNG üzerinden `avifenc`, animasyonlu GIF/WebP korunur.
- Dil seçicide yalnızca `TR` ve `EN` kodları kullanılır (bayrak emojisi/ülke kodu yok).
- Çıktı isimlendirme: `_UltraPack` eki kaldırıldı; eklenen klasör/dosya adı doğrudan kullanılır, çakışmada `_2`, `_3`, ... eklenir.
- Çoklu klasör paketleme: `Tek Paket` (varsayılan) veya `Ayrı Paketler` (`separate_packages` / `--separate-packages`) seçilebilir; özel çıktı klasörü değiştirilince klasör adı korunur.
- `discover_files` taraması `ultrapack.log` oluşturulmadan önce yapılır (log dosyasının arşive girmemesi için).

## 5. Mevcut Durum
- Tamamlanan: İlk sürüm `v1.0.0` geliştirildi, bağımsız hata kontrolündeki tüm Kritik/Önemli bulgular düzeltildi, 9/9 test geçti.
- Tamamlanan: `dist/UltraPack-v1.0.0-win64.exe` (155.153.147 bayt) derlendi.
- Tamamlanan: `https://github.com/edizdar/UltraPack` public deposu açıldı, `v1.0.0` tag ve GitHub Release (`UltraPack-v1.0.0-win64.exe` ekli) yayınlandı.
- Tamamlanan: Ekran görüntüleri yerel Windows Qt motoruyla düzeltilip `540c54c` commit'iyle `main` dalına gönderildi.
- Tamamlanan: `v1.1.0` — tek/ayrı paket seçimi (`separate_packages` / `--separate-packages`), klasör adına dayalı çıktı isimlendirme (`_UltraPack` kaldırıldı), çakışmada otomatik `_2`, `_3` numaralandırma, boş klasör ve noktalı çıktı dizini düzeltmeleri, 14/14 birim testi geçti, `dist/UltraPack-v1.1.0-win64.exe` (155.155.134 bayt) derlendi.
- Yarım kalan: `v1.1.0` değişiklikleri henüz commit edilmedi ve GitHub'a push/release yapılmadı (kullanıcı onayı bekleniyor).

## 6. Bilinen Sorunlar ve Yapılacaklar
- [ ] İsteğe bağlı (kullanıcı şimdilik erteledi): hız iyileştirmeleri — "Orijinal Halleriyle Hızlı Arşivle" (medya yeniden kodlamayı kapat), 7z sıkıştırma seviyesi seçici (`Hızlı` / `Dengeli -mx=5` / `Ultra -mx=9`), fotoğraflarda paralel işleme ve videoda GPU sonrası yavaş CPU tekrarını kapatma seçeneği.
- [ ] `v1.1.0` commit / GitHub Release (kullanıcı onayladığında).
- [ ] `dist/UltraPack.exe` eski derlemedir (açık olduğu için üzerine yazılamamıştı); güncel sürüm `dist/UltraPack-v1.1.0-win64.exe`.
- [ ] `README.md` içindeki EN bölümü için istenirse ayrı EN ekran görüntüleri eklenebilir.

## 7. Dikkat Edilecek Kurallar
- Sistemde varsayılan `py.exe` Python 3.14'ü açar; `PySide6` ve `Pillow` Python 3.10'da kuruludur (`main.py` bunu otomatik yönlendirir).
- FFmpeg 9.1'de `-vsync` kaldırılmıştır; `-fps_mode passthrough` kullanılmalıdır.
- Ekran görüntüleri `QT_QPA_PLATFORM=offscreen` ile alınmamalıdır (fontlar kutucuk `□□□` çıkar).
- `bin/` içindeki `7z.exe` yanında `7z.dll` ve `7z.sfx` mutlaka bulunmalıdır.
- Yeni yayın/sürüm artışı yalnızca kullanıcı açıkça "GitHub'da yayınla" dediğinde yapılır.
