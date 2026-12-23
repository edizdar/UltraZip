"""ED App Store catalog fetching and direct GitHub release downloader."""

from __future__ import annotations

import json
import os
import threading
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Optional

from .constants import GITHUB_OWNER, VERSION

ProgressFn = Callable[[int, int], None]


@dataclass
class StoreApp:
    """Metadata for an app shown in the ED App Store."""

    repo: str
    name: str
    description: str
    platform: str
    repo_url: str
    release_url: str = ""
    version: str = ""
    is_current_app: bool = False


def infer_platform(name: str, description: str, language: str = "") -> str:
    """Infer target platform badge text from repository metadata."""
    hay = f"{name} {description} {language}".lower()
    if "chrome" in hay or "extension" in hay or "eklenti" in hay or "whatsapp web" in hay:
        return "Chrome"
    has_win = "windows" in hay or "win64" in hay or "wpf" in hay or "winforms" in hay or ".net" in hay
    has_and = "android" in hay
    if has_win and has_and:
        return "Windows / Android"
    if has_and:
        return "Android / TV"
    if "linux" in hay and not has_win:
        return "Linux"
    return "Windows"


DEFAULT_STORE_APPS: list[StoreApp] = [
    StoreApp(
        repo="UltraZip",
        name="UltraZip",
        description="Video, fotoğraf ve genel dosyalar için hibrit maksimum sıkıştırma ve SFX .exe / Linux paketleme aracı.",
        platform="Windows / Linux",
        repo_url="https://github.com/edizdar/UltraZip",
        release_url="https://github.com/edizdar/UltraZip/releases/latest",
        version=f"v{VERSION}",
        is_current_app=True,
    ),
    StoreApp(
        repo="MediaViewer",
        name="Media Viewer",
        description="Windows ve Android için hızlı, sade, açık kaynak Fotoğraf ve Video Görüntüleyici.",
        platform="Windows / Android",
        repo_url="https://github.com/edizdar/MediaViewer",
        release_url="https://github.com/edizdar/MediaViewer/releases/latest",
        version="v1.6.0",
    ),
    StoreApp(
        repo="ED-Browser",
        name="ED Browser",
        description="Hafif, sıfır telemetrili, anlık VPN + Kill Switch ve Dikey Sekmeli Windows tarayıcısı.",
        platform="Windows",
        repo_url="https://github.com/edizdar/ED-Browser",
        release_url="https://github.com/edizdar/ED-Browser/releases/latest",
        version="v5.4.6",
    ),
    StoreApp(
        repo="TopluVideoKesici",
        name="Toplu Video Kesici",
        description="Canlı önizlemeli, kayıpsız tekli ve toplu video kesme aracı (Avidemux + FFmpeg).",
        platform="Windows",
        repo_url="https://github.com/edizdar/TopluVideoKesici",
        release_url="https://github.com/edizdar/TopluVideoKesici/releases/latest",
        version="v1.1.2",
    ),
    StoreApp(
        repo="TeleDisk",
        name="TeleDisk",
        description="Telegram hesabınızı uçtan uca AES-256 şifreli Windows sanal diskine dönüştüren araç.",
        platform="Windows",
        repo_url="https://github.com/edizdar/TeleDisk",
        release_url="https://github.com/edizdar/TeleDisk/releases/latest",
        version="v1.0.18",
    ),
    StoreApp(
        repo="Duplicate-File-Cleaner",
        name="Duplicate File Cleaner",
        description="Yinelenen dosyaları hızlı ve güvenli biçimde bulan ve temizleyen açık kaynak araç.",
        platform="Windows",
        repo_url="https://github.com/edizdar/Duplicate-File-Cleaner",
        release_url="https://github.com/edizdar/Duplicate-File-Cleaner/releases/latest",
        version="v1.1.0",
    ),
    StoreApp(
        repo="CleanSweep",
        name="CleanSweep",
        description="Açık kaynak, sürücüsüz program kaldırıcı, derin kalıntı temizleyici ve sistem bakım aracı.",
        platform="Windows",
        repo_url="https://github.com/edizdar/CleanSweep",
        release_url="https://github.com/edizdar/CleanSweep/releases/latest",
        version="v0.8.0",
    ),
    StoreApp(
        repo="winutil-tr",
        name="WinUtil Türkçe",
        description="Windows 10/11 için 240+ uygulama kurulumu, ince ayarlar ve sistem bakım merkezi.",
        platform="Windows",
        repo_url="https://github.com/edizdar/winutil-tr",
        release_url="https://github.com/edizdar/winutil-tr/releases/latest",
        version="v2.5",
    ),
    StoreApp(
        repo="M3U-Studio",
        name="M3U Studio Pro",
        description="Modern, hızlı ve taşınabilir IPTV M3U / M3U8 / Enigma2 oynatma listesi düzenleyici.",
        platform="Windows",
        repo_url="https://github.com/edizdar/M3U-Studio",
        release_url="https://github.com/edizdar/M3U-Studio/releases/latest",
        version="v1.0.0",
    ),
    StoreApp(
        repo="video-to-frames",
        name="Video to Frames",
        description="Videolardan yüksek kaliteli kare ve fotoğraf çıkarma masaüstü uygulaması.",
        platform="Windows",
        repo_url="https://github.com/edizdar/video-to-frames",
        release_url="https://github.com/edizdar/video-to-frames/releases/latest",
        version="v1.0.0",
    ),
    StoreApp(
        repo="S26-Virtual-Android-Emulator",
        name="S26 Virtual Android",
        description="Windows için %100 Türkçe, reklamsız Samsung Galaxy S26 sanal Android uygulaması.",
        platform="Windows / Android",
        repo_url="https://github.com/edizdar/S26-Virtual-Android-Emulator",
        release_url="https://github.com/edizdar/S26-Virtual-Android-Emulator/releases/latest",
        version="v1.1.0",
    ),
    StoreApp(
        repo="BulutIPTV",
        name="BulutIPTV",
        description="Bulut videolarını (Telegram, Yandex Disk, Drive vb.) canlı IPTV M3U akışına dönüştürücü.",
        platform="Windows",
        repo_url="https://github.com/edizdar/BulutIPTV",
        release_url="https://github.com/edizdar/BulutIPTV/releases/latest",
        version="v1.2.0",
    ),
    StoreApp(
        repo="NetScope",
        name="NetScope",
        description="Gerçek zamanlı Windows ağ trafiği, imza doğrulama, güvenlik duvarı ve LAN analiz aracı.",
        platform="Windows",
        repo_url="https://github.com/edizdar/NetScope",
        release_url="https://github.com/edizdar/NetScope/releases",
        version="",
    ),
    StoreApp(
        repo="SS-IPTV",
        name="SS IPTV",
        description="Android TV için güncellenmiş, uygulama içi güncelleyicili modern IPTV oynatıcı.",
        platform="Android / TV",
        repo_url="https://github.com/edizdar/SS-IPTV",
        release_url="https://github.com/edizdar/SS-IPTV/releases/latest",
        version="v1.3.0",
    ),
    StoreApp(
        repo="DizdarDosya",
        name="Dizdar Dosya",
        description="Android TV, Google TV ve Android Box için kumanda odaklı hafif dosya yöneticisi.",
        platform="Android / TV",
        repo_url="https://github.com/edizdar/DizdarDosya",
        release_url="https://github.com/edizdar/DizdarDosya/releases/latest",
        version="v1.0.0",
    ),
    StoreApp(
        repo="Dizdar-DNS",
        name="Dizdar DNS",
        description="Android TV ve Android 9+ cihazlar için kumanda odaklı Özel DNS (DoT) yöneticisi.",
        platform="Android / TV",
        repo_url="https://github.com/edizdar/Dizdar-DNS",
        release_url="https://github.com/edizdar/Dizdar-DNS/releases/latest",
        version="v1.0.0",
    ),
    StoreApp(
        repo="sismo-radar",
        name="Sismo Radar",
        description="AFAD, Kandilli, USGS ve EMSC kaynaklı anlık deprem takip ve sesli uyarı uygulaması.",
        platform="Windows / Android",
        repo_url="https://github.com/edizdar/sismo-radar",
        release_url="https://github.com/edizdar/sismo-radar/releases/latest",
        version="v2.0",
    ),
    StoreApp(
        repo="whatsapp-web-ed-plus",
        name="WhatsApp Web ED Plus",
        description="%100 yerel, gizlilik, durum indirme, ses hızı ve ekran kilidi Chrome eklentisi.",
        platform="Chrome",
        repo_url="https://github.com/edizdar/whatsapp-web-ed-plus",
        release_url="https://github.com/edizdar/whatsapp-web-ed-plus/releases/latest",
        version="v1.0.1",
    ),
    StoreApp(
        repo="ED-Stream-Player",
        name="ED Stream Player",
        description="Video akışlarını yakalayan, filtreleyen ve MP4/HLS indiren Chrome eklentisi.",
        platform="Chrome",
        repo_url="https://github.com/edizdar/ED-Stream-Player",
        release_url="https://github.com/edizdar/ED-Stream-Player/releases/latest",
        version="v1.0.0",
    ),
    StoreApp(
        repo="dizdar-linux-builder",
        name="Dizdar Linux Builder",
        description="Debian 12 tabanlı, Windows 11 görünümlü hafif Türkçe Linux ISO oluşturucu.",
        platform="Linux",
        repo_url="https://github.com/edizdar/dizdar-linux-builder",
        release_url="https://github.com/edizdar/dizdar-linux-builder/releases",
        version="",
    ),
    StoreApp(
        repo="KeepNotes",
        name="KeepNotes",
        description="Hızlı ve sade not tutma uygulaması.",
        platform="Windows",
        repo_url="https://github.com/edizdar/KeepNotes",
        release_url="https://github.com/edizdar/KeepNotes/releases/latest",
        version="",
    ),
]


def _request_json(url: str, timeout: float = 8.0) -> Any:
    req = urllib.request.Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": f"UltraZip/{VERSION}",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8", errors="replace"))


def fetch_store_apps(owner: str = GITHUB_OWNER, timeout: float = 8.0) -> tuple[list[StoreApp], bool]:
    """Fetch public repositories from GitHub. Returns (apps, is_live)."""
    url = f"https://api.github.com/users/{owner}/repos?per_page=100&sort=updated"
    fallback_versions = {a.repo.lower(): a.version for a in DEFAULT_STORE_APPS}
    fallback_names = {a.repo.lower(): a.name for a in DEFAULT_STORE_APPS}
    try:
        data = _request_json(url, timeout=timeout)
        if not isinstance(data, list) or not data:
            return list(DEFAULT_STORE_APPS), False

        apps: list[StoreApp] = []
        for item in data:
            if not isinstance(item, dict):
                continue
            if item.get("fork") or item.get("archived"):
                continue
            repo_name = str(item.get("name") or "").strip()
            if not repo_name:
                continue
            html_url = str(item.get("html_url") or f"https://github.com/{owner}/{repo_name}")
            desc = str(item.get("description") or "").strip()
            lang = str(item.get("language") or "")
            key = repo_name.lower()
            apps.append(
                StoreApp(
                    repo=repo_name,
                    name=fallback_names.get(key, repo_name.replace("-", " ")),
                    description=desc,
                    platform=infer_platform(repo_name, desc, lang),
                    repo_url=html_url,
                    release_url=f"{html_url}/releases/latest",
                    version=fallback_versions.get(key, ""),
                    is_current_app=(key in ("ultrapack", "ultrazip")),
                )
            )
        if not apps:
            return list(DEFAULT_STORE_APPS), False
        apps.sort(key=lambda a: (0 if a.is_current_app else 1))
        return apps, True
    except Exception:
        return list(DEFAULT_STORE_APPS), False


def pick_best_asset(assets: list[dict[str, Any]]) -> Optional[dict[str, Any]]:
    """Choose the best downloadable binary asset from a GitHub release."""
    if not assets:
        return None
    preferred_exts = (".exe", ".msi", ".msix", ".apk", ".zip")
    for ext in preferred_exts:
        for asset in assets:
            name = str(asset.get("name") or "").lower()
            if name.endswith(ext) and asset.get("browser_download_url"):
                return asset
    for asset in assets:
        if asset.get("browser_download_url"):
            return asset
    return None


def fetch_latest_release(repo: str, owner: str = GITHUB_OWNER, timeout: float = 8.0) -> dict[str, Any]:
    """Fetch latest GitHub release info and best binary asset for a repository."""
    url = f"https://api.github.com/repos/{owner}/{repo}/releases/latest"
    fallback_url = f"https://github.com/{owner}/{repo}/releases"
    try:
        data = _request_json(url, timeout=timeout)
        if not isinstance(data, dict):
            return {"found": False, "release_url": fallback_url}
        tag = str(data.get("tag_name") or "").strip()
        release_url = str(data.get("html_url") or fallback_url)
        assets = data.get("assets") if isinstance(data.get("assets"), list) else []
        best = pick_best_asset(assets)
        if not best:
            return {"found": False, "tag": tag, "release_url": release_url}
        return {
            "found": True,
            "tag": tag,
            "release_url": release_url,
            "download_url": str(best.get("browser_download_url") or ""),
            "asset_name": str(best.get("name") or f"{repo}.bin"),
            "asset_size": int(best.get("size") or 0),
        }
    except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError, ValueError, OSError):
        return {"found": False, "release_url": fallback_url}


def download_release_file(
    url: str,
    dest_path: Path,
    progress_cb: Optional[ProgressFn] = None,
    cancel_event: Optional[threading.Event] = None,
    timeout: float = 30.0,
) -> tuple[bool, str]:
    """Download a release asset atomically to dest_path."""
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = dest_path.with_suffix(dest_path.suffix + ".part")
    try:
        req = urllib.request.Request(url, headers={"User-Agent": f"UltraZip/{VERSION}"})
        with urllib.request.urlopen(req, timeout=timeout) as resp, open(tmp_path, "wb") as out:
            total = int(resp.headers.get("Content-Length") or 0)
            downloaded = 0
            while True:
                if cancel_event is not None and cancel_event.is_set():
                    out.close()
                    if tmp_path.exists():
                        tmp_path.unlink()
                    return False, "Cancelled"
                chunk = resp.read(65536)
                if not chunk:
                    break
                out.write(chunk)
                downloaded += len(chunk)
                if progress_cb is not None:
                    progress_cb(downloaded, total)
        os.replace(str(tmp_path), str(dest_path))
        return True, str(dest_path)
    except Exception as exc:
        try:
            if tmp_path.exists():
                tmp_path.unlink()
        except OSError:
            pass
        return False, str(exc)
