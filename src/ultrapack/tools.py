"""External tool detection, subprocess helpers, and installation guidance."""

from __future__ import annotations

import ctypes
import os
import shutil
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Optional

from .constants import BIN_DIR, VERSION
from .models import ToolInfo


def _ensure_persistent_bin_dir() -> Path:
    """Copy bundled Windows binaries out of PyInstaller temp _MEI dir into %LOCALAPPDATA%\\UltraZip\\bin."""
    if getattr(sys, "frozen", False) and os.name == "nt" and BIN_DIR.is_dir():
        base = Path(os.environ.get("LOCALAPPDATA") or (Path.home() / "AppData" / "Local"))
        persist = base / "UltraZip" / "bin" / f"v{VERSION}"
        try:
            persist.mkdir(parents=True, exist_ok=True)
            copied = 0
            for src in BIN_DIR.iterdir():
                if not src.is_file():
                    continue
                dst = persist / src.name
                if not dst.is_file() or dst.stat().st_size != src.stat().st_size:
                    shutil.copy2(src, dst)
                copied += 1
            if copied > 0:
                return persist
        except OSError:
            pass
    return BIN_DIR

CREATE_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def _suspend_process(proc: subprocess.Popen[str]) -> bool:
    """Suspend a running process (Windows NtSuspendProcess or POSIX SIGSTOP)."""
    if os.name == "nt":
        try:
            ret = ctypes.windll.ntdll.NtSuspendProcess(int(proc._handle))  # type: ignore[attr-defined]
            return ret == 0
        except Exception:
            return False
    if os.name == "posix":
        try:
            os.kill(proc.pid, signal.SIGSTOP)
            return True
        except Exception:
            return False
    return False


def _resume_process(proc: subprocess.Popen[str]) -> None:
    """Resume a suspended process (Windows NtResumeProcess or POSIX SIGCONT)."""
    if os.name == "nt":
        try:
            ctypes.windll.ntdll.NtResumeProcess(int(proc._handle))  # type: ignore[attr-defined]
        except Exception:
            pass
    elif os.name == "posix":
        try:
            os.kill(proc.pid, signal.SIGCONT)
        except Exception:
            pass


def run_silent(
    cmd: list[str],
    timeout: Optional[int] = None,
    cwd: Optional[Path] = None,
    cancel_event: Optional[threading.Event] = None,
    pause_event: Optional[threading.Event] = None,
    discard_stdout: bool = False,
) -> subprocess.CompletedProcess[str]:
    """Run a subprocess without flashing a console window, supporting pause, cancel, and safe pipe draining."""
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

    if cancel_event is None and pause_event is None:
        if timeout is not None:
            kwargs["timeout"] = timeout
        return subprocess.run(cmd, **kwargs)  # type: ignore[arg-type]

    proc = subprocess.Popen(cmd, **kwargs)  # type: ignore[arg-type]
    stdout_chunks: list[str] = []
    stderr_chunks: list[str] = []

    def _drain(stream, sink: list[str]) -> None:
        if stream is None:
            return
        try:
            data = stream.read()
            if data:
                sink.append(data)
        except Exception:
            pass
        finally:
            try:
                stream.close()
            except Exception:
                pass

    t_out: Optional[threading.Thread] = None
    if not discard_stdout and proc.stdout is not None:
        t_out = threading.Thread(target=_drain, args=(proc.stdout, stdout_chunks), daemon=True)
        t_out.start()
    t_err = threading.Thread(target=_drain, args=(proc.stderr, stderr_chunks), daemon=True)
    t_err.start()

    def _join_readers(wait_s: float = 5.0) -> tuple[str, str]:
        if t_out is not None:
            t_out.join(timeout=wait_s)
        t_err.join(timeout=wait_s)
        return "".join(stdout_chunks), "".join(stderr_chunks)

    deadline = (time.monotonic() + timeout) if timeout is not None else None
    is_suspended = False
    pause_started = 0.0
    try:
        while proc.poll() is None:
            if cancel_event is not None and cancel_event.is_set():
                if is_suspended:
                    _resume_process(proc)
                    is_suspended = False
                proc.terminate()
                try:
                    proc.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    proc.kill()
                stdout_data, stderr_data = _join_readers(wait_s=2.0)
                return subprocess.CompletedProcess(
                    cmd, -1, stdout_data, stderr_data + "\nCancelled"
                )
            if pause_event is not None and pause_event.is_set():
                if not is_suspended:
                    _suspend_process(proc)
                    is_suspended = True
                    pause_started = time.monotonic()
                time.sleep(0.1)
                continue
            elif is_suspended:
                _resume_process(proc)
                is_suspended = False
                if deadline is not None:
                    deadline += time.monotonic() - pause_started

            if deadline is not None and time.monotonic() > deadline:
                proc.kill()
                _join_readers(wait_s=2.0)
                raise subprocess.TimeoutExpired(cmd, timeout or 0)
            time.sleep(0.1)
        stdout_data, stderr_data = _join_readers(wait_s=5.0)
        return subprocess.CompletedProcess(cmd, proc.returncode, stdout_data, stderr_data)
    except Exception:
        if is_suspended:
            _resume_process(proc)
        if proc.poll() is None:
            proc.kill()
            _join_readers(wait_s=2.0)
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
        self._bin_dir = _ensure_persistent_bin_dir()
        self._cache: dict[str, ToolInfo] = {}
        self._encoders_cache: Optional[set[str]] = None
        self.refresh()

    def _find_binary(self, exe_name: str) -> Optional[str]:
        # 1. Persistent extracted bin directory (immune to %TEMP% cleaners)
        persist_candidate = self._bin_dir / exe_name
        if persist_candidate.is_file():
            return str(persist_candidate)

        # 2. Local bundle bin directory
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
        else:
            if exe_name == "7z":
                found_zz = shutil.which("7zz")
                if found_zz:
                    return found_zz
            elif exe_name == "7z.sfx":
                for sfx_cand in (
                    Path("/usr/lib/p7zip/7zCon.sfx"),
                    Path("/usr/lib/7zip/7zCon.sfx"),
                    Path("/usr/lib/p7zip/7z.sfx"),
                ):
                    if sfx_cand.is_file():
                        return str(sfx_cand)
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
        info = self._cache.get(name)
        if info is None:
            return ToolInfo(name=name, found=False)
        if info.found and info.path and not Path(info.path).is_file():
            # Self-heal if a cached binary path was deleted mid-run (e.g. temp cleaner)
            spec = next((s for s in self.TOOL_SPECS if s["name"] == name), None)
            if spec is not None:
                fresh = self._find_binary(spec["exe"])
                info = ToolInfo(
                    name=spec["name"],
                    found=fresh is not None,
                    path=fresh,
                    required_for=spec["required_for"],
                    install_cmd=spec["install_cmd"],
                    download_url=spec["download_url"],
                )
                self._cache[name] = info
        return info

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
