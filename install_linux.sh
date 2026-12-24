#!/usr/bin/env bash
set -euo pipefail

APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
echo "=== UltraZip v1.4.3 Linux Installer ==="

if command -v apt-get >/dev/null 2>&1; then
    echo "Detected apt-get; installing system packages..."
    sudo apt-get update
    sudo apt-get install -y python3 python3-venv python3-pip ffmpeg p7zip-full zstd libjxl-tools libavif-bin oxipng || true
elif command -v dnf >/dev/null 2>&1; then
    echo "Detected dnf; installing system packages..."
    sudo dnf install -y python3 python3-pip ffmpeg p7zip p7zip-plugins zstd libjxl-utils libavif-tools oxipng || true
elif command -v pacman >/dev/null 2>&1; then
    echo "Detected pacman; installing system packages..."
    sudo pacman -S --needed --noconfirm python ffmpeg 7zip zstd libjxl libavif oxipng || true
else
    echo "Please install ffmpeg, 7z/p7zip, zstd, cjxl/djxl, avifenc, oxipng, and python3 manually."
fi

chmod +x "$APP_DIR/ultrazip.sh" "$APP_DIR/build_linux.sh" 2>/dev/null || true

VENV_DIR="$APP_DIR/.venv"
python3 -m venv "$VENV_DIR"
"$VENV_DIR/bin/pip" install --upgrade pip
"$VENV_DIR/bin/pip" install -r "$APP_DIR/requirements.txt"

mkdir -p "$HOME/.local/bin" "$HOME/.local/share/applications"
ln -sf "$APP_DIR/ultrazip.sh" "$HOME/.local/bin/ultrazip"

cat > "$HOME/.local/share/applications/ultrazip.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=UltraZip
Comment=Hybrid Maximum Compression & Packaging Tool
Exec=$APP_DIR/ultrazip.sh
Icon=$APP_DIR/assets/icon.png
Terminal=false
Categories=Utility;Archiving;Compression;
EOF

echo ""
echo "UltraZip v1.4.3 installed!"
echo "Launch from your application menu or run: ultrazip (or $APP_DIR/ultrazip.sh)"
