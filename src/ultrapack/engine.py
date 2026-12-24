"""Core orchestration engine: discovery, dry-run planning, batch execution, logging, and reporting."""

from __future__ import annotations

import csv
import datetime
import json
import logging
import os
import shutil
import tempfile
import threading
from pathlib import Path
from typing import Callable, Optional

from .compressors import GeneralCompressor, ImageCompressor, VideoCompressor
from .constants import (
    ALREADY_COMPRESSED_EXTENSIONS,
    IMAGE_EXTENSIONS,
    LOG_FILENAME,
    TEMP_PREFIX,
    VIDEO_EXTENSIONS,
)
from .models import (
    BatchReport,
    CompressionConfig,
    FilePlan,
    FileResult,
    FileStatus,
    OutputMode,
)
from .packager import HybridPackager
from .tools import ToolManager

ProgressCallback = Callable[[int, int, str], None]


def classify_file(path: Path) -> str:
    ext = path.suffix.lower()
    if ext in VIDEO_EXTENSIONS:
        return "video"
    if ext in IMAGE_EXTENSIONS:
        return "image"
    if ext in ALREADY_COMPRESSED_EXTENSIONS:
        return "archive"
    return "general"


def input_base_name(path: Path) -> str:
    """Return the output archive base name derived from an input folder or file path."""
    if path.is_dir():
        name = path.name
    else:
        name = path.stem if path.suffix else path.name
    return name or path.drive.rstrip(":\\/") or "archive"


def resolve_unique_archive_path(
    output_dir: Path,
    base_name: str,
    ext: str,
    reserved: Optional[set[str]] = None,
) -> Path:
    """Return a non-colliding archive path in output_dir, appending _2, _3, ... if needed."""
    clean_ext = ext if ext.startswith(".") else f".{ext}"
    candidate = output_dir / f"{base_name}{clean_ext}"
    idx = 2
    while candidate.exists() or (reserved is not None and str(candidate).casefold() in reserved):
        candidate = output_dir / f"{base_name}_{idx}{clean_ext}"
        idx += 1
    if reserved is not None:
        reserved.add(str(candidate).casefold())
    return candidate


class CompressionEngine:
    """Orchestrates single-file and recursive batch compression and packaging."""

    def __init__(self, tools: Optional[ToolManager] = None) -> None:
        self.tools = tools or ToolManager()
        self.video_comp = VideoCompressor(self.tools)
        self.image_comp = ImageCompressor(self.tools)
        self.general_comp = GeneralCompressor(self.tools)
        self.packager = HybridPackager(self.tools)

    def discover_files(self, inputs: list[Path], recursive: bool = True) -> list[tuple[Path, Path]]:
        """Return list of (absolute_source_path, unique_relative_path_for_staging)."""
        discovered: list[tuple[Path, Path]] = []
        seen_src: set[Path] = set()
        used_rels: set[Path] = set()

        def _unique_rel(rel: Path) -> Path:
            if rel not in used_rels:
                used_rels.add(rel)
                return rel
            idx = 1
            while True:
                cand = rel.parent / f"{rel.stem}_{idx}{rel.suffix}"
                if cand not in used_rels:
                    used_rels.add(cand)
                    return cand
                idx += 1

        for item in inputs:
            try:
                p = item.resolve()
                if not p.exists():
                    continue
            except OSError:
                continue

            if p.is_file():
                if p.name.startswith(TEMP_PREFIX):
                    continue
                if p not in seen_src:
                    seen_src.add(p)
                    discovered.append((p, _unique_rel(Path(p.name))))
            elif p.is_dir():
                root_name = p.name or "root"
                for dirpath, dirnames, filenames in os.walk(p, onerror=lambda _e: None):
                    if not recursive:
                        dirnames.clear()
                    cur_dir = Path(dirpath)
                    for fname in filenames:
                        if fname.startswith(TEMP_PREFIX):
                            continue
                        child = cur_dir / fname
                        try:
                            rc = child.resolve()
                        except OSError:
                            continue
                        if rc not in seen_src:
                            seen_src.add(rc)
                            rel = Path(root_name) / rc.relative_to(p)
                            discovered.append((rc, _unique_rel(rel)))
        return discovered

    def _setup_logger(self, log_path: Path) -> tuple[logging.Logger, Path]:
        logger = logging.getLogger("ultrapack.batch")
        logger.setLevel(logging.INFO)
        for h in list(logger.handlers):
            h.close()
            logger.removeHandler(h)
        target_log = log_path
        try:
            target_log.parent.mkdir(parents=True, exist_ok=True)
            fh = logging.FileHandler(target_log, encoding="utf-8")
        except OSError:
            target_log = Path(tempfile.gettempdir()) / LOG_FILENAME
            fh = logging.FileHandler(target_log, encoding="utf-8")
        fh.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s"))
        logger.addHandler(fh)
        return logger, target_log

    def plan_dry_run(self, inputs: list[Path], cfg: CompressionConfig) -> BatchReport:
        """Scan inputs and produce a complete dry-run plan without modifying any file."""
        started = datetime.datetime.now().isoformat(timespec="seconds")
        items = self.discover_files(inputs, recursive=cfg.recursive)
        plans: list[FilePlan] = []
        results: list[FileResult] = []

        for src, rel in items:
            try:
                size = src.stat().st_size
            except Exception as exc:
                results.append(
                    FileResult(
                        source=src,
                        output=None,
                        category="unknown",
                        status=FileStatus.FAILED,
                        original_size=0,
                        final_size=0,
                        method="stat",
                        message=str(exc),
                    )
                )
                continue

            cat = classify_file(src)
            will_skip = False
            skip_reason = ""
            target_fmt = src.suffix.lower()
            action = "keep"

            if cat == "video":
                if not (self.tools.get("ffmpeg").found and self.tools.get("ffprobe").found):
                    will_skip = True
                    skip_reason = "ffmpeg/ffprobe missing"
                    action = "skip"
                else:
                    target_fmt = ".mp4" if cfg.convert_modern else src.suffix.lower()
                    action = f"video_{cfg.video_codec.value}_{cfg.video_profile.value}"
            elif cat == "image":
                _, target_fmt = self.image_comp._choose_target(src.suffix.lower(), cfg)
                action = f"image_{target_fmt.lstrip('.')}"
            elif cat == "archive":
                if cfg.mode == OutputMode.OPTIMIZE:
                    will_skip = True
                    skip_reason = "already compressed"
                    action = "skip"
                else:
                    action = "pack_lzma2"
            else:
                if cfg.mode in (OutputMode.ARCHIVE_7Z, OutputMode.SFX_EXE):
                    action = "pack_lzma2"
                elif cfg.compress_general_in_optimize:
                    target_fmt = ".zst" if self.tools.get("zstd").found else ".xz"
                    action = f"general_{target_fmt.lstrip('.')}"
                else:
                    will_skip = True
                    skip_reason = "general compression disabled"
                    action = "skip"

            plans.append(
                FilePlan(
                    source=src,
                    relative_path=rel,
                    category=cat,
                    original_size=size,
                    planned_action=action,
                    target_format=target_fmt,
                    will_skip=will_skip,
                    skip_reason=skip_reason,
                )
            )
            results.append(
                FileResult(
                    source=src,
                    output=None,
                    category=cat,
                    status=FileStatus.SKIPPED if will_skip else FileStatus.PLANNED,
                    original_size=size,
                    final_size=size,
                    method=action,
                    message=skip_reason or f"-> {target_fmt}",
                )
            )

        return BatchReport(
            mode=cfg.mode,
            dry_run=True,
            started_at=started,
            finished_at=datetime.datetime.now().isoformat(timespec="seconds"),
            plans=plans,
            results=results,
        )

    def _package_extension(self, cfg: CompressionConfig) -> str:
        if cfg.mode == OutputMode.SFX_EXE:
            return ".exe"
        return ".7z" if self.tools.get("7z").found else ".zip"

    def _process_file(
        self,
        src: Path,
        rel: Path,
        cfg: CompressionConfig,
        is_package_mode: bool,
        staging_dir: Optional[Path],
        cancel_event: Optional[threading.Event],
        logger: logging.Logger,
        pause_event: Optional[threading.Event] = None,
    ) -> FileResult:
        try:
            if is_package_mode and staging_dir is not None:
                dest_dir = (staging_dir / rel).parent
                in_place = False
            elif cfg.output_path and cfg.mode == OutputMode.OPTIMIZE and not cfg.in_place:
                dest_dir = (cfg.output_path / rel).parent
                in_place = False
            else:
                dest_dir = src.parent
                in_place = cfg.in_place

            cat = classify_file(src)
            if cat == "video":
                res = self.video_comp.compress(
                    src,
                    dest_dir,
                    cfg,
                    in_place=in_place,
                    cancel_event=cancel_event,
                    pause_event=pause_event,
                )
            elif cat == "image":
                res = self.image_comp.compress(src, dest_dir, cfg, in_place=in_place)
            elif cat == "archive":
                orig_size = src.stat().st_size
                if is_package_mode:
                    dest_dir.mkdir(parents=True, exist_ok=True)
                    target = dest_dir / src.name
                    shutil.copy2(src, target)
                    res = FileResult(
                        source=src,
                        output=target,
                        category="archive",
                        status=FileStatus.KEPT_ORIGINAL,
                        original_size=orig_size,
                        final_size=orig_size,
                        method="staged_raw",
                        message="Staged for 7z",
                    )
                else:
                    res = FileResult(
                        source=src,
                        output=src,
                        category="archive",
                        status=FileStatus.SKIPPED,
                        original_size=orig_size,
                        final_size=orig_size,
                        method="skip_archive",
                        message="Already compressed",
                    )
            else:
                if is_package_mode:
                    # Let 7z LZMA2 Ultra solid compression handle general files directly
                    orig_size = src.stat().st_size
                    dest_dir.mkdir(parents=True, exist_ok=True)
                    target = dest_dir / src.name
                    shutil.copy2(src, target)
                    res = FileResult(
                        source=src,
                        output=target,
                        category="general",
                        status=FileStatus.KEPT_ORIGINAL,
                        original_size=orig_size,
                        final_size=orig_size,
                        method="staged_for_lzma2",
                        message="Queued for solid LZMA2",
                    )
                elif cfg.compress_general_in_optimize:
                    res = self.general_comp.compress(src, dest_dir, in_place=in_place)
                else:
                    orig_size = src.stat().st_size
                    res = FileResult(
                        source=src,
                        output=src,
                        category="general",
                        status=FileStatus.SKIPPED,
                        original_size=orig_size,
                        final_size=orig_size,
                        method="skipped",
                        message="General compression disabled",
                    )

            # In package mode, always preserve original if not compressed (never drop FAILED files)
            if is_package_mode and staging_dir is not None and res.status in (
                FileStatus.KEPT_ORIGINAL,
                FileStatus.SKIPPED,
                FileStatus.FAILED,
            ):
                staged_target = staging_dir / rel
                try:
                    staged_target.parent.mkdir(parents=True, exist_ok=True)
                    if src.is_file() and not staged_target.exists():
                        shutil.copy2(src, staged_target)
                    if res.status == FileStatus.FAILED and staged_target.exists():
                        res.message = f"{res.message} (original preserved in package)"
                except OSError:
                    pass
            elif (
                cfg.mode == OutputMode.OPTIMIZE
                and not in_place
                and cfg.output_path is not None
                and res.status in (FileStatus.KEPT_ORIGINAL, FileStatus.SKIPPED)
            ):
                mirror_target = cfg.output_path / rel
                mirror_target.parent.mkdir(parents=True, exist_ok=True)
                if not mirror_target.exists():
                    shutil.copy2(src, mirror_target)
                res.output = mirror_target

            logger.info(
                "[%s] %s | %d -> %d | %s | %s",
                res.status.value,
                src,
                res.original_size,
                res.final_size,
                res.method,
                res.message,
            )
            return res
        except Exception as exc:
            # Rule 3: Never stop batch on corrupt/locked file; log and continue
            try:
                orig_size = src.stat().st_size if src.exists() else 0
            except Exception:
                orig_size = 0
            msg = str(exc)
            if is_package_mode and staging_dir is not None and src.is_file():
                staged_target = staging_dir / rel
                try:
                    staged_target.parent.mkdir(parents=True, exist_ok=True)
                    if not staged_target.exists():
                        shutil.copy2(src, staged_target)
                    if staged_target.exists():
                        msg = f"{msg} (original preserved in package)"
                except OSError:
                    pass
            err_res = FileResult(
                source=src,
                output=None,
                category=classify_file(src),
                status=FileStatus.FAILED,
                original_size=orig_size,
                final_size=orig_size,
                method="error",
                message=msg,
            )
            logger.error("[failed] %s | %s", src, exc)
            return err_res

    def _wait_if_paused(
        self,
        pause_event: Optional[threading.Event],
        cancel_event: Optional[threading.Event],
    ) -> None:
        """Block cooperatively while pause_event is set, waking immediately on cancel."""
        if pause_event is None:
            return
        while pause_event.is_set():
            if cancel_event and cancel_event.is_set():
                return
            threading.Event().wait(0.1)

    def run(
        self,
        inputs: list[Path],
        cfg: CompressionConfig,
        progress_cb: Optional[ProgressCallback] = None,
        cancel_event: Optional[threading.Event] = None,
        pause_event: Optional[threading.Event] = None,
    ) -> BatchReport:
        """Execute compression (and packaging if archive_7z/sfx_exe) with fault tolerance."""
        if cfg.dry_run:
            return self.plan_dry_run(inputs, cfg)

        started = datetime.datetime.now().isoformat(timespec="seconds")
        is_package_mode = cfg.mode in (OutputMode.ARCHIVE_7Z, OutputMode.SFX_EXE)

        # Discover inputs before creating the log file so ultrapack.log is never ingested
        groups: list[tuple[Path, list[tuple[Path, Path]]]] = []
        items: list[tuple[Path, Path]] = []
        if is_package_mode and cfg.separate_packages:
            unique_inputs: list[Path] = []
            seen_inputs: set[Path] = set()
            for item in inputs:
                try:
                    rp = item.resolve()
                except OSError:
                    continue
                if rp.exists() and rp not in seen_inputs:
                    seen_inputs.add(rp)
                    unique_inputs.append(rp)
            for inp in unique_inputs:
                group_items = self.discover_files([inp], recursive=cfg.recursive)
                if group_items:
                    groups.append((inp, group_items))
        else:
            items = self.discover_files(inputs, recursive=cfg.recursive)

        if cfg.log_file:
            log_path = cfg.log_file
        elif cfg.output_path and cfg.mode != OutputMode.OPTIMIZE:
            is_dir_out = cfg.output_path.is_dir() or (
                cfg.separate_packages and cfg.output_path.suffix.lower() not in (".7z", ".exe", ".zip")
            )
            log_path = (cfg.output_path / LOG_FILENAME) if is_dir_out else (cfg.output_path.parent / LOG_FILENAME)
        elif inputs:
            base = inputs[0] if inputs[0].is_dir() else inputs[0].parent
            log_path = base / LOG_FILENAME
        else:
            log_path = Path.cwd() / LOG_FILENAME

        logger, log_path = self._setup_logger(log_path)

        report = BatchReport(
            mode=cfg.mode,
            dry_run=False,
            started_at=started,
            log_path=log_path,
        )

        try:
            if is_package_mode and cfg.separate_packages:
                total = sum(len(g_items) for _, g_items in groups)
                logger.info(
                    "UltraPack started | mode=%s | separate=True | groups=%d | items=%d",
                    cfg.mode.value,
                    len(groups),
                    total,
                )

                out_dir: Optional[Path] = None
                if cfg.output_path is not None:
                    if cfg.output_path.suffix.lower() in (".7z", ".exe", ".zip") and not cfg.output_path.is_dir():
                        out_dir = cfg.output_path.parent
                    else:
                        out_dir = cfg.output_path

                ext = self._package_extension(cfg)
                reserved_outputs: set[str] = set()
                processed = 0

                for inp, group_items in groups:
                    self._wait_if_paused(pause_event, cancel_event)
                    if cancel_event and cancel_event.is_set():
                        report.cancelled = True
                        logger.warning("Cancelled by user at %d/%d", processed, total)
                        break

                    staging_dir = Path(tempfile.mkdtemp(prefix="ultrapack_stage_"))
                    try:
                        for src, rel in group_items:
                            self._wait_if_paused(pause_event, cancel_event)
                            if cancel_event and cancel_event.is_set():
                                report.cancelled = True
                                logger.warning("Cancelled by user at %d/%d", processed, total)
                                break
                            processed += 1
                            if progress_cb:
                                progress_cb(processed, total, src.name)
                            res = self._process_file(
                                src, rel, cfg, True, staging_dir, cancel_event, logger, pause_event=pause_event
                            )
                            report.results.append(res)

                        self._wait_if_paused(pause_event, cancel_event)
                        if not report.cancelled and not (cancel_event and cancel_event.is_set()):
                            target_dir = out_dir if out_dir is not None else inp.parent
                            out_file = resolve_unique_archive_path(
                                target_dir,
                                input_base_name(inp),
                                ext,
                                reserved=reserved_outputs,
                            )
                            if progress_cb:
                                progress_cb(processed, total, f"__PACKING__:{out_file.name}")
                            try:
                                ok_pkg, pkg_msg, final_pkg_path = self.packager.build_package(
                                    staging_dir=staging_dir,
                                    output_file=out_file,
                                    sfx=(cfg.mode == OutputMode.SFX_EXE),
                                    cancel_event=cancel_event,
                                    pause_event=pause_event,
                                    large_sfx_mode=cfg.large_sfx_mode,
                                )
                            except Exception as exc:
                                ok_pkg, pkg_msg, final_pkg_path = False, str(exc), out_file
                            if ok_pkg and final_pkg_path.is_file():
                                pkg_size = final_pkg_path.stat().st_size
                                report.archive_paths.append(final_pkg_path)
                                report.archive_path = report.archive_path or final_pkg_path
                                report.archive_size += pkg_size
                                logger.info(
                                    "Package built: %s (%d bytes) via %s",
                                    final_pkg_path,
                                    pkg_size,
                                    pkg_msg,
                                )
                            else:
                                logger.error("Package build failed for %s: %s", out_file, pkg_msg)
                                report.results.append(
                                    FileResult(
                                        source=out_file,
                                        output=None,
                                        category="package",
                                        status=FileStatus.FAILED,
                                        original_size=0,
                                        final_size=0,
                                        method="packager",
                                        message=pkg_msg,
                                    )
                                )
                    finally:
                        if staging_dir.exists():
                            shutil.rmtree(staging_dir, ignore_errors=True)
            else:
                total = len(items)
                logger.info("UltraPack started | mode=%s | separate=False | items=%d", cfg.mode.value, total)

                staging_dir = Path(tempfile.mkdtemp(prefix="ultrapack_stage_")) if is_package_mode else None
                try:
                    for idx, (src, rel) in enumerate(items, start=1):
                        self._wait_if_paused(pause_event, cancel_event)
                        if cancel_event and cancel_event.is_set():
                            report.cancelled = True
                            logger.warning("Cancelled by user at %d/%d", idx, total)
                            break

                        if progress_cb:
                            progress_cb(idx, total, src.name)

                        res = self._process_file(
                            src, rel, cfg, is_package_mode, staging_dir, cancel_event, logger, pause_event=pause_event
                        )
                        report.results.append(res)

                    self._wait_if_paused(pause_event, cancel_event)
                    if is_package_mode and staging_dir is not None and not report.cancelled and items:
                        ext = self._package_extension(cfg)
                        default_base = input_base_name(inputs[0]) if inputs else "ultrapack_bundle"
                        if cfg.output_path is not None:
                            if (
                                cfg.output_path.is_dir()
                                or cfg.output_path.suffix.lower() not in (".7z", ".exe", ".zip")
                            ):
                                out_file = resolve_unique_archive_path(cfg.output_path, default_base, ext)
                            else:
                                out_file = resolve_unique_archive_path(
                                    cfg.output_path.parent,
                                    cfg.output_path.stem or default_base,
                                    ext,
                                )
                        else:
                            target_dir = inputs[0].parent if inputs else Path.cwd()
                            out_file = resolve_unique_archive_path(target_dir, default_base, ext)

                        if progress_cb:
                            progress_cb(total, total, f"__PACKING__:{out_file.name}")

                        try:
                            ok_pkg, pkg_msg, final_pkg_path = self.packager.build_package(
                                staging_dir=staging_dir,
                                output_file=out_file,
                                sfx=(cfg.mode == OutputMode.SFX_EXE),
                                cancel_event=cancel_event,
                                pause_event=pause_event,
                                large_sfx_mode=cfg.large_sfx_mode,
                            )
                        except Exception as exc:
                            ok_pkg, pkg_msg, final_pkg_path = False, str(exc), out_file
                        if ok_pkg and final_pkg_path.is_file():
                            report.archive_path = final_pkg_path
                            report.archive_paths = [final_pkg_path]
                            report.archive_size = final_pkg_path.stat().st_size
                            logger.info(
                                "Package built: %s (%d bytes) via %s",
                                final_pkg_path,
                                report.archive_size,
                                pkg_msg,
                            )
                        else:
                            logger.error("Package build failed: %s", pkg_msg)
                            report.results.append(
                                FileResult(
                                    source=out_file,
                                    output=None,
                                    category="package",
                                    status=FileStatus.FAILED,
                                    original_size=0,
                                    final_size=0,
                                    method="packager",
                                    message=pkg_msg,
                                )
                            )
                finally:
                    if staging_dir and staging_dir.exists():
                        shutil.rmtree(staging_dir, ignore_errors=True)
        finally:
            for handler in list(logger.handlers):
                handler.close()
                logger.removeHandler(handler)

        report.finished_at = datetime.datetime.now().isoformat(timespec="seconds")
        return report


def export_report_json(report: BatchReport, path: Path) -> None:
    payload = {
        "mode": report.mode.value,
        "dry_run": report.dry_run,
        "started_at": report.started_at,
        "finished_at": report.finished_at,
        "cancelled": report.cancelled,
        "archive_path": str(report.archive_path) if report.archive_path else None,
        "archive_paths": [str(p) for p in report.archive_paths],
        "archive_size": report.archive_size,
        "total_original_bytes": report.total_original_bytes,
        "total_final_bytes": report.total_final_bytes,
        "total_saved_bytes": report.total_saved_bytes,
        "total_saved_percent": round(report.total_saved_percent, 2),
        "results": [
            {
                "source": str(r.source),
                "output": str(r.output) if r.output else None,
                "category": r.category,
                "status": r.status.value,
                "original_size": r.original_size,
                "final_size": r.final_size,
                "saved_bytes": r.saved_bytes,
                "saved_percent": round(r.saved_percent, 2),
                "method": r.method,
                "message": r.message,
            }
            for r in report.results
        ],
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")


def export_report_csv(report: BatchReport, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(["Source", "Output", "Category", "Status", "OriginalBytes", "FinalBytes", "SavedBytes", "SavedPercent", "Method", "Message"])
        for r in report.results:
            writer.writerow([
                str(r.source),
                str(r.output) if r.output else "",
                r.category,
                r.status.value,
                r.original_size,
                r.final_size,
                r.saved_bytes,
                f"{r.saved_percent:.2f}",
                r.method,
                r.message,
            ])
