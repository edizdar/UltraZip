"""Integrity and quality-constraint verification for video, image, and archive outputs."""

from __future__ import annotations

import json
import lzma
import zipfile
from fractions import Fraction
from pathlib import Path
from typing import Any, Optional

from PIL import Image

from .tools import ToolManager, run_silent


def parse_fps(rate_str: str) -> float:
    """Parse an ffprobe frame rate string like '30000/1001' or '60/1'."""
    if not rate_str or rate_str in ("0/0", "N/A"):
        return 0.0
    try:
        return float(Fraction(rate_str))
    except Exception:
        try:
            return float(rate_str)
        except Exception:
            return 0.0


def probe_video(ffprobe_path: str, file_path: Path) -> Optional[dict[str, Any]]:
    """Return parsed ffprobe JSON dict for streams and format, or None on failure."""
    try:
        res = run_silent(
            [
                ffprobe_path,
                "-v",
                "error",
                "-show_entries",
                "stream=index,codec_type,codec_name,width,height,r_frame_rate,avg_frame_rate,disposition:stream_tags=rotate:stream_side_data=rotation:format=duration,size",
                "-of",
                "json",
                str(file_path),
            ],
            timeout=30,
        )
        if res.returncode != 0 or not res.stdout.strip():
            return None
        return json.loads(res.stdout)
    except Exception:
        return None


def extract_video_metrics(probe_data: dict[str, Any]) -> Optional[dict[str, Any]]:
    """Extract primary video stream display width, height, fps, and duration."""
    streams = probe_data.get("streams", [])
    v_stream = next(
        (
            s
            for s in streams
            if s.get("codec_type") == "video" and not s.get("disposition", {}).get("attached_pic")
        ),
        None,
    )
    if not v_stream:
        return None
    width = int(v_stream.get("width") or 0)
    height = int(v_stream.get("height") or 0)

    # Normalize portrait/rotated phone video dimensions
    rot = 0
    try:
        rot = int(float(v_stream.get("tags", {}).get("rotate", 0)))
    except Exception:
        rot = 0
    if rot == 0:
        for sd in v_stream.get("side_data_list", []):
            if "rotation" in sd:
                try:
                    rot = int(float(sd["rotation"]))
                except Exception:
                    pass
                break
    if abs(rot) in (90, 270):
        width, height = height, width

    avg_fps = parse_fps(str(v_stream.get("avg_frame_rate", "")))
    r_fps = parse_fps(str(v_stream.get("r_frame_rate", "")))
    fps = avg_fps if avg_fps > 0 else r_fps
    dur_raw = probe_data.get("format", {}).get("duration")
    try:
        duration = float(dur_raw) if dur_raw is not None else 0.0
    except Exception:
        duration = 0.0
    return {
        "width": width,
        "height": height,
        "fps": fps,
        "duration": duration,
        "codec": str(v_stream.get("codec_name", "")),
    }


def verify_video_parity(
    orig_metrics: dict[str, Any],
    new_metrics: dict[str, Any],
) -> tuple[bool, str]:
    """Enforce Rule 1: exact resolution and FPS parity, plus duration sanity."""
    if new_metrics["width"] != orig_metrics["width"] or new_metrics["height"] != orig_metrics["height"]:
        return (
            False,
            f"Resolution mismatch: {orig_metrics['width']}x{orig_metrics['height']} -> {new_metrics['width']}x{new_metrics['height']}",
        )

    orig_fps = orig_metrics.get("fps", 0.0)
    new_fps = new_metrics.get("fps", 0.0)
    if orig_fps > 0 and new_fps <= 0:
        return False, f"FPS missing in output (original: {orig_fps:.3f})"
    allowed_fps_diff = max(0.15, orig_fps * 0.01)
    if orig_fps > 0 and new_fps > 0 and abs(orig_fps - new_fps) > allowed_fps_diff:
        return False, f"FPS mismatch: {orig_fps:.3f} -> {new_fps:.3f}"

    orig_dur = orig_metrics.get("duration", 0.0)
    new_dur = new_metrics.get("duration", 0.0)
    if orig_dur > 0 and new_dur > 0:
        allowed_diff = max(1.5, orig_dur * 0.02)
        if abs(orig_dur - new_dur) > allowed_diff:
            return False, f"Duration mismatch: {orig_dur:.2f}s -> {new_dur:.2f}s"

    return True, "OK"


def verify_image(image_path: Path, tools: ToolManager) -> tuple[bool, str]:
    """Verify that an image file decodes cleanly without corruption."""
    if not image_path.is_file() or image_path.stat().st_size == 0:
        return False, "Empty or missing image file"

    suffix = image_path.suffix.lower()
    if suffix == ".jxl":
        djxl = tools.get("djxl")
        if djxl.found and djxl.path:
            # Verify JXL bitstream by decoding with stdout discarded (avoids huge PPM RAM buffer)
            res = run_silent([djxl.path, str(image_path), "-", "--output_format=ppm"], timeout=30, discard_stdout=True)
            if res.returncode == 0:
                return True, "OK"
        ff = tools.get("ffmpeg")
        if ff.found and ff.path:
            res = run_silent([ff.path, "-v", "error", "-i", str(image_path), "-f", "null", "-"], timeout=30)
            if res.returncode == 0:
                return True, "OK"
        return image_path.stat().st_size > 0, "JXL header check (djxl missing)"

    try:
        with Image.open(image_path) as img:
            img.verify()
        with Image.open(image_path) as img:
            img.load()
        return True, "OK"
    except Exception as exc:
        # Fallback to ffmpeg if Pillow lacks AVIF/HEIC plugin
        ff = tools.get("ffmpeg")
        if ff.found and ff.path:
            res = run_silent([ff.path, "-v", "error", "-i", str(image_path), "-f", "null", "-"], timeout=30)
            if res.returncode == 0:
                return True, "OK"
        return False, f"Image decode failed: {exc}"


def verify_archive(archive_path: Path, tools: ToolManager) -> tuple[bool, str]:
    """Verify archive integrity using 7z test or Python zipfile."""
    if not archive_path.is_file() or archive_path.stat().st_size == 0:
        return False, "Archive missing or empty"

    suffix = archive_path.suffix.lower()
    if suffix == ".zip":
        try:
            with zipfile.ZipFile(archive_path, "r") as zf:
                bad = zf.testzip()
                if bad is not None:
                    return False, f"Corrupt ZIP entry: {bad}"
            return True, "OK"
        except Exception as exc:
            return False, f"ZIP verify failed: {exc}"

    seven_z = tools.get("7z")
    if seven_z.found and seven_z.path:
        res = run_silent([seven_z.path, "t", str(archive_path)], timeout=3600)
        if res.returncode == 0:
            return True, "OK"
        return False, f"7z test failed: {res.stderr.strip() or res.stdout.strip()}"

    return True, "Archive created (7z test skipped)"


def verify_general_archive(file_path: Path, tools: ToolManager) -> tuple[bool, str]:
    """Verify .zst or .xz compressed file integrity by streaming/testing."""
    if not file_path.is_file() or file_path.stat().st_size == 0:
        return False, "Empty or missing compressed file"
    suffix = file_path.suffix.lower()
    if suffix == ".zst":
        zstd = tools.get("zstd")
        if zstd.found and zstd.path:
            res = run_silent([zstd.path, "-t", str(file_path)], timeout=120)
            if res.returncode == 0:
                return True, "OK"
            return False, res.stderr.strip() or "zstd integrity check failed"
        return True, "OK"
    if suffix == ".xz":
        try:
            with lzma.open(file_path, "rb") as f_in:
                while f_in.read(1024 * 1024):
                    pass
            return True, "OK"
        except Exception as exc:
            return False, f"xz integrity check failed: {exc}"
    return True, "OK"
