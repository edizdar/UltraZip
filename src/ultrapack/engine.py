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

    def run(
        self,
        inputs: list[Path],
        cfg: CompressionConfig,
        progress_cb: Optional[ProgressCallback] = None,
        cancel_event: Optional[threading.Event] = None,
    ) -> BatchReport:
        """Execute compression (and packaging if archive_7z/sfx_exe) with fault tolerance."""
        if cfg.dry_run:
            return self.plan_dry_run(inputs, cfg)

        started = datetime.datetime.now().isoformat(timespec="seconds")
        items = self.discover_files(inputs, recursive=cfg.recursive)

        if cfg.log_file:
            log_path = cfg.log_file
        elif cfg.output_path and cfg.mode != OutputMode.OPTIMIZE:
            log_path = cfg.output_path.parent / LOG_FILENAME
        elif inputs:
            base = inputs[0] if inputs[0].is_dir() else inputs[0].parent
            log_path = base / LOG_FILENAME
        else:
            log_path = Path.cwd() / LOG_FILENAME

        logger, log_path = self._setup_logger(log_path)
        logger.info("UltraPack started | mode=%s | items=%d", cfg.mode.value, len(items))

        report = BatchReport(
            mode=cfg.mode,
            dry_run=False,
            started_at=started,
            log_path=log_path,
        )

        is_package_mode = cfg.mode in (OutputMode.ARCHIVE_7Z, OutputMode.SFX_EXE)
        staging_dir: Optional[Path] = None
        if is_package_mode:
            staging_dir = Path(tempfile.mkdtemp(prefix="ultrapack_stage_"))

        total = len(items)
        try:
            for idx, (src, rel) in enumerate(items, start=1):
                if cancel_event and cancel_event.is_set():
                    report.cancelled = True
                    logger.warning("Cancelled by user at %d/%d", idx, total)
                    break

                if progress_cb:
                    progress_cb(idx, total, src.name)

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
                            src, dest_dir, cfg, in_place=in_place, cancel_event=cancel_event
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

                    # In package mode, if media was KEPT_ORIGINAL or SKIPPED, copy original to staging
                    if is_package_mode and staging_dir is not None and res.status in (
                        FileStatus.KEPT_ORIGINAL,
                        FileStatus.SKIPPED,
                    ):
                        staged_target = staging_dir / rel
                        staged_target.parent.mkdir(parents=True, exist_ok=True)
                        if not staged_target.exists():
                            shutil.copy2(src, staged_target)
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

                    report.results.append(res)
                    logger.info(
                        "[%s] %s | %d -> %d | %s | %s",
                        res.status.value,
                        src,
                        res.original_size,
                        res.final_size,
                        res.method,
                        res.message,
                    )
                except Exception as exc:
                    # Rule 3: Never stop batch on corrupt/locked file; log and continue
                    try:
                        orig_size = src.stat().st_size if src.exists() else 0
                    except Exception:
                        orig_size = 0
                    err_res = FileResult(
                        source=src,
                        output=None,
                        category=classify_file(src),
                        status=FileStatus.FAILED,
                        original_size=orig_size,
                        final_size=orig_size,
                        method="error",
                        message=str(exc),
                    )
                    report.results.append(err_res)
                    logger.error("[failed] %s | %s", src, exc)

            if is_package_mode and staging_dir is not None and not report.cancelled:
                if progress_cb:
                    progress_cb(total, total, "__PACKING__")
                out_file = cfg.output_path or (Path.cwd() / ("ultrapack_bundle.exe" if cfg.mode == OutputMode.SFX_EXE else "ultrapack_bundle.7z"))
                ok_pkg, pkg_msg, final_pkg_path = self.packager.build_package(
                    staging_dir=staging_dir,
                    output_file=out_file,
                    sfx=(cfg.mode == OutputMode.SFX_EXE),
                    cancel_event=cancel_event,
                )
                if ok_pkg and final_pkg_path.is_file():
                    report.archive_path = final_pkg_path
                    report.archive_size = final_pkg_path.stat().st_size
                    logger.info("Package built: %s (%d bytes) via %s", final_pkg_path, report.archive_size, pkg_msg)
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
