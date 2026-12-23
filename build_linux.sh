#!/usr/bin/env bash
set -euo pipefail

APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$APP_DIR"

python3 -m pip install --upgrade pyinstaller
python3 -m PyInstaller \
  --noconfirm \
  --clean \
  --onefile \
  --windowed \
  --name UltraZip-v1.4.2-linux-x64 \
  --icon "$APP_DIR/assets/icon.png" \
  --paths "$APP_DIR/src" \
  --add-data "$APP_DIR/assets:assets" \
  --distpath "$APP_DIR/dist" \
  --workpath "$APP_DIR/build" \
  --specpath "$APP_DIR" \
  "$APP_DIR/main.py"

echo ""
echo "Built standalone Linux binary: $APP_DIR/dist/UltraZip-v1.4.2-linux-x64"
