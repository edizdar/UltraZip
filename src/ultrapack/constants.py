"""Application-wide constants and file type classifications."""

import sys
from pathlib import Path

APP_NAME = "UltraZip"
VERSION = "1.4.2"
AUTHOR = "Erol Dizdar"
WEBSITE = "https://www.eroldizdar.tr"
GITHUB_OWNER = "edizdar"
GITHUB_REPO = "edizdar/UltraZip"
RELEASES_API_URL = f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest"
RELEASES_PAGE_URL = f"https://github.com/{GITHUB_REPO}/releases"
APP_USER_MODEL_ID = "ErolDizdar.UltraZip.1.4.2"

ROOT_DIR = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent.parent.parent
BUNDLE_DIR = Path(getattr(sys, "_MEIPASS", ROOT_DIR)) if getattr(sys, "frozen", False) else ROOT_DIR
ASSETS_DIR = BUNDLE_DIR / "assets"
BIN_DIR = BUNDLE_DIR / "bin"

VIDEO_EXTENSIONS = {
    ".mp4", ".mkv", ".mov", ".avi", ".webm", ".m4v", ".mts", ".m2ts", ".flv", ".wmv", ".ts"
}
IMAGE_EXTENSIONS = {
    ".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff", ".webp", ".gif", ".heic", ".avif", ".jxl"
}
ALREADY_COMPRESSED_EXTENSIONS = {
    ".zip", ".7z", ".rar", ".gz", ".xz", ".zst", ".bz2", ".mp3", ".aac", ".opus",
    ".ogg", ".flac", ".docx", ".xlsx", ".pptx", ".apk", ".ipa", ".jar", ".woff2",
    ".exe", ".msi", ".msix",
}

TEMP_PREFIX = ".ultrapack_tmp_"
LOG_FILENAME = "ultrapack.log"
