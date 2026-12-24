"""Bilingual (TR / EN) translation catalog for UltraPack."""

from __future__ import annotations

TRANSLATIONS: dict[str, dict[str, str]] = {
    "TR": {
        "app_subtitle": "Hibrit Maksimum Sıkıştırma ve Paketleme Aracı",
        "tab_compress": "Sıkıştır && Paketle",
        "tab_extract": "Arşiv Çıkar",
        "tab_store": "Uygulama Mağazası",
        "tab_tools": "Araçlar && Kurulum",
        "tab_guide": "Kullanım Rehberi",
        "btn_store_header": "Mağaza",
        "adv_options_show": "Gelişmiş Sıkıştırma Ayarları ▸",
        "adv_options_hide": "Gelişmiş Sıkıştırma Ayarları ▾",
        "store_title": "ED Uygulama Mağazası — Tüm Uygulamalarım",
        "store_search_ph": "Uygulama adı veya açıklama ara...",
        "store_filter_all": "Tüm Platformlar",
        "store_refresh": "Listeyi Güncelle",
        "store_open_github": "GitHub",
        "store_open_profile": "GitHub Profili",
        "store_download": "İndir",
        "store_current_badge": "Mevcut Uygulama",
        "store_status_loading": "Uygulama listesi GitHub'dan güncelleniyor...",
        "store_status_live": "{count} uygulama yüklendi (GitHub canlı).",
        "store_status_cached": "{count} uygulama gösteriliyor (yerleşik katalog).",
        "store_checking_release": "{name} için son sürüm kontrol ediliyor...",
        "store_downloading": "İndiriliyor: {name} ({pct}%)",
        "store_download_done": "İndirildi: {path}",
        "store_no_release_opened": "{name} için doğrudan kurulum dosyası yok; GitHub sayfası açıldı.",
        "store_open_folder_q": "İndirme tamamlandı:\n{path}\n\nİndirilen klasörü açmak ister misiniz?",
        "lang_label": "Dil:",
        "check_updates": "Güncelleme",
        "about": "Hakkında",
        "inputs_title": "Klasör ve Dosyalar (Sürükle-Bırak Destekli)",
        "add_files": "Dosya Ekle",
        "add_folder": "Klasör Ekle",
        "dlg_look_in": "Konum:",
        "dlg_directory": "Klasör:",
        "dlg_file_type": "Dosya türü:",
        "dlg_choose": "Seç",
        "dlg_cancel": "İptal",
        "clear_list": "Temizle",
        "recursive": "Alt klasörleri dahil et",
        "selection_summary": "Seçili: {folders} klasör, {files} dosya",
        "mode_title": "Çıktı Modu",
        "mode_optimize": "Yerinde / Klasöre Optimize Et (En Küçük Medya)",
        "mode_archive_7z": ".7z Arşiv Paketi (Medya Ön-Sıkıştırma + LZMA2 Ultra)",
        "mode_sfx_exe": "Kendi Kendini Açan .exe (SFX Paketi)",
        "pack_scope_label": "Paketleme:",
        "pack_scope_single": "Tek Paket (Tümünü birleştir)",
        "pack_scope_separate": "Ayrı Paketler (Her klasör/dosya ayrı)",
        "output_path": "Çıktı Yolu / Arşiv Dosyası:",
        "output_dir_label": "Çıktı Klasörü:",
        "output_path_optimize": "Çıktı Klasörü (boş = yerinde):",
        "browse": "Seç...",
        "options_title": "Sıkıştırma Ayarları",
        "video_codec": "Video Kodeği:",
        "video_profile": "Video Kalite Profili:",
        "profile_lossless": "Görsel Kayıpsız (Önerilen - Çözünürlük/FPS Birebir)",
        "profile_aggressive": "Agresif Maksimum (Çözünürlük/FPS Birebir)",
        "use_gpu": "GPU Hızlandırma (NVENC/QSV varsa)",
        "reencode_audio": "Sesi Opus ile sıkıştır (kapalıysa orijinal kopyalanır)",
        "convert_modern": "Modern formatlara dönüştür (AVIF/WebP/JXL/AV1/HEVC)",
        "image_format": "Hedef Görsel Formatı:",
        "large_sfx_label": "4 GB+ SFX:",
        "large_sfx_auto_7z": "Otomatik .7z (Tek Parça)",
        "large_sfx_split": "Parçalı SFX (3.8 GB)",
        "btn_dry_run": "Önizleme (Dry-Run)",
        "btn_start": "Başlat",
        "btn_pause": "Duraklat",
        "btn_resume": "Devam Et",
        "btn_cancel": "İptal",
        "btn_export_json": "JSON Rapor",
        "btn_export_csv": "CSV Rapor",
        "status_ready": "Hazır.",
        "status_scanning": "Dosyalar taranıyor...",
        "status_running": "İşleniyor: {current}/{total} - {name}",
        "status_paused": "Duraklatıldı.",
        "status_resuming": "Devam ediliyor...",
        "status_packing": "Tek paket arşiv oluşturuluyor ve doğrulanıyor...",
        "status_packing_named": "Paket oluşturuluyor: {name}...",
        "status_done": "Tamamlandı.",
        "status_cancelled": "Kullanıcı tarafından iptal edildi.",
        "col_file": "Dosya",
        "col_category": "Tür",
        "col_status": "Durum",
        "col_before": "Önceki\nBoyut",
        "col_after": "Sonraki\nBoyut",
        "col_saved": "Kazanç",
        "col_method": "Yöntem / Açıklama",
        "summary_template": "Toplam: {orig} -> {final} | Kazanç: {saved} ({pct:.1f}%) | Sıkıştırılan: {ok} | Korunan: {kept} | Atlanan: {skip} | Hata: {fail}",
        "summary_packages_multi": "{count} paket ({size})",
        "img_keep_original": "Orijinali Koru",
        "extract_title": "Arşiv Çıkar (.7z / .exe / .zip / .zst / .xz)",
        "extract_archive": "Arşiv Dosyası:",
        "extract_dest": "Hedef Klasör:",
        "extract_btn": "Arşivi Çıkar",
        "extract_running": "Arşiv çıkarılıyor...",
        "extract_done": "Arşiv başarıyla çıkarıldı: {dest}",
        "extract_warn_empty": "Lütfen arşiv dosyası ve hedef klasör seçin.",
        "tools_title": "Harici Araç Durumu ve Kurulum Rehberi",
        "tools_refresh": "Yenile",
        "tools_copy_ps": "Scripti Kopyala",
        "tools_install_now": "Eksikleri Kur",
        "tools_col_name": "Araç",
        "tools_col_status": "Durum",
        "tools_col_purpose": "Kullanım Alanı",
        "tools_col_cmd": "Kurulum Komutu / Bağlantı",
        "tools_installed": "Kurulu",
        "tools_missing": "Eksik",
        "update_checking": "Güncellemeler kontrol ediliyor...",
        "update_latest": "En güncel sürümü kullanıyorsunuz (v{ver}).",
        "update_available": "Yeni sürüm mevcut: v{latest} (Mevcut: v{current}). İndirmek için tıklayın.",
        "update_offline": "Güncelleme sunucusuna ulaşılamadı (çevrimdışı veya repo yayınlanmamış).",
        "about_text": (
            "{app} v{ver}\n"
            "Geliştirici: {author}\n"
            "Web: {web}\n"
            "Lisans: MIT\n\n"
            "Video (çözünürlük ve FPS birebir korunarak AV1/HEVC), fotoğraf (JXL/AVIF/WebP/oxipng) "
            "ve genel dosyalar için hibrit maksimum sıkıştırma ve .7z / SFX .exe paketleme aracı."
        ),
        "warn_no_inputs": "Lütfen en az bir klasör veya dosya ekleyin.",
        "warn_no_output": "Arşiv/SFX modu için çıktı dosya yolu seçin.",
        "warn_missing_tools": "Seçilen işlem için eksik araçlar var: {tools}.\n'Araçlar & Kurulum' sekmesinden kurun.",
        "report_saved": "Rapor kaydedildi: {path}",
        "desc_mode_sfx": "Çift tıklayınca kurulumsuz açılan tek .exe paketi (Medya ön-sıkıştırma + 7z LZMA2 Ultra).",
        "desc_mode_7z": "En küçük boyutlu tek .7z arşivi (Medya ön-sıkıştırma + 7z LZMA2 Ultra).",
        "desc_mode_opt": "Dosyaları paketlemeden yerinde veya hedef klasörde en küçük hale getirir.",
        "desc_vcodec_hevc": "Hızlı ve yüksek sıkıştırma (%45–65). GPU (NVENC) destekli, geniş uyumluluk.",
        "desc_vcodec_av1": "En küçük video boyutu (%50–70). Yeni nesil açık kodek (destek yoksa HEVC'e düşer).",
        "desc_vprof_lossless": "Gözle kalite farkı yok; çözünürlük ve FPS birebir korunur.",
        "desc_vprof_aggr": "Daha küçük boyut için agresif sıkıştırma; çözünürlük ve FPS yine birebir korunur.",
        "desc_img_auto": "Akıllı seçim: JPEG → %100 kayıpsız JXL, PNG/BMP/HEIC → AVIF/WebP.",
        "desc_img_jxl": "JPEG XL: JPEG'leri bit-birebir kayıpsız küçültür (-%15–22), modern format.",
        "desc_img_avif": "AVIF: En küçük fotoğraf boyutu (-%40–70), HDR destekli, telifsiz.",
        "desc_img_webp": "WebP: Çok hızlı ve evrensel uyumlu; PNG'de kayıpsız, JPEG'de -%30–50.",
        "desc_img_keep": "Orijinal uzantıyı korur (PNG'de kayıpsız oxipng, JPEG'de optimize kayıt).",
        "auto_detect_video": "Otomatik Seçim: Video algılandı → Video motoru (HEVC/AV1) öncelikli.",
        "auto_detect_image": "Otomatik Seçim: Fotoğraf algılandı → Görsel motoru (Auto: JXL/AVIF/WebP) öncelikli.",
        "auto_detect_mixed": "Otomatik Seçim: Karma içerik ({v} video, {i} fotoğraf, {g} diğer) → Her tür kendi en iyi motoruyla sıkıştırılacak.",
        "auto_detect_general": "Otomatik Seçim: Genel dosyalar algılandı → 7z LZMA2 Ultra / Zstd aktif.",
        "guide_html": """
        <div style="font-family:'Segoe UI',sans-serif; color:#E2E8F0; line-height:1.55;">
          <h2 style="color:#38BDF8; margin-top:0;">UltraZip v1.4.3 — Detaylı Kullanım Rehberi</h2>
          <p>UltraZip; video, fotoğraf ve genel dosyaları kaliteden ödün vermeden en küçük boyuta indirir ve isteğe bağlı olarak tek bir <b>.7z</b> arşivine veya kurulum gerektirmeyen kendi kendini açan <b>.exe (SFX)</b> paketine dönüştürür.</p>

          <div style="background:#0C4A6E; border-left:4px solid #38BDF8; padding:10px 14px; border-radius:6px; margin:12px 0;">
            <b style="color:#7DD3FC;">İpucu (Maksimum Video Sıkıştırma):</b><br/>
            En küçük video boyutunu istiyorsanız (hız yerine maksimum sıkıştırma) <b>GPU Hızlandırma</b> kutusunu kapatın; CPU <code>libx265</code>, GPU <code>NVENC</code>'e göre aynı kalitede <b>%10–20 daha küçük</b> dosya üretir.
          </div>

          <h3 style="color:#34D399;">1. Adım Adım Kullanım</h3>
          <ol>
            <li><b>Klasör veya Dosya Seçin:</b> <i>Klasör Ekle</i> / <i>Dosya Ekle</i> butonlarını kullanın veya dosyaları doğrudan listeye sürükleyip bırakın. UltraPack içerik türünü (video, fotoğraf, karma) otomatik algılar.</li>
            <li><b>Çıktı Modunu Belirleyin:</b>
              <ul>
                <li><b>Kendi Kendini Açan .exe (SFX Paketi):</b> Paylaşım için idealdir; alıcı hiçbir program kurmadan çift tıklayarak dosyaları çıkarabilir.</li>
                <li><b>Tek Paket .7z (LZMA2 Ultra):</b> En küçük arşiv boyutunu sunar.</li>
                <li><b>Yerinde / Klasöre Optimize Et:</b> Arşivlemeden doğrudan dosyaları sıkıştırır.</li>
              </ul>
            </li>
            <li><b>Önizleme (Dry-Run) ve Başlat:</b> Dosyalara dokunmadan planı görmek için <i>Önizleme (Dry-Run)</i>, işlemi başlatmak için <i>Başlat</i>'a basın.</li>
            <li><b>Raporlama ve Log:</b> İşlem sonunda kazanç tablosunu <i>JSON</i> veya <i>CSV</i> olarak dışa aktarabilir, ayrıntıları <code>ultrapack.log</code> dosyasında inceleyebilirsiniz.</li>
          </ol>

          <h3 style="color:#34D399;">2. Kodek ve Format Rehberi</h3>
          <ul>
            <li><b>Video (HEVC / AV1):</b> Çözünürlük ve FPS değerleri <code>ffprobe</code> ile <b>kesinlikle birebir korunur</b>. Çıktı küçülmezse orijinal dosya saklanır.</li>
            <li><b>Fotoğraf (JXL / AVIF / WebP / oxipng):</b> <code>JPEG XL</code> mevcut JPEG'leri %100 bit-birebir kayıpsız %15–22 küçültür. <code>AVIF</code> en küçük boyutu verir. <code>HEIC</code> (Apple'ın HEVC tabanlı fotoğraf formatı) otomatik tanınır.</li>
            <li><b>Genel Dosyalar (7z LZMA2 Ultra / Zstd):</b> Metin, belge, log ve veritabanı dosyaları tamamen kayıpsız sıkıştırılır.</li>
          </ul>

          <h3 style="color:#34D399;">3. Güvenlik Garantileri</h3>
          <ul>
            <li>Tüm yazmalar önce geçici dosyaya yapılır, bütünlük doğrulaması geçilmeden orijinalin üzerine yazılmaz.</li>
            <li>Bozuk veya kilitli dosyalar toplu işlemi durdurmaz; loglanıp sonraki dosyaya geçilir.</li>
          </ul>
          <p style="color:#94A3B8; font-size:12px;">Geliştirici: <b>Erol Dizdar</b> — <a href="https://www.eroldizdar.tr" style="color:#38BDF8;">https://www.eroldizdar.tr</a> | MIT Lisansı</p>
        </div>
        """,
    },
    "EN": {
        "app_subtitle": "Hybrid Maximum Compression & Packaging Utility",
        "tab_compress": "Compress && Pack",
        "tab_extract": "Extract Archive",
        "tab_store": "App Store",
        "tab_tools": "Tools && Setup",
        "tab_guide": "User Guide",
        "btn_store_header": "App Store",
        "adv_options_show": "Advanced Compression Settings ▸",
        "adv_options_hide": "Advanced Compression Settings ▾",
        "store_title": "ED App Store — All My Apps",
        "store_search_ph": "Search app name or description...",
        "store_filter_all": "All Platforms",
        "store_refresh": "Refresh",
        "store_open_github": "GitHub",
        "store_open_profile": "GitHub Profile",
        "store_download": "Download",
        "store_current_badge": "Current App",
        "store_status_loading": "Refreshing app catalog from GitHub...",
        "store_status_live": "{count} apps loaded (live from GitHub).",
        "store_status_cached": "{count} apps shown (built-in catalog).",
        "store_checking_release": "Checking latest release for {name}...",
        "store_downloading": "Downloading: {name} ({pct}%)",
        "store_download_done": "Downloaded: {path}",
        "store_no_release_opened": "No binary asset for {name}; opened GitHub page.",
        "store_open_folder_q": "Download complete:\n{path}\n\nOpen the download folder?",
        "lang_label": "Language:",
        "check_updates": "Updates",
        "about": "About",
        "inputs_title": "Folders and Files (Drag & Drop Supported)",
        "add_files": "Add Files",
        "add_folder": "Add Folder",
        "dlg_look_in": "Look in:",
        "dlg_directory": "Directory:",
        "dlg_file_type": "Files of type:",
        "dlg_choose": "Choose",
        "dlg_cancel": "Cancel",
        "clear_list": "Clear",
        "recursive": "Include subfolders",
        "selection_summary": "Selected: {folders} folder(s), {files} file(s)",
        "mode_title": "Output Mode",
        "mode_optimize": "Optimize In-Place / Folder (Smallest Media)",
        "mode_archive_7z": ".7z Archive Package (Media Pre-Compress + LZMA2 Ultra)",
        "mode_sfx_exe": "Self-Extracting .exe (SFX Package)",
        "pack_scope_label": "Packaging:",
        "pack_scope_single": "Single Package (Combine all)",
        "pack_scope_separate": "Separate Packages (One per folder/item)",
        "output_path": "Output Path / Archive File:",
        "output_dir_label": "Output Folder:",
        "output_path_optimize": "Output Folder (empty = in-place):",
        "browse": "Browse...",
        "options_title": "Compression Options",
        "video_codec": "Video Codec:",
        "video_profile": "Video Quality Profile:",
        "profile_lossless": "Visually Lossless (Recommended - Exact Res/FPS)",
        "profile_aggressive": "Aggressive Maximum (Exact Res/FPS)",
        "use_gpu": "GPU Acceleration (if NVENC/QSV available)",
        "reencode_audio": "Compress audio with Opus (off = stream copy)",
        "convert_modern": "Convert to modern formats (AVIF/WebP/JXL/AV1/HEVC)",
        "image_format": "Target Image Format:",
        "large_sfx_label": "4 GB+ SFX:",
        "large_sfx_auto_7z": "Auto .7z (Single File)",
        "large_sfx_split": "Split SFX (3.8 GB)",
        "btn_dry_run": "Preview (Dry-Run)",
        "btn_start": "Start",
        "btn_pause": "Pause",
        "btn_resume": "Resume",
        "btn_cancel": "Cancel",
        "btn_export_json": "JSON Report",
        "btn_export_csv": "CSV Report",
        "status_ready": "Ready.",
        "status_scanning": "Scanning files...",
        "status_running": "Processing: {current}/{total} - {name}",
        "status_paused": "Paused.",
        "status_resuming": "Resuming...",
        "status_packing": "Building and verifying single package archive...",
        "status_packing_named": "Building package: {name}...",
        "status_done": "Completed.",
        "status_cancelled": "Cancelled by user.",
        "col_file": "File",
        "col_category": "Type",
        "col_status": "Status",
        "col_before": "Before\nSize",
        "col_after": "After\nSize",
        "col_saved": "Saved",
        "col_method": "Method / Notes",
        "summary_template": "Total: {orig} -> {final} | Saved: {saved} ({pct:.1f}%) | Compressed: {ok} | Kept Original: {kept} | Skipped: {skip} | Failed: {fail}",
        "summary_packages_multi": "{count} packages ({size})",
        "img_keep_original": "Keep Original",
        "extract_title": "Extract Archive (.7z / .exe / .zip / .zst / .xz)",
        "extract_archive": "Archive File:",
        "extract_dest": "Destination Folder:",
        "extract_btn": "Extract Archive",
        "extract_running": "Extracting archive...",
        "extract_done": "Archive extracted successfully: {dest}",
        "extract_warn_empty": "Please select both an archive file and a destination folder.",
        "tools_title": "External Tools Status & Installation Guide",
        "tools_refresh": "Refresh",
        "tools_copy_ps": "Copy Script",
        "tools_install_now": "Install Missing",
        "tools_col_name": "Tool",
        "tools_col_status": "Status",
        "tools_col_purpose": "Purpose",
        "tools_col_cmd": "Install Command / URL",
        "tools_installed": "Installed",
        "tools_missing": "Missing",
        "update_checking": "Checking for updates...",
        "update_latest": "You are running the latest version (v{ver}).",
        "update_available": "New version available: v{latest} (Current: v{current}). Click to download.",
        "update_offline": "Could not reach update server (offline or no release published yet).",
        "about_text": (
            "{app} v{ver}\n"
            "Developer: {author}\n"
            "Website: {web}\n"
            "License: MIT\n\n"
            "Hybrid maximum compression and .7z / SFX .exe packaging tool for video "
            "(strictly preserving resolution & FPS via AV1/HEVC), photos (JXL/AVIF/WebP/oxipng), and general files."
        ),
        "warn_no_inputs": "Please add at least one folder or file.",
        "warn_no_output": "Please select an output archive path for Archive/SFX mode.",
        "warn_missing_tools": "Missing tools required for this operation: {tools}.\nInstall them from the 'Tools & Setup' tab.",
        "report_saved": "Report saved: {path}",
        "desc_mode_sfx": "Self-extracting single .exe package (Media pre-compression + 7z LZMA2 Ultra).",
        "desc_mode_7z": "Smallest single .7z solid archive (Media pre-compression + 7z LZMA2 Ultra).",
        "desc_mode_opt": "Optimizes files in-place or to an output folder without archiving.",
        "desc_vcodec_hevc": "Fast high compression (45–65%). GPU (NVENC) accelerated, wide player support.",
        "desc_vcodec_av1": "Smallest video size (50–70%). Next-gen open codec (falls back to HEVC if unavailable).",
        "desc_vprof_lossless": "Visually indistinguishable quality; exact resolution & FPS preserved.",
        "desc_vprof_aggr": "Higher compression for smaller files; exact resolution & FPS still preserved.",
        "desc_img_auto": "Smart choice: JPEG → 100% lossless JXL, PNG/BMP/HEIC → AVIF/WebP.",
        "desc_img_jxl": "JPEG XL: Bit-exact reversible JPEG compression (-15–22%), modern format.",
        "desc_img_avif": "AVIF: Smallest photo size (-40–70%), HDR capable, royalty-free.",
        "desc_img_webp": "WebP: Fast and universally supported; lossless for PNG, -30–50% for JPEG.",
        "desc_img_keep": "Keeps original extension (lossless oxipng for PNG, optimized save for JPEG).",
        "auto_detect_video": "Auto-Select: Video detected → Video engine (HEVC/AV1) prioritized.",
        "auto_detect_image": "Auto-Select: Photo detected → Image engine (Auto: JXL/AVIF/WebP) prioritized.",
        "auto_detect_mixed": "Auto-Select: Mixed content ({v} video, {i} photo, {g} other) → Each type uses its best engine.",
        "auto_detect_general": "Auto-Select: General files detected → 7z LZMA2 Ultra / Zstd active.",
        "guide_html": """
        <div style="font-family:'Segoe UI',sans-serif; color:#E2E8F0; line-height:1.55;">
          <h2 style="color:#38BDF8; margin-top:0;">UltraZip v1.4.3 — Detailed User Guide</h2>
          <p>UltraZip shrinks videos, photos, and general files to the smallest possible size without sacrificing quality, and optionally packs everything into a single <b>.7z</b> archive or standalone self-extracting <b>.exe (SFX)</b>.</p>

          <div style="background:#0C4A6E; border-left:4px solid #38BDF8; padding:10px 14px; border-radius:6px; margin:12px 0;">
            <b style="color:#7DD3FC;">Tip (Maximum Video Compression):</b><br/>
            If you want the smallest possible video size (maximum compression over speed), uncheck <b>GPU Acceleration</b>; CPU <code>libx265</code> produces <b>10–20% smaller</b> files than GPU <code>NVENC</code> at the same visual quality.
          </div>

          <h3 style="color:#34D399;">1. Step-by-Step Workflow</h3>
          <ol>
            <li><b>Select Folders or Files:</b> Click <i>Add Folder</i> / <i>Add Files</i> or drag &amp; drop items into the list. UltraPack automatically detects content types (video, photo, mixed).</li>
            <li><b>Choose Output Mode:</b>
              <ul>
                <li><b>Self-Extracting .exe (SFX):</b> Ideal for sharing; recipients double-click to extract without installing any software.</li>
                <li><b>Single .7z Package (LZMA2 Ultra):</b> Delivers the smallest single-file archive.</li>
                <li><b>Optimize In-Place / Folder:</b> Compresses files directly without archiving.</li>
              </ul>
            </li>
            <li><b>Preview (Dry-Run) &amp; Start:</b> Use <i>Preview (Dry-Run)</i> to inspect the plan without touching any files, or click <i>Start</i> to run.</li>
            <li><b>Reports &amp; Logs:</b> Export savings as <i>JSON</i> or <i>CSV</i>, and review full details in <code>ultrapack.log</code>.</li>
          </ol>

          <h3 style="color:#34D399;">2. Codecs &amp; Formats</h3>
          <ul>
            <li><b>Video (HEVC / AV1):</b> Resolution and FPS are <b>strictly locked</b> and verified via <code>ffprobe</code>. If the output is not smaller, the original is kept.</li>
            <li><b>Photos (JXL / AVIF / WebP / oxipng):</b> <code>JPEG XL</code> shrinks existing JPEGs 100% bit-exact losslessly by 15–22%. <code>AVIF</code> achieves the smallest size. <code>HEIC</code> (Apple's HEVC-based photo format) is supported.</li>
            <li><b>General Files (7z LZMA2 Ultra / Zstd):</b> Documents, text, logs, and databases are compressed completely losslessly.</li>
          </ul>

          <h3 style="color:#34D399;">3. Safety Guarantees</h3>
          <ul>
            <li>All outputs are written to temporary files and verified before replacing originals.</li>
            <li>Corrupt or locked files never halt a batch; they are logged and skipped safely.</li>
          </ul>
          <p style="color:#94A3B8; font-size:12px;">Developer: <b>Erol Dizdar</b> — <a href="https://www.eroldizdar.tr" style="color:#38BDF8;">https://www.eroldizdar.tr</a> | MIT License</p>
        </div>
        """,
    },
}


class Translator:
    """Simple bilingual translator for TR and EN."""

    def __init__(self, lang: str = "TR") -> None:
        self.lang = lang.upper() if lang.upper() in TRANSLATIONS else "TR"

    def set_lang(self, lang: str) -> None:
        code = lang.upper()
        if code in TRANSLATIONS:
            self.lang = code

    def t(self, key: str, **kwargs: object) -> str:
        table = TRANSLATIONS.get(self.lang, TRANSLATIONS["TR"])
        text = table.get(key, TRANSLATIONS["EN"].get(key, key))
        if kwargs:
            try:
                return text.format(**kwargs)
            except Exception:
                return text
        return text


def format_bytes(num_bytes: int) -> str:
    """Format byte counts into human-readable units."""
    size = float(max(0, num_bytes))
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if size < 1024.0 or unit == "TB":
            if unit == "B":
                return f"{int(size)} B"
            return f"{size:.2f} {unit}"
        size /= 1024.0
    return f"{num_bytes} B"
