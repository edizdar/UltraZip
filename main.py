#!python3.10
"""Unified entry point for UltraPack (GUI by default, CLI when arguments are passed)."""

from __future__ import annotations

import ctypes
import importlib.util
import os
import shutil
import subprocess
import sys
import traceback
from pathlib import Path

ROOT_DIR = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent
BUNDLE_DIR = Path(getattr(sys, "_MEIPASS", ROOT_DIR)) if getattr(sys, "frozen", False) else ROOT_DIR
SRC_DIR = BUNDLE_DIR / "src"
CRASH_LOG = ROOT_DIR / "ultrapack_crash.log"

if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))


def _has_required_deps() -> bool:
    return (
        importlib.util.find_spec("PySide6") is not None
        and importlib.util.find_spec("PIL") is not None
    )


def _find_working_python() -> str | None:
    """Locate a Python interpreter that has both PySide6 and Pillow installed."""
    candidates: list[str] = []

    # 1. Local virtualenv if present
    for venv_name in (".venv", "venv"):
        venv_py = ROOT_DIR / venv_name / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        if venv_py.is_file():
            candidates.append(str(venv_py))

    # 2. PATH python
    which_py = shutil.which("python")
    if which_py:
        candidates.append(which_py)

    # 3. Common Windows Python 3.10-3.13 locations
    if os.name == "nt":
        local_app = Path(os.environ.get("LOCALAPPDATA", ""))
        for ver in ("Python310", "Python311", "Python312", "Python313"):
            p = local_app / "Programs" / "Python" / ver / "python.exe"
            if p.is_file():
                candidates.append(str(p))

    current = os.path.abspath(sys.executable).lower()
    seen: set[str] = set()
    for cand in candidates:
        norm = os.path.abspath(cand).lower()
        if norm == current or norm in seen:
            continue
        seen.add(norm)
        try:
            probe = subprocess.run(
                [cand, "-c", "import PySide6, PIL"],
                capture_output=True,
                timeout=8,
            )
            if probe.returncode == 0:
                return cand
        except Exception:
            continue
    return None


def _show_fatal_error(title: str, message: str, is_gui: bool) -> None:
    try:
        CRASH_LOG.write_text(message, encoding="utf-8")
    except Exception:
        pass
    if sys.stderr is not None:
        try:
            print(message, file=sys.stderr)
        except Exception:
            pass
    if is_gui and os.name == "nt":
        try:
            ctypes.windll.user32.MessageBoxW(None, message, title, 0x10)
        except Exception:
            pass


def main() -> int:
    is_gui = len(sys.argv) == 1 or "--gui" in sys.argv

    if not getattr(sys, "frozen", False) and not _has_required_deps():
        if os.environ.get("ULTRAPACK_REEXEC") != "1":
            alt_python = _find_working_python()
            if alt_python:
                env = os.environ.copy()
                env["ULTRAPACK_REEXEC"] = "1"
                return subprocess.call([alt_python, str(Path(__file__).resolve()), *sys.argv[1:]], env=env)
        _show_fatal_error(
            "UltraPack - Eksik Bağımlılık / Missing Dependencies",
            f"PySide6 ve/veya Pillow bulunamadı ({sys.executable}).\n"
            f"Kurulum için / To install:\n  python -m pip install -r \"{ROOT_DIR / 'requirements.txt'}\"",
            is_gui=is_gui,
        )
        return 1

    try:
        if is_gui:
            from ultrapack.gui import launch_gui

            return launch_gui()
        from ultrapack.cli import main as cli_main

        return cli_main()
    except Exception:
        tb = traceback.format_exc()
        _show_fatal_error("UltraPack - Kritik Hata / Fatal Error", tb, is_gui=is_gui)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
