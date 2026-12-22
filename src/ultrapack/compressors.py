"""Media and general file compressors with atomic temp writes, verification, and strict size guards."""

from __future__ import annotations

import lzma
import os
import shutil
import threading
import uuid
from pathlib import Path
from typing import Optional

from PIL import Image

from .constants import ALREADY_COMPRESSED_EXTENSIONS, TEMP_PREFIX
from .models import (
    CompressionConfig,
    FileResult,
    FileStatus,
    ImageFormat,
    VideoCodec,
    VideoProfile,
)
from .tools import ToolManager, run_silent
from .verifier import (
    extract_video_metrics,
    probe_video,
    verify_general_archive,
    verify_image,
    verify_video_parity,
)


def _make_temp_path(target_dir: Path, suffix: str) -> Path:
    return target_dir / f"{TEMP_PREFIX}{uuid.uuid4().hex[:10]}{suffix}"


def _safe_unlink(path: Optional[Path]) -> None:
    if path is not None:
        try:
            if path.exists():
                path.unlink()
        except Exception:
            pass


def _resolve_non_colliding_dest(source: Path, dest_dir: Path, filename: str) -> Path:
    """Return a destination path that never overwrites a different existing file."""
    candidate = dest_dir / filename
    try:
        if not candidate.exists() or candidate.resolve() == source.resolve():
            return candidate
    except OSError:
        return candidate

    stem = candidate.stem
    suffix = candidate.suffix
    src_tag = source.suffix.lstrip(".").lower()
    if src_tag:
        tagged = dest_dir / f"{stem}_{src_tag}{suffix}"
        if not tagged.exists():
            return tagged

    idx = 1
    while True:
        numbered = dest_dir / f"{stem} ({idx}){suffix}"
        if not numbered.exists():
            return numbered
        idx += 1


def _finalize_output(
    source: Path,
    tmp_out: Path,
    final_dest: Path,
    in_place: bool,
    remove_source_on_ext_change: bool,
) -> Path:
    """Atomically move verified temp file to final_dest without pre-unlinking."""
    final_dest.parent.mkdir(parents=True, exist_ok=True)
    os.replace(str(tmp_out), str(final_dest))
    if in_place and remove_source_on_ext_change and source.resolve() != final_dest.resolve():
        _safe_unlink(source)
    return final_dest


class VideoCompressor:
    """Compresses video files while strictly locking resolution and FPS (Rule 1)."""

    def __init__(self, tools: ToolManager) -> None:
        self.tools = tools

    def _candidate_encoders(self, cfg: CompressionConfig) -> list[tuple[str, list[str]]]:
        encoders = self.tools.get_ffmpeg_encoders()
        aggressive = cfg.video_profile == VideoProfile.AGGRESSIVE
        candidates: list[tuple[str, list[str]]] = []

        if cfg.video_codec == VideoCodec.AV1:
            if cfg.use_gpu and "av1_nvenc" in encoders:
                cq = "32" if aggressive else "26"
                candidates.append(("av1_nvenc", ["-c:v", "av1_nvenc", "-preset", "p6", "-rc", "vbr", "-cq", cq, "-b:v", "0"]))
            if "libsvtav1" in encoders:
                crf = "30" if aggressive else "24"
                candidates.append(("libsvtav1", ["-c:v", "libsvtav1", "-crf", crf, "-preset", "6", "-svtav1-params", "tune=0"]))

        if cfg.use_gpu and "hevc_nvenc" in encoders:
            cq = "34" if aggressive else "28"
            candidates.append(("hevc_nvenc", ["-c:v", "hevc_nvenc", "-preset", "p6", "-rc", "vbr", "-cq", cq, "-b:v", "0"]))
        if cfg.use_gpu and "hevc_qsv" in encoders:
            q = "28" if aggressive else "22"
            candidates.append(("hevc_qsv", ["-c:v", "hevc_qsv", "-global_quality", q]))

        crf = "27" if aggressive else "22"
        candidates.append(("libx265", ["-c:v", "libx265", "-crf", crf, "-preset", "medium"]))
        return candidates

    def compress(
        self,
        source: Path,
        dest_dir: Path,
        cfg: CompressionConfig,
        in_place: bool,
        cancel_event: Optional[threading.Event] = None,
        pause_event: Optional[threading.Event] = None,
    ) -> FileResult:
        orig_size = source.stat().st_size
        ff = self.tools.get("ffmpeg")
        fp = self.tools.get("ffprobe")
        if not (ff.found and ff.path and fp.found and fp.path):
            return FileResult(
                source=source,
                output=None,
                category="video",
                status=FileStatus.SKIPPED,
                original_size=orig_size,
                final_size=orig_size,
                method="skipped",
                message="ffmpeg/ffprobe missing",
            )

        probe_in = probe_video(fp.path, source)
        if not probe_in:
            return FileResult(
                source=source,
                output=None,
                category="video",
                status=FileStatus.FAILED,
                original_size=orig_size,
                final_size=orig_size,
                method="ffprobe",
                message="Corrupt or unreadable video stream",
            )

        orig_metrics = extract_video_metrics(probe_in)
        if not orig_metrics or orig_metrics["width"] <= 0 or orig_metrics["height"] <= 0:
            return FileResult(
                source=source,
                output=None,
                category="video",
                status=FileStatus.FAILED,
                original_size=orig_size,
                final_size=orig_size,
                method="ffprobe",
                message="No valid video stream found",
            )

        candidates = self._candidate_encoders(cfg)
        target_ext = ".mp4" if cfg.convert_modern else source.suffix.lower()
        if target_ext not in (".mp4", ".mkv", ".mov", ".webm"):
            target_ext = ".mp4"
        if target_ext == ".webm":
            target_ext = ".mp4"

        audio_args = ["-c:a", "libopus", "-b:a", "96k"] if cfg.reencode_audio else ["-c:a", "copy"]
        dest_dir.mkdir(parents=True, exist_ok=True)
        tmp_out = _make_temp_path(dest_dir, target_ext)
        is_mp4_family = target_ext in (".mp4", ".mov")

        try:
            encoder_name = candidates[-1][0]
            last_err = "ffmpeg encode failed"
            encoded_ok = False
            any_not_smaller = False

            for cand_name, video_args in candidates:
                if cancel_event and cancel_event.is_set():
                    last_err = "Cancelled"
                    break
                _safe_unlink(tmp_out)
                encoder_name = cand_name
                extra_v = ["-tag:v", "hvc1"] if (is_mp4_family and ("hevc" in cand_name or "x265" in cand_name)) else []
                sub_args = ["-sn"] if is_mp4_family else ["-map", "0:s?", "-c:s", "copy"]
                container_args = ["-movflags", "+faststart"] if is_mp4_family else []
                cmd = [
                    ff.path,
                    "-y",
                    "-hide_banner",
                    "-loglevel",
                    "error",
                    "-i",
                    str(source),
                    "-map",
                    "0:V:0",
                    "-map",
                    "0:a?",
                    "-fps_mode",
                    "passthrough",
                    *video_args,
                    *extra_v,
                    *audio_args,
                    *sub_args,
                    *container_args,
                    str(tmp_out),
                ]
                res = run_silent(cmd, timeout=7200, cancel_event=cancel_event, pause_event=pause_event)
                if res.returncode == 0 and tmp_out.is_file() and tmp_out.stat().st_size > 0:
                    if tmp_out.stat().st_size < orig_size:
                        encoded_ok = True
                        break
                    any_not_smaller = True
                    last_err = "Output not smaller; kept original"
                else:
                    last_err = res.stderr.strip() or f"{cand_name} encode failed"

            if not encoded_ok:
                status = FileStatus.KEPT_ORIGINAL if any_not_smaller else FileStatus.FAILED
                return FileResult(
                    source=source,
                    output=source if (status == FileStatus.KEPT_ORIGINAL and in_place) else None,
                    category="video",
                    status=status,
                    original_size=orig_size,
                    final_size=orig_size,
                    method=encoder_name,
                    message="Output not smaller; kept original" if any_not_smaller else last_err,
                )

            new_size = tmp_out.stat().st_size

            probe_out = probe_video(fp.path, tmp_out)
            if not probe_out:
                return FileResult(
                    source=source,
                    output=None,
                    category="video",
                    status=FileStatus.FAILED,
                    original_size=orig_size,
                    final_size=orig_size,
                    method=encoder_name,
                    message="Encoded video failed ffprobe verification",
                )

            new_metrics = extract_video_metrics(probe_out)
            if not new_metrics:
                return FileResult(
                    source=source,
                    output=None,
                    category="video",
                    status=FileStatus.FAILED,
                    original_size=orig_size,
                    final_size=orig_size,
                    method=encoder_name,
                    message="Encoded video missing stream metrics",
                )

            ok, reason = verify_video_parity(orig_metrics, new_metrics)
            if not ok:
                return FileResult(
                    source=source,
                    output=None,
                    category="video",
                    status=FileStatus.FAILED,
                    original_size=orig_size,
                    final_size=orig_size,
                    method=encoder_name,
                    message=f"Rule 1 verification failed: {reason}",
                )

            final_dest = _resolve_non_colliding_dest(source, dest_dir, f"{source.stem}{target_ext}")
            _finalize_output(
                source=source,
                tmp_out=tmp_out,
                final_dest=final_dest,
                in_place=in_place,
                remove_source_on_ext_change=cfg.convert_modern,
            )
            return FileResult(
                source=source,
                output=final_dest,
                category="video",
                status=FileStatus.COMPRESSED,
                original_size=orig_size,
                final_size=new_size,
                method=f"{encoder_name} ({orig_metrics['width']}x{orig_metrics['height']}@{orig_metrics['fps']:.2f}fps)",
                message="OK",
            )
        finally:
            _safe_unlink(tmp_out)


class ImageCompressor:
    """Compresses photos/images using JXL, AVIF, WebP, oxipng, or Pillow with strict size guard."""

    def __init__(self, tools: ToolManager) -> None:
        self.tools = tools

    def _choose_target(self, suffix: str, cfg: CompressionConfig) -> tuple[str, str]:
        """Return (method, target_ext) based on config and installed tools."""
        if not cfg.convert_modern or cfg.image_format == ImageFormat.KEEP:
            if suffix == ".png" and self.tools.get("oxipng").found:
                return "oxipng", ".png"
            return "pillow_lossless", suffix

        fmt = cfg.image_format
        if suffix == ".gif":
            return "pillow_webp", ".webp"
        if suffix in (".avif", ".jxl"):
            return "skip_modern", suffix

        if fmt == ImageFormat.AUTO:
            if suffix in (".jpg", ".jpeg") and self.tools.get("cjxl").found:
                return "cjxl_lossless", ".jxl"
            if self.tools.get("avifenc").found and suffix in (".jpg", ".jpeg", ".png"):
                return "avifenc", ".avif"
            if self.tools.get("cjxl").found and suffix in (".png",):
                return "cjxl", ".jxl"
            if self.tools.get("avifenc").found and suffix in (".bmp", ".tif", ".tiff"):
                return "avifenc", ".avif"
            return "pillow_webp", ".webp"

        if fmt == ImageFormat.JXL:
            if self.tools.get("cjxl").found and suffix in (".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff"):
                method = "cjxl_lossless" if suffix in (".jpg", ".jpeg") else "cjxl"
                return method, ".jxl"
            return "pillow_webp", ".webp"

        if fmt == ImageFormat.AVIF:
            if self.tools.get("avifenc").found and suffix in (".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff"):
                return "avifenc", ".avif"
            if self.tools.get("ffmpeg").found:
                return "ffmpeg_avif", ".avif"
            return "pillow_webp", ".webp"

        if fmt == ImageFormat.WEBP:
            return "pillow_webp", ".webp"

        return "pillow_lossless", suffix

    def compress(
        self,
        source: Path,
        dest_dir: Path,
        cfg: CompressionConfig,
        in_place: bool,
    ) -> FileResult:
        orig_size = source.stat().st_size
        suffix = source.suffix.lower()

        # Validate readable source image first (Rule 3)
        ok_src, err_src = verify_image(source, self.tools)
        if not ok_src:
            return FileResult(
                source=source,
                output=None,
                category="image",
                status=FileStatus.FAILED,
                original_size=orig_size,
                final_size=orig_size,
                method="verify",
                message=err_src,
            )

        method, target_ext = self._choose_target(suffix, cfg)
        if method == "skip_modern":
            return FileResult(
                source=source,
                output=source if in_place else None,
                category="image",
                status=FileStatus.SKIPPED,
                original_size=orig_size,
                final_size=orig_size,
                method=method,
                message="Already modern format",
            )

        # Preserve animated GIF/WebP safely (don't strip frames)
        if suffix in (".gif", ".webp"):
            try:
                with Image.open(source) as anim_check:
                    if getattr(anim_check, "is_animated", False):
                        return FileResult(
                            source=source,
                            output=source if in_place else None,
                            category="image",
                            status=FileStatus.SKIPPED,
                            original_size=orig_size,
                            final_size=orig_size,
                            method="skip_animated",
                            message="Animated image preserved",
                        )
            except Exception:
                pass

        dest_dir.mkdir(parents=True, exist_ok=True)

        # Detect actual format in case a file has a misleading extension (e.g. WebP saved as .png/.jpeg)
        actual_fmt = ""
        try:
            with Image.open(source) as fmt_img:
                actual_fmt = (fmt_img.format or "").upper()
        except Exception:
            actual_fmt = ""

        if method == "cjxl_lossless" and actual_fmt and actual_fmt != "JPEG":
            if self.tools.get("avifenc").found:
                method = "avifenc"
                target_ext = ".avif"
            else:
                method = "pillow_webp"
                target_ext = ".webp"

        tmp_out = _make_temp_path(dest_dir, target_ext)
        tmp_png: Optional[Path] = None

        try:
            # avifenc / cjxl only accept real jpg/png natively; convert other/misnamed formats to temp PNG first
            encode_src = source
            needs_png_conv = method in ("avifenc", "cjxl") and (
                suffix not in (".jpg", ".jpeg", ".png")
                or (actual_fmt and actual_fmt not in ("JPEG", "PNG"))
            )
            if needs_png_conv:
                tmp_png = _make_temp_path(dest_dir, ".png")
                with Image.open(source) as img:
                    conv = img.convert("RGBA" if "A" in img.getbands() else "RGB")
                    conv.save(tmp_png, format="PNG")
                    conv.close()
                encode_src = tmp_png

            if method in ("cjxl_lossless", "cjxl"):
                cjxl = self.tools.get("cjxl")
                args = [cjxl.path or "cjxl", str(encode_src), str(tmp_out)]
                if method == "cjxl_lossless":
                    args.extend(["--lossless_jpeg=1", "-e", "7"])
                else:
                    args.extend(["-q", "90", "-e", "7"])
                res = run_silent(args, timeout=180)
                if res.returncode != 0 or not tmp_out.is_file():
                    raise RuntimeError(res.stderr.strip() or "cjxl failed")

            elif method == "avifenc":
                avifenc = self.tools.get("avifenc")
                res = run_silent(
                    [avifenc.path or "avifenc", "-q", "75", "-s", "4", str(encode_src), str(tmp_out)],
                    timeout=180,
                )
                if res.returncode != 0 or not tmp_out.is_file():
                    raise RuntimeError(res.stderr.strip() or "avifenc failed")

            elif method == "ffmpeg_avif":
                ff = self.tools.get("ffmpeg")
                res = run_silent(
                    [ff.path or "ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(source), "-c:v", "libaom-av1", "-still-picture", "1", "-crf", "28", str(tmp_out)],
                    timeout=180,
                )
                if res.returncode != 0 or not tmp_out.is_file():
                    raise RuntimeError(res.stderr.strip() or "ffmpeg avif failed")

            elif method == "oxipng":
                shutil.copy2(source, tmp_out)
                oxipng = self.tools.get("oxipng")
                res = run_silent([oxipng.path or "oxipng", "-o", "4", "--strip", "safe", str(tmp_out)], timeout=180)
                if res.returncode != 0:
                    raise RuntimeError(res.stderr.strip() or "oxipng failed")

            elif method == "pillow_webp":
                with Image.open(source) as img:
                    exif = img.info.get("exif")
                    icc = img.info.get("icc_profile")
                    save_kwargs: dict[str, object] = {
                        "format": "WEBP",
                        "quality": 90,
                        "method": 6,
                    }
                    if suffix == ".png":
                        save_kwargs["lossless"] = True
                    if exif:
                        save_kwargs["exif"] = exif
                    if icc:
                        save_kwargs["icc_profile"] = icc
                    if img.mode not in ("RGB", "RGBA"):
                        converted = img.convert("RGBA" if "A" in img.getbands() else "RGB")
                        converted.save(tmp_out, **save_kwargs)
                        converted.close()
                    else:
                        img.save(tmp_out, **save_kwargs)

            else:
                # pillow_lossless keeping same extension and metadata
                with Image.open(source) as img:
                    save_kwargs = {"optimize": True}
                    if "exif" in img.info:
                        save_kwargs["exif"] = img.info["exif"]
                    if "icc_profile" in img.info:
                        save_kwargs["icc_profile"] = img.info["icc_profile"]
                    if suffix in (".jpg", ".jpeg"):
                        save_kwargs["quality"] = "keep"
                    img.save(tmp_out, **save_kwargs)

            if not tmp_out.is_file() or tmp_out.stat().st_size == 0:
                raise RuntimeError("Empty output image")

            new_size = tmp_out.stat().st_size
            if new_size >= orig_size:
                return FileResult(
                    source=source,
                    output=source if in_place else None,
                    category="image",
                    status=FileStatus.KEPT_ORIGINAL,
                    original_size=orig_size,
                    final_size=orig_size,
                    method=method,
                    message="Output not smaller; kept original",
                )

            ok_out, err_out = verify_image(tmp_out, self.tools)
            if not ok_out:
                return FileResult(
                    source=source,
                    output=None,
                    category="image",
                    status=FileStatus.FAILED,
                    original_size=orig_size,
                    final_size=orig_size,
                    method=method,
                    message=f"Output verification failed: {err_out}",
                )

            final_dest = _resolve_non_colliding_dest(source, dest_dir, f"{source.stem}{target_ext}")
            _finalize_output(
                source=source,
                tmp_out=tmp_out,
                final_dest=final_dest,
                in_place=in_place,
                remove_source_on_ext_change=cfg.convert_modern,
            )
            return FileResult(
                source=source,
                output=final_dest,
                category="image",
                status=FileStatus.COMPRESSED,
                original_size=orig_size,
                final_size=new_size,
                method=method,
                message="OK",
            )
        except Exception as exc:
            return FileResult(
                source=source,
                output=None,
                category="image",
                status=FileStatus.FAILED,
                original_size=orig_size,
                final_size=orig_size,
                method=method,
                message=str(exc),
            )
        finally:
            _safe_unlink(tmp_out)
            _safe_unlink(tmp_png)


class GeneralCompressor:
    """Lossless compression for non-media files using zstd or Python lzma."""

    def __init__(self, tools: ToolManager) -> None:
        self.tools = tools

    def compress(
        self,
        source: Path,
        dest_dir: Path,
        in_place: bool,
    ) -> FileResult:
        orig_size = source.stat().st_size
        suffix = source.suffix.lower()
        if suffix in ALREADY_COMPRESSED_EXTENSIONS or orig_size < 128:
            return FileResult(
                source=source,
                output=source if in_place else None,
                category="general",
                status=FileStatus.SKIPPED,
                original_size=orig_size,
                final_size=orig_size,
                method="skip_incompressible",
                message="Already compressed or too small",
            )

        zstd = self.tools.get("zstd")
        dest_dir.mkdir(parents=True, exist_ok=True)
        if zstd.found and zstd.path:
            tmp_out = _make_temp_path(dest_dir, ".zst")
            method = "zstd -19"
            target_ext = f"{source.name}.zst"
        else:
            tmp_out = _make_temp_path(dest_dir, ".xz")
            method = "lzma_xz"
            target_ext = f"{source.name}.xz"

        try:
            if zstd.found and zstd.path:
                res = run_silent([zstd.path, "-19", "-q", "-f", str(source), "-o", str(tmp_out)], timeout=300)
                if res.returncode != 0 or not tmp_out.is_file():
                    raise RuntimeError(res.stderr.strip() or "zstd failed")
            else:
                with open(source, "rb") as f_in, lzma.open(tmp_out, "wb", preset=9) as f_out:
                    shutil.copyfileobj(f_in, f_out, length=1024 * 1024)

            new_size = tmp_out.stat().st_size
            if new_size >= orig_size or new_size == 0:
                return FileResult(
                    source=source,
                    output=source if in_place else None,
                    category="general",
                    status=FileStatus.KEPT_ORIGINAL,
                    original_size=orig_size,
                    final_size=orig_size,
                    method=method,
                    message="Output not smaller; kept original",
                )

            ok_gen, err_gen = verify_general_archive(tmp_out, self.tools)
            if not ok_gen:
                return FileResult(
                    source=source,
                    output=None,
                    category="general",
                    status=FileStatus.FAILED,
                    original_size=orig_size,
                    final_size=orig_size,
                    method=method,
                    message=err_gen,
                )

            final_dest = _resolve_non_colliding_dest(source, dest_dir, target_ext)
            _finalize_output(
                source=source,
                tmp_out=tmp_out,
                final_dest=final_dest,
                in_place=in_place,
                remove_source_on_ext_change=True,
            )
            return FileResult(
                source=source,
                output=final_dest,
                category="general",
                status=FileStatus.COMPRESSED,
                original_size=orig_size,
                final_size=new_size,
                method=method,
                message="OK",
            )
        except Exception as exc:
            return FileResult(
                source=source,
                output=None,
                category="general",
                status=FileStatus.FAILED,
                original_size=orig_size,
                final_size=orig_size,
                method=method,
                message=str(exc),
            )
        finally:
            _safe_unlink(tmp_out)
