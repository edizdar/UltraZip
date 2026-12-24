"""Hybrid .7z Ultra / SFX .exe packager and archive extractor."""

from __future__ import annotations

import lzma
import os
import shutil
import threading
import uuid
import zipfile
from pathlib import Path
from typing import Optional

from .constants import TEMP_PREFIX
from .tools import ToolManager, run_silent
from .verifier import verify_archive


SFX_MAX_BYTES = 3_900 * 1024 * 1024  # ~3.81 GiB safety margin below Windows 4 GB PE limit


class HybridPackager:
    """Packs a staged directory tree into a .7z LZMA2 Ultra archive, SFX .exe, or ZIP LZMA fallback."""

    def __init__(self, tools: ToolManager) -> None:
        self.tools = tools

    def build_package(
        self,
        staging_dir: Path,
        output_file: Path,
        sfx: bool = False,
        cancel_event: Optional[threading.Event] = None,
        pause_event: Optional[threading.Event] = None,
        large_sfx_mode: str = "auto_7z",
    ) -> tuple[bool, str, Path]:
        """Create .7z or SFX .exe from staging_dir. Returns (ok, message, final_path)."""
        output_file.parent.mkdir(parents=True, exist_ok=True)
        seven_z = self.tools.get("7z")
        sfx_mod = self.tools.get("7z.sfx")

        if seven_z.found and seven_z.path:
            auto_downgraded = False
            split_sfx = False
            if sfx:
                if not (sfx_mod.found and sfx_mod.path):
                    return False, "7z.sfx not found; install 7-Zip to create SFX .exe", output_file
                staged_bytes = sum(f.stat().st_size for f in staging_dir.rglob("*") if f.is_file())
                if staged_bytes > SFX_MAX_BYTES:
                    if large_sfx_mode == "split_sfx":
                        split_sfx = True
                    else:
                        sfx = False
                        auto_downgraded = True
                        cand = output_file.with_suffix(".7z")
                        idx = 2
                        while cand.exists():
                            cand = output_file.parent / f"{output_file.stem}_{idx}.7z"
                            idx += 1
                        output_file = cand

            if split_sfx:
                if output_file.suffix.lower() != ".exe":
                    output_file = output_file.with_suffix(".exe")
                cmd = [
                    seven_z.path,
                    "a",
                    "-t7z",
                    "-m0=lzma2",
                    "-mx=9",
                    "-mfb=64",
                    "-md=64m",
                    "-ms=on",
                    "-y",
                    f"-sfx{sfx_mod.path}",
                    "-v3800m",
                    str(output_file),
                    ".",
                ]
                res = run_silent(
                    cmd,
                    timeout=7200,
                    cwd=staging_dir,
                    cancel_event=cancel_event,
                    pause_event=pause_event,
                )
                first_vol = output_file.with_suffix(".7z.001")
                if res.returncode != 0 or not output_file.is_file():
                    return False, res.stderr.strip() or res.stdout.strip() or "7z split SFX failed", output_file
                verify_target = first_vol if first_vol.is_file() else output_file
                ok, msg = verify_archive(verify_target, self.tools)
                if not ok:
                    return False, msg, output_file
                return True, "7z LZMA2 Ultra Split SFX (3.8 GB parts)", output_file

            if sfx and output_file.suffix.lower() != ".exe":
                output_file = output_file.with_suffix(".exe")
            elif not sfx and output_file.suffix.lower() != ".7z":
                output_file = output_file.with_suffix(".7z")

            tmp_archive = output_file.parent / f"{TEMP_PREFIX}{uuid.uuid4().hex[:8]}_{output_file.name}"

            cmd = [
                seven_z.path,
                "a",
                "-t7z",
                "-m0=lzma2",
                "-mx=9",
                "-mfb=64",
                "-md=64m",
                "-ms=on",
                "-y",
            ]
            if sfx and sfx_mod.path:
                cmd.append(f"-sfx{sfx_mod.path}")
            cmd.extend([str(tmp_archive), "."])

            res = run_silent(
                cmd,
                timeout=7200,
                cwd=staging_dir,
                cancel_event=cancel_event,
                pause_event=pause_event,
            )
            if res.returncode != 0 or not tmp_archive.is_file():
                if tmp_archive.exists():
                    tmp_archive.unlink()
                return False, res.stderr.strip() or res.stdout.strip() or "7z packing failed", output_file

            ok, msg = verify_archive(tmp_archive, self.tools)
            if not ok:
                tmp_archive.unlink()
                return False, msg, output_file

            os.replace(str(tmp_archive), str(output_file))
            label = "7z LZMA2 Ultra"
            if sfx:
                label += " SFX"
            elif auto_downgraded:
                label += " (auto .7z: >4 GB Windows SFX limit)"
            return True, label, output_file

        # Fallback: Python ZIP_LZMA when 7z is not installed (cannot build SFX .exe)
        if sfx:
            return False, "7z.exe and 7z.sfx are required for SFX .exe packaging", output_file

        if output_file.suffix.lower() != ".zip":
            output_file = output_file.with_suffix(".zip")

        tmp_zip = output_file.parent / f"{TEMP_PREFIX}{uuid.uuid4().hex[:8]}_{output_file.name}"

        try:
            with zipfile.ZipFile(tmp_zip, "w", compression=zipfile.ZIP_LZMA, compresslevel=9) as zf:
                for root, _, files in os.walk(staging_dir):
                    for fname in files:
                        fpath = Path(root) / fname
                        rel = fpath.relative_to(staging_dir)
                        zf.write(fpath, arcname=str(rel))

            ok, msg = verify_archive(tmp_zip, self.tools)
            if not ok:
                tmp_zip.unlink()
                return False, msg, output_file

            os.replace(str(tmp_zip), str(output_file))
            return True, "ZIP LZMA (7z missing fallback)", output_file
        except Exception as exc:
            if tmp_zip.exists():
                tmp_zip.unlink()
            return False, str(exc), output_file

    def extract(self, archive_path: Path, dest_dir: Path) -> tuple[bool, str]:
        """Extract .7z, .exe (SFX), .zip, or .xz/.zst files safely."""
        if not archive_path.is_file():
            return False, f"Archive not found: {archive_path}"

        dest_dir.mkdir(parents=True, exist_ok=True)
        suffix = archive_path.suffix.lower()

        if suffix == ".zip":
            try:
                base_dest = dest_dir.resolve()
                with zipfile.ZipFile(archive_path, "r") as zf:
                    for member in zf.infolist():
                        target = (base_dest / member.filename).resolve()
                        if target != base_dest and base_dest not in target.parents:
                            return False, f"Unsafe ZIP entry path blocked: {member.filename}"
                    zf.extractall(base_dest)
                return True, "OK"
            except Exception as exc:
                return False, str(exc)

        if suffix == ".xz":
            try:
                out_file = dest_dir / archive_path.stem
                with lzma.open(archive_path, "rb") as f_in, open(out_file, "wb") as f_out:
                    shutil.copyfileobj(f_in, f_out, length=1024 * 1024)
                return True, "OK"
            except Exception as exc:
                return False, str(exc)

        if suffix == ".zst":
            zstd = self.tools.get("zstd")
            if not (zstd.found and zstd.path):
                return False, "zstd.exe required to extract .zst"
            out_file = dest_dir / archive_path.stem
            res = run_silent([zstd.path, "-d", "-f", str(archive_path), "-o", str(out_file)], timeout=600)
            return (res.returncode == 0), (res.stderr.strip() or "OK")

        seven_z = self.tools.get("7z")
        if seven_z.found and seven_z.path:
            res = run_silent([seven_z.path, "x", str(archive_path), f"-o{dest_dir}", "-y"], timeout=7200)
            if res.returncode == 0:
                return True, "OK"
            return False, res.stderr.strip() or res.stdout.strip() or "7z extract failed"

        return False, "7z.exe is required to extract this archive format"
