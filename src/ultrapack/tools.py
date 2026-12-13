"""External tool detection, subprocess helpers, and installation guidance."""

from __future__ import annotations

import os
import shutil
import subprocess
import threading
import time
from pathlib import Path
from typing import Optional

from .constants import BIN_DIR
from .models import ToolInfo

CREATE_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def run_silent(
    cmd: list[str],
    timeout: Optional[int] = None,
    cwd: Optional[Path] = None,
    cancel_event: Optional[threading.Event] = None,
    discard_stdout: bool = False,
) -> subprocess.CompletedProcess[str]:
    """Run a subprocess without flashing a console window, supporting cancellation."""
    kwargs: dict[str, object] = {
        "stdout": subprocess.DEVNULL if discard_stdout else subprocess.PIPE,
        "stderr": subprocess.PIPE,
        "text": True,
        "encoding": "utf-8",
        "errors": "replace",
    }
    if CREATE_NO_WINDOW:
        kwargs["creationflags"] = CREATE_NO_WINDOW
    if cwd is not None:
        kwargs["cwd"] = str(cwd)

    if cancel_event is None:
        if timeout is not None:
            kwargs["timeout"] = timeout
        return subprocess.run(cmd, **kwargs)  # type: ignore[arg-type]

    proc = subprocess.Popen(cmd, **kwargs)  # type: ignore[arg-type]
    deadline = (time.monotonic() + timeout) if timeout is not None else None
    try:
        while proc.poll() is None:
            if cancel_event.is_set():
                proc.terminate()
                try:
                    proc.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    proc.kill()
                stdout_data, stderr_data = proc.communicate()
                return subprocess.CompletedProcess(
                    cmd, -1, stdout_data or "", (stderr_data or "") + "\nCancelled"
                )
            if deadline is not None and time.monotonic() > deadline:
                proc.kill()
                proc.communicate()
                raise subprocess.TimeoutExpired(cmd, timeout or 0)
            time.sleep(0.15)
        stdout_data, stderr_data = proc.communicate()
        return subprocess.CompletedProcess(cmd, proc.returncode, stdout_data or "", stderr_data or "")
    except Exception:
        if proc.poll() is None:
            proc.kill()
            proc.communicate()
        raise


class ToolManager:
    """Detects external compression tools and reports setup instructions."""

    TOOL_SPECS = [
        {
            "name": "ffmpeg",
            "exe": "ffmpeg.exe" if os.name == "nt" else "ffmpeg",
            "required_for": "Video AV1/HEVC & Audio/WebP/AVIF",
            "install_cmd": "winget install --id Gyan.FFmpeg -e",
            "download_url": "https://www.gyan.dev/ffmpeg/builds/",
        },
        {
            "name": "ffprobe",
            "exe": "ffprobe.exe" if os.name == "nt" else "ffprobe",
            "required_for": "Video FPS/Resolution Verification",
            "install_cmd": "winget install --id Gyan.FFmpeg -e",
            "download_url": "https://www.gyan.dev/ffmpeg/builds/",
        },
        {
            "name": "7z",
            "exe": "7z.exe" if os.name == "nt" else "7z",
            "required_for": ".7z LZMA2 Ultra Archive & Extract",
            "install_cmd": "winget install --id 7zip.7zip -e",
            "download_url": "https://www.7-zip.org/download.html",
        },
        {
            "name": "7z.sfx",
            "exe": "7z.sfx",
            "required_for": "Self-Extracting .exe (SFX)",
            "install_cmd": "winget install --id 7zip.7zip -e",
            "download_url": "https://www.7-zip.org/download.html",
        },
        {
            "name": "cjxl",
            "exe": "cjxl.exe" if os.name == "nt" else "cjxl",
            "required_for": "Lossless JPEG -> JPEG XL (-20%)",
            "install_cmd": "https://github.com/libjxl/libjxl/releases",
            "download_url": "https://github.com/libjxl/libjxl/releases",
        },
        {
            "name": "djxl",
            "exe": "djxl.exe" if os.name == "nt" else "djxl",
            "required_for": "JPEG XL Verification & Reconstruction",
            "install_cmd": "https://github.com/libjxl/libjxl/releases",
            "download_url": "https://github.com/libjxl/libjxl/releases",
        },
        {
            "name": "avifenc",
            "exe": "avifenc.exe" if os.name == "nt" else "avifenc",
            "required_for": "AVIF Image Encoding",
            "install_cmd": "https://github.com/AOMediaCodec/libavif/releases",
            "download_url": "https://github.com/AOMediaCodec/libavif/releases",
        },
        {
            "name": "oxipng",
            "exe": "oxipng.exe" if os.name == "nt" else "oxipng",
            "required_for": "Lossless PNG Optimization",
            "install_cmd": "winget install --id shssoichiro.oxipng -e",
            "download_url": "https://github.com/shssoichiro/oxipng/releases",
        },
        {
            "name": "zstd",
            "exe": "zstd.exe" if os.name == "nt" else "zstd",
            "required_for": "Ultra-Fast Lossless General Files",
            "install_cmd": "winget install --id Facebook.Zstandard -e",
            "download_url": "https://github.com/facebook/zstd/releases",
        },
    ]

    def __init__(self) -> None:
        self._cache: dict[str, ToolInfo] = {}
        self._encoders_cache: Optional[set[str]] = None
        self.refresh()

    def _find_binary(self, exe_name: str) -> Optional[str]:
        # 1. Local bin directory
        local_candidate = BIN_DIR / exe_name
        if local_candidate.is_file():
            return str(local_candidate)

        # 2. System PATH
        found = shutil.which(exe_name)
        if found:
            return found

        # 3. Common Windows install directories
        if os.name == "nt":
            common_dirs = [
                Path(r"C:\Program Files\7-Zip"),
                Path(r"C:\Program Files (x86)\7-Zip"),
                Path(r"C:\ffmpeg\bin"),
                Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft" / "WinGet" / "Links",
            ]
            for d in common_dirs:
                candidate = d / exe_name
                if candidate.is_file():
                    return str(candidate)

            winget_pkgs = Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft" / "WinGet" / "Packages"
            if winget_pkgs.is_dir():
                for pattern in (f"*/{exe_name}", f"*/*/{exe_name}", f"*/*/*/{exe_name}"):
                    for match in winget_pkgs.glob(pattern):
                        if match.is_file():
                            return str(match)
        return None

    def refresh(self) -> dict[str, ToolInfo]:
        self._cache.clear()
        self._encoders_cache = None
        for spec in self.TOOL_SPECS:
            path = self._find_binary(spec["exe"])
            self._cache[spec["name"]] = ToolInfo(
                name=spec["name"],
                found=path is not None,
                path=path,
                required_for=spec["required_for"],
                install_cmd=spec["install_cmd"],
                download_url=spec["download_url"],
            )
        return dict(self._cache)

    def get(self, name: str) -> ToolInfo:
        return self._cache.get(name, ToolInfo(name=name, found=False))

    def all_tools(self) -> list[ToolInfo]:
        return list(self._cache.values())

    def missing_tools(self) -> list[ToolInfo]:
        return [t for t in self._cache.values() if not t.found]

    def get_ffmpeg_encoders(self) -> set[str]:
        if self._encoders_cache is not None:
            return self._encoders_cache
        encoders: set[str] = set()
        ff = self.get("ffmpeg")
        if ff.found and ff.path:
            try:
                res = run_silent([ff.path, "-hide_banner", "-encoders"], timeout=10)
                for line in res.stdout.splitlines():
                    parts = line.strip().split()
                    if len(parts) >= 2 and len(parts[0]) == 6:
                        encoders.add(parts[1])
            except Exception:
                pass
        self._encoders_cache = encoders
        return encoders
