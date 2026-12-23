#!/usr/bin/env bash
set -euo pipefail

APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_DIR="$APP_DIR/.venv"

if [ -x "$VENV_DIR/bin/python3" ]; then
    PYTHON="$VENV_DIR/bin/python3"
elif command -v python3 >/dev/null 2>&1; then
    PYTHON="$(command -v python3)"
else
    echo "Error: python3 is required. Run ./install_linux.sh first." >&2
    exit 1
fi

if ! "$PYTHON" -c "import PySide6, PIL" >/dev/null 2>&1; then
    echo "Setting up Python virtual environment for UltraZip..."
    python3 -m venv "$VENV_DIR"
    "$VENV_DIR/bin/pip" install --upgrade pip
    "$VENV_DIR/bin/pip" install -r "$APP_DIR/requirements.txt"
    PYTHON="$VENV_DIR/bin/python3"
fi

exec "$PYTHON" "$APP_DIR/main.py" "$@"
