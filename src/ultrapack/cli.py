"""Command-line interface for UltraPack."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Optional

from .constants import APP_NAME, AUTHOR, VERSION, WEBSITE
from .engine import CompressionEngine, export_report_csv, export_report_json
from .i18n import Translator, format_bytes
from .models import (
    CompressionConfig,
    FileStatus,
    ImageFormat,
    OutputMode,
    VideoCodec,
    VideoProfile,
)
from .packager import HybridPackager
from .tools import ToolManager


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ultrapack",
        description=f"{APP_NAME} v{VERSION} - Hybrid Maximum Compression & Packaging Tool ({AUTHOR} | {WEBSITE})",
    )
    parser.add_argument("paths", nargs="*", help="Input file(s) or folder(s)")
    parser.add_argument("--gui", action="store_true", help="Launch desktop GUI")
    parser.add_argument("--version", action="store_true", help="Show version and developer info")
    parser.add_argument("--check-tools", action="store_true", help="Check external tools and show install commands")
    parser.add_argument("--lang", choices=["TR", "EN"], default="TR", help="Language (TR or EN)")
    parser.add_argument(
        "--mode",
        choices=[m.value for m in OutputMode],
        default=OutputMode.OPTIMIZE.value,
        help="Output mode: optimize, archive_7z, or sfx_exe",
    )
    parser.add_argument("-o", "--output", type=str, default=None, help="Output folder or archive file path")
    parser.add_argument(
        "--separate-packages",
        action="store_true",
        help="Create a separate archive per input folder/file in archive_7z or sfx_exe mode",
    )
    parser.add_argument("--dry-run", action="store_true", help="Preview plan without modifying files")
    parser.add_argument("--no-recursive", action="store_true", help="Do not scan subfolders")
    parser.add_argument("--video-codec", choices=["av1", "hevc"], default="av1", help="Video codec (default: av1)")
    parser.add_argument(
        "--video-profile",
        choices=["visually_lossless", "aggressive"],
        default="visually_lossless",
        help="Video quality profile (both preserve exact resolution & FPS)",
    )
    parser.add_argument("--gpu", action="store_true", help="Use GPU hardware encoder if available")
    parser.add_argument("--reencode-audio", action="store_true", help="Compress audio with Opus")
    parser.add_argument(
        "--image-format",
        choices=[f.value for f in ImageFormat],
        default=ImageFormat.AUTO.value,
        help="Target image format: auto, jxl, avif, webp, keep",
    )
    parser.add_argument("--no-modern-convert", action="store_true", help="Keep original formats without modern conversion")
    parser.add_argument("--extract", type=str, default=None, help="Extract an archive (.7z, .zip, .exe, .zst, .xz)")
    parser.add_argument("--report-json", type=str, default=None, help="Export report to JSON file")
    parser.add_argument("--report-csv", type=str, default=None, help="Export report to CSV file")
    return parser


def main(argv: Optional[list[str]] = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            if hasattr(stream, "reconfigure"):
                stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    parser = build_parser()
    args = parser.parse_args(argv)
    tr = Translator(args.lang)

    if args.version:
        print(f"{APP_NAME} v{VERSION} - {AUTHOR} ({WEBSITE})")
        return 0

    tools = ToolManager()

    if args.check_tools:
        print(f"=== {APP_NAME} v{VERSION} | {tr.t('tools_title')} ===")
        for tool in tools.all_tools():
            status = tr.t("tools_installed") if tool.found else tr.t("tools_missing")
            loc = tool.path or tool.install_cmd
            print(f"[{status:9}] {tool.name:8} | {tool.required_for:35} | {loc}")
        return 0

    if args.extract:
        packager = HybridPackager(tools)
        arch = Path(args.extract)
        dest = Path(args.output) if args.output else arch.parent / arch.stem
        ok, msg = packager.extract(arch, dest)
        if ok:
            print(tr.t("extract_done", dest=str(dest)))
            return 0
        print(f"ERROR: {msg}", file=sys.stderr)
        return 1

    if not args.paths:
        parser.print_help()
        return 1

    inputs = [Path(p) for p in args.paths]
    out_path = Path(args.output) if args.output else None
    mode = OutputMode(args.mode)

    cfg = CompressionConfig(
        mode=mode,
        output_path=out_path,
        recursive=not args.no_recursive,
        dry_run=args.dry_run,
        convert_modern=not args.no_modern_convert,
        video_codec=VideoCodec(args.video_codec),
        video_profile=VideoProfile(args.video_profile),
        use_gpu=args.gpu,
        reencode_audio=args.reencode_audio,
        image_format=ImageFormat(args.image_format),
        in_place=(out_path is None and mode == OutputMode.OPTIMIZE),
        separate_packages=args.separate_packages,
    )

    engine = CompressionEngine(tools)

    def _on_progress(idx: int, total: int, name: str) -> None:
        print(f"[{idx}/{total}] {name}", flush=True)

    report = engine.run(inputs, cfg, progress_cb=_on_progress)

    for r in report.results:
        print(
            f"[{r.status.value.upper():13}] {r.source.name} | "
            f"{format_bytes(r.original_size)} -> {format_bytes(r.final_size)} "
            f"({r.saved_percent:.1f}%) | {r.method} | {r.message}"
        )

    ok_cnt = sum(1 for r in report.results if r.status == FileStatus.COMPRESSED)
    kept_cnt = sum(1 for r in report.results if r.status == FileStatus.KEPT_ORIGINAL)
    skip_cnt = sum(1 for r in report.results if r.status == FileStatus.SKIPPED)
    fail_cnt = sum(1 for r in report.results if r.status == FileStatus.FAILED)

    print(
        "\n"
        + tr.t(
            "summary_template",
            orig=format_bytes(report.total_original_bytes),
            final=format_bytes(report.total_final_bytes),
            saved=format_bytes(report.total_saved_bytes),
            pct=report.total_saved_percent,
            ok=ok_cnt,
            kept=kept_cnt,
            skip=skip_cnt,
            fail=fail_cnt,
        )
    )
    if len(report.archive_paths) > 1:
        for pkg in report.archive_paths:
            try:
                sz = format_bytes(pkg.stat().st_size)
            except OSError:
                sz = "?"
            print(f"Package: {pkg} ({sz})")
    elif report.archive_path:
        print(f"Package: {report.archive_path} ({format_bytes(report.archive_size)})")
    if report.log_path:
        print(f"Log: {report.log_path}")

    if args.report_json:
        export_report_json(report, Path(args.report_json))
    if args.report_csv:
        export_report_csv(report, Path(args.report_csv))

    return 1 if (fail_cnt > 0 or report.cancelled) else 0
