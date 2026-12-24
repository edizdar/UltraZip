"""Automated test suite for UltraPack."""

from __future__ import annotations

import os
import sys
import tempfile
import threading
import unittest
import zipfile
from pathlib import Path
from PIL import Image

ROOT_DIR = Path(__file__).resolve().parent.parent
SRC_DIR = ROOT_DIR / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from ultrapack.constants import TEMP_PREFIX  # noqa: E402
from ultrapack.engine import (  # noqa: E402
    CompressionEngine,
    export_report_csv,
    export_report_json,
    input_base_name,
    resolve_unique_archive_path,
)
from ultrapack.i18n import TRANSLATIONS  # noqa: E402
from ultrapack.models import CompressionConfig, FileStatus, ImageFormat, OutputMode  # noqa: E402
from ultrapack import packager as packager_mod  # noqa: E402
from ultrapack.packager import HybridPackager  # noqa: E402
from ultrapack.store import DEFAULT_STORE_APPS, infer_platform, pick_best_asset  # noqa: E402
from ultrapack.tools import ToolManager, run_silent  # noqa: E402
from ultrapack.updater import _parse_version  # noqa: E402
from ultrapack.verifier import verify_video_parity  # noqa: E402


class UltraPackTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp_dir = Path(tempfile.mkdtemp(prefix="ultrapack_test_"))
        self.tools = ToolManager()
        self.engine = CompressionEngine(self.tools)

    def tearDown(self) -> None:
        import shutil
        shutil.rmtree(self.tmp_dir, ignore_errors=True)

    def _create_sample_bmp(self, path: Path) -> None:
        img = Image.new("RGB", (256, 256), color=(24, 144, 255))
        for x in range(0, 256, 16):
            for y in range(0, 256, 16):
                img.putpixel((x, y), (255, 200, 10))
        img.save(path, format="BMP")
        img.close()

    def test_i18n_parity(self) -> None:
        tr_keys = set(TRANSLATIONS["TR"].keys())
        en_keys = set(TRANSLATIONS["EN"].keys())
        self.assertEqual(tr_keys, en_keys)

    def test_video_parity_verification_rule1(self) -> None:
        orig = {"width": 1920, "height": 1080, "fps": 60.0, "duration": 10.0}
        ok, _ = verify_video_parity(orig, {"width": 1920, "height": 1080, "fps": 60.0, "duration": 10.0})
        self.assertTrue(ok)

        bad_res, msg_res = verify_video_parity(orig, {"width": 1280, "height": 720, "fps": 60.0, "duration": 10.0})
        self.assertFalse(bad_res)
        self.assertIn("Resolution", msg_res)

        bad_fps, msg_fps = verify_video_parity(orig, {"width": 1920, "height": 1080, "fps": 30.0, "duration": 10.0})
        self.assertFalse(bad_fps)
        self.assertIn("FPS", msg_fps)

    def test_image_compression_and_size_guard(self) -> None:
        bmp_path = self.tmp_dir / "sample.bmp"
        self._create_sample_bmp(bmp_path)
        orig_size = bmp_path.stat().st_size

        # Incompressible random binary file
        rand_path = self.tmp_dir / "random.bin"
        rand_path.write_bytes(os.urandom(4096))

        cfg = CompressionConfig(
            mode=OutputMode.OPTIMIZE,
            convert_modern=True,
            image_format=ImageFormat.WEBP,
            in_place=True,
        )
        report = self.engine.run([self.tmp_dir], cfg)

        webp_path = self.tmp_dir / "sample.webp"
        self.assertTrue(webp_path.is_file())
        self.assertLess(webp_path.stat().st_size, orig_size)
        self.assertFalse(bmp_path.exists())

        # Random file must be kept original (not enlarged)
        self.assertTrue(rand_path.is_file())
        self.assertEqual(rand_path.stat().st_size, 4096)
        rand_res = next(r for r in report.results if r.source.name == "random.bin")
        self.assertEqual(rand_res.status, FileStatus.KEPT_ORIGINAL)

        # Ensure no temp leftovers
        leftovers = [p for p in self.tmp_dir.rglob("*") if p.name.startswith(TEMP_PREFIX)]
        self.assertEqual(leftovers, [])

    def test_corrupt_file_resilience(self) -> None:
        corrupt_jpg = self.tmp_dir / "broken.jpg"
        corrupt_jpg.write_bytes(b"not a real jpeg file 123456")

        valid_bmp = self.tmp_dir / "valid.bmp"
        self._create_sample_bmp(valid_bmp)

        cfg = CompressionConfig(mode=OutputMode.OPTIMIZE, image_format=ImageFormat.WEBP, in_place=True)
        report = self.engine.run([self.tmp_dir], cfg)

        broken_res = next(r for r in report.results if r.source.name == "broken.jpg")
        valid_res = next(r for r in report.results if r.source.name == "valid.bmp")
        self.assertEqual(broken_res.status, FileStatus.FAILED)
        self.assertEqual(valid_res.status, FileStatus.COMPRESSED)
        self.assertTrue(corrupt_jpg.exists())

    def test_dry_run_makes_no_changes(self) -> None:
        bmp_path = self.tmp_dir / "keep_me.bmp"
        self._create_sample_bmp(bmp_path)
        txt_path = self.tmp_dir / "notes.txt"
        txt_path.write_text("hello " * 500, encoding="utf-8")

        cfg = CompressionConfig(mode=OutputMode.OPTIMIZE, dry_run=True)
        report = self.engine.run([self.tmp_dir], cfg)

        self.assertTrue(report.dry_run)
        self.assertEqual(len(report.plans), 2)
        self.assertTrue(bmp_path.is_file())
        self.assertTrue(txt_path.is_file())
        self.assertFalse((self.tmp_dir / "keep_me.webp").exists())

    def test_archive_pack_extract_and_reports(self) -> None:
        sub = self.tmp_dir / "data" / "nested"
        sub.mkdir(parents=True)
        bmp_path = sub / "pic.bmp"
        self._create_sample_bmp(bmp_path)
        txt_path = sub / "readme.txt"
        txt_path.write_text("UltraPack test content\n" * 200, encoding="utf-8")

        out_pkg = self.tmp_dir / "bundle.7z"
        cfg = CompressionConfig(
            mode=OutputMode.ARCHIVE_7Z,
            output_path=out_pkg,
            image_format=ImageFormat.WEBP,
        )
        report = self.engine.run([self.tmp_dir / "data"], cfg)

        self.assertIsNotNone(report.archive_path)
        self.assertTrue(report.archive_path.is_file())
        self.assertGreater(report.archive_size, 0)

        # Extract back
        extract_dir = self.tmp_dir / "extracted"
        packager = HybridPackager(self.tools)
        ok, msg = packager.extract(report.archive_path, extract_dir)
        self.assertTrue(ok, msg)
        self.assertTrue((extract_dir / "data" / "nested" / "readme.txt").is_file())

        # Export JSON & CSV reports
        json_p = self.tmp_dir / "report.json"
        csv_p = self.tmp_dir / "report.csv"
        export_report_json(report, json_p)
        export_report_csv(report, csv_p)
        self.assertTrue(json_p.is_file())
        self.assertTrue(csv_p.is_file())

    def test_image_auto_and_stem_collision(self) -> None:
        # Same stem (.bmp and .png) under ImageFormat.AUTO -> neither may overwrite the other
        bmp_p = self.tmp_dir / "photo.bmp"
        png_p = self.tmp_dir / "photo.png"
        self._create_sample_bmp(bmp_p)
        img = Image.new("RGB", (256, 256), color=(10, 200, 120))
        img.save(png_p, format="PNG")
        img.close()

        cfg = CompressionConfig(
            mode=OutputMode.OPTIMIZE,
            convert_modern=True,
            image_format=ImageFormat.AUTO,
            in_place=True,
        )
        report = self.engine.run([self.tmp_dir], cfg)
        outputs = [r.output for r in report.results if r.status == FileStatus.COMPRESSED]
        self.assertEqual(len(outputs), 2)
        self.assertEqual(len(set(outputs)), 2)
        for out in outputs:
            self.assertIsNotNone(out)
            self.assertTrue(out.is_file())

    def test_zip_slip_blocked(self) -> None:
        evil_zip = self.tmp_dir / "evil.zip"
        with zipfile.ZipFile(evil_zip, "w") as zf:
            zf.writestr("../escaped.txt", "pwned")

        dest = self.tmp_dir / "extract_here"
        packager = HybridPackager(self.tools)
        ok, msg = packager.extract(evil_zip, dest)
        self.assertFalse(ok)
        self.assertIn("Unsafe", msg)
        self.assertFalse((self.tmp_dir / "escaped.txt").exists())

    def test_updater_version_parse(self) -> None:
        self.assertGreater(_parse_version("v1.0.1"), _parse_version("1.0.0"))
        self.assertEqual(_parse_version("v1.0.0"), _parse_version("1.0.0"))

    def test_input_base_name_and_unique_helper(self) -> None:
        folder = self.tmp_dir / "MyFolder"
        folder.mkdir()
        file_p = self.tmp_dir / "sample.txt"
        file_p.write_text("hi", encoding="utf-8")
        self.assertEqual(input_base_name(folder), "MyFolder")
        self.assertEqual(input_base_name(file_p), "sample")

        existing = self.tmp_dir / "MyFolder.7z"
        existing.write_bytes(b"existing")
        reserved: set[str] = set()
        p1 = resolve_unique_archive_path(self.tmp_dir, "MyFolder", ".7z", reserved=reserved)
        p2 = resolve_unique_archive_path(self.tmp_dir, "MyFolder", ".7z", reserved=reserved)
        self.assertEqual(p1.name, "MyFolder_2.7z")
        self.assertEqual(p2.name, "MyFolder_3.7z")

    def test_separate_packages_multiple_folders(self) -> None:
        alpha = self.tmp_dir / "Alpha"
        beta = self.tmp_dir / "Beta"
        alpha.mkdir()
        beta.mkdir()
        (alpha / "a.txt").write_text("alpha content\n" * 100, encoding="utf-8")
        (beta / "b.txt").write_text("beta content\n" * 100, encoding="utf-8")

        out_dir = self.tmp_dir / "out"
        out_dir.mkdir()
        cfg = CompressionConfig(
            mode=OutputMode.ARCHIVE_7Z,
            output_path=out_dir,
            separate_packages=True,
        )
        report = self.engine.run([alpha, beta], cfg)
        ext = ".7z" if self.tools.get("7z").found else ".zip"
        self.assertEqual(len(report.archive_paths), 2)
        names = [p.name for p in report.archive_paths]
        self.assertEqual(names, [f"Alpha{ext}", f"Beta{ext}"])
        self.assertEqual(report.archive_size, sum(p.stat().st_size for p in report.archive_paths))

        packager = HybridPackager(self.tools)
        ext_alpha = self.tmp_dir / "ext_alpha"
        ok_a, msg_a = packager.extract(report.archive_paths[0], ext_alpha)
        self.assertTrue(ok_a, msg_a)
        self.assertTrue((ext_alpha / "Alpha" / "a.txt").is_file())
        self.assertFalse((ext_alpha / "Beta").exists())

        ext_beta = self.tmp_dir / "ext_beta"
        ok_b, msg_b = packager.extract(report.archive_paths[1], ext_beta)
        self.assertTrue(ok_b, msg_b)
        self.assertTrue((ext_beta / "Beta" / "b.txt").is_file())
        self.assertFalse((ext_beta / "Alpha").exists())

    def test_separate_packages_duplicate_names_and_existing_file(self) -> None:
        p1 = self.tmp_dir / "src1" / "Photos"
        p2 = self.tmp_dir / "src2" / "Photos"
        p1.mkdir(parents=True)
        p2.mkdir(parents=True)
        (p1 / "one.txt").write_text("one\n" * 50, encoding="utf-8")
        (p2 / "two.txt").write_text("two\n" * 50, encoding="utf-8")

        out_dir = self.tmp_dir / "out_dup"
        out_dir.mkdir()
        ext = ".7z" if self.tools.get("7z").found else ".zip"
        pre_existing = out_dir / f"Photos{ext}"
        pre_existing.write_bytes(b"keep-me")

        cfg = CompressionConfig(
            mode=OutputMode.ARCHIVE_7Z,
            output_path=out_dir,
            separate_packages=True,
        )
        report = self.engine.run([p1, p2], cfg)
        self.assertEqual([p.name for p in report.archive_paths], [f"Photos_2{ext}", f"Photos_3{ext}"])
        self.assertEqual(pre_existing.read_bytes(), b"keep-me")

    def test_single_package_uses_folder_name_and_collision_number(self) -> None:
        proj = self.tmp_dir / "ProjectX"
        proj.mkdir()
        (proj / "data.txt").write_text("project data\n" * 50, encoding="utf-8")

        out_dir = self.tmp_dir / "out_single"
        out_dir.mkdir()
        ext = ".7z" if self.tools.get("7z").found else ".zip"
        cfg = CompressionConfig(
            mode=OutputMode.ARCHIVE_7Z,
            output_path=out_dir,
            separate_packages=False,
        )
        r1 = self.engine.run([proj], cfg)
        r2 = self.engine.run([proj], cfg)
        self.assertIsNotNone(r1.archive_path)
        self.assertIsNotNone(r2.archive_path)
        self.assertEqual(r1.archive_path.name, f"ProjectX{ext}")
        self.assertEqual(r2.archive_path.name, f"ProjectX_2{ext}")

    def test_single_package_dotted_output_dir_and_empty_folder(self) -> None:
        proj = self.tmp_dir / "ProjectD"
        proj.mkdir()
        (proj / "data.txt").write_text("dotted dir test\n" * 40, encoding="utf-8")

        dotted_out = self.tmp_dir / "out_v1.1"
        ext = ".7z" if self.tools.get("7z").found else ".zip"
        cfg = CompressionConfig(
            mode=OutputMode.ARCHIVE_7Z,
            output_path=dotted_out,
            separate_packages=False,
        )
        r_dot = self.engine.run([proj], cfg)
        self.assertIsNotNone(r_dot.archive_path)
        self.assertEqual(r_dot.archive_path, dotted_out / f"ProjectD{ext}")
        self.assertTrue(r_dot.archive_path.is_file())

        empty_dir = self.tmp_dir / "EmptyFolder"
        empty_dir.mkdir()
        r_empty = self.engine.run([empty_dir], cfg)
        self.assertIsNone(r_empty.archive_path)
        self.assertEqual(r_empty.archive_size, 0)
        self.assertFalse(any(r.status == FileStatus.FAILED for r in r_empty.results))

    def test_failed_file_preserved_in_package(self) -> None:
        src_dir = self.tmp_dir / "MixedPkg"
        src_dir.mkdir()
        corrupt_jpg = src_dir / "broken.jpg"
        corrupt_bytes = b"not a real jpeg 999999"
        corrupt_jpg.write_bytes(corrupt_bytes)
        (src_dir / "ok.txt").write_text("hello world\n" * 40, encoding="utf-8")

        out_dir = self.tmp_dir / "out_preserve"
        out_dir.mkdir()
        cfg = CompressionConfig(mode=OutputMode.ARCHIVE_7Z, output_path=out_dir)
        report = self.engine.run([src_dir], cfg)

        broken_res = next(r for r in report.results if r.source.name == "broken.jpg")
        self.assertEqual(broken_res.status, FileStatus.FAILED)
        self.assertIn("original preserved in package", broken_res.message)
        self.assertIsNotNone(report.archive_path)

        ext_dir = self.tmp_dir / "ext_preserve"
        ok, msg = HybridPackager(self.tools).extract(report.archive_path, ext_dir)
        self.assertTrue(ok, msg)
        extracted_jpg = ext_dir / "MixedPkg" / "broken.jpg"
        self.assertTrue(extracted_jpg.is_file())
        self.assertEqual(extracted_jpg.read_bytes(), corrupt_bytes)

    def test_misnamed_image_extension_handled(self) -> None:
        img = Image.new("RGB", (256, 256), color=(30, 120, 200))
        misnamed_png = self.tmp_dir / "actually_webp.png"
        img.save(misnamed_png, format="WEBP", quality=85)
        img.close()

        cfg = CompressionConfig(
            mode=OutputMode.OPTIMIZE,
            convert_modern=True,
            image_format=ImageFormat.AUTO,
            in_place=True,
        )
        report = self.engine.run([self.tmp_dir], cfg)
        res = next(r for r in report.results if r.source.name == "actually_webp.png")
        self.assertNotEqual(res.status, FileStatus.FAILED, res.message)

    def test_video_parity_vfr_tolerance(self) -> None:
        orig = {"width": 1920, "height": 1080, "fps": 29.459, "duration": 10.0}
        ok, msg = verify_video_parity(orig, {"width": 1920, "height": 1080, "fps": 29.541, "duration": 10.0})
        self.assertTrue(ok, msg)

        bad, msg_bad = verify_video_parity(
            {"width": 1920, "height": 1080, "fps": 60.0, "duration": 10.0},
            {"width": 1920, "height": 1080, "fps": 30.0, "duration": 10.0},
        )
        self.assertFalse(bad)
        self.assertIn("FPS", msg_bad)

    def test_run_silent_pause_and_resume(self) -> None:
        pause_ev = threading.Event()
        cancel_ev = threading.Event()
        timer = threading.Timer(0.15, pause_ev.set)
        resume_timer = threading.Timer(0.55, pause_ev.clear)
        timer.start()
        resume_timer.start()
        try:
            res = run_silent(
                [sys.executable, "-c", "import time; time.sleep(0.35); print('RESUMED_OK')"],
                timeout=10,
                cancel_event=cancel_ev,
                pause_event=pause_ev,
            )
        finally:
            timer.cancel()
            resume_timer.cancel()
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("RESUMED_OK", res.stdout)

    def test_store_catalog_and_helpers(self) -> None:
        self.assertGreaterEqual(len(DEFAULT_STORE_APPS), 10)
        self.assertTrue(any(a.repo == "UltraZip" and a.is_current_app for a in DEFAULT_STORE_APPS))
        self.assertEqual(infer_platform("ED-Stream-Player", "Chrome extension", "JavaScript"), "Chrome")
        self.assertEqual(infer_platform("DizdarDosya", "Android TV file manager", "Kotlin"), "Android / TV")
        self.assertEqual(infer_platform("MediaViewer", "Windows ve Android viewer", "Python"), "Windows / Android")
        self.assertEqual(infer_platform("CleanSweep", "Windows uninstaller", "C#"), "Windows")

        assets = [
            {"name": "source.tar.gz", "browser_download_url": "https://example.com/src.tar.gz"},
            {"name": "App-v1.0.exe", "browser_download_url": "https://example.com/app.exe"},
            {"name": "App-v1.0.zip", "browser_download_url": "https://example.com/app.zip"},
        ]
        best = pick_best_asset(assets)
        self.assertIsNotNone(best)
        self.assertEqual(best["name"], "App-v1.0.exe")

    def test_tool_manager_self_heals_missing_cached_path(self) -> None:
        if not self.tools.get("7z").found:
            self.skipTest("7z not installed")
        stale = self.tmp_dir / "deleted_temp_7z.exe"
        self.tools._cache["7z"].path = str(stale)
        healed = self.tools.get("7z")
        self.assertTrue(healed.found)
        self.assertIsNotNone(healed.path)
        self.assertTrue(Path(healed.path).is_file())
        self.assertNotEqual(Path(healed.path), stale)

    def test_large_sfx_auto_7z_and_split_sfx(self) -> None:
        if not (self.tools.get("7z").found and self.tools.get("7z.sfx").found):
            self.skipTest("7z/7z.sfx not installed")
        src = self.tmp_dir / "BigData"
        src.mkdir()
        (src / "payload.bin").write_bytes(os.urandom(4096))

        out_auto = self.tmp_dir / "out_auto"
        out_split = self.tmp_dir / "out_split"
        orig_limit = packager_mod.SFX_MAX_BYTES
        packager_mod.SFX_MAX_BYTES = 1024
        try:
            r_auto = self.engine.run(
                [src],
                CompressionConfig(mode=OutputMode.SFX_EXE, output_path=out_auto, large_sfx_mode="auto_7z"),
            )
            self.assertIsNotNone(r_auto.archive_path)
            self.assertEqual(r_auto.archive_path.suffix.lower(), ".7z")
            self.assertTrue(r_auto.archive_path.is_file())

            r_split = self.engine.run(
                [src],
                CompressionConfig(mode=OutputMode.SFX_EXE, output_path=out_split, large_sfx_mode="split_sfx"),
            )
            self.assertIsNotNone(r_split.archive_path)
            self.assertEqual(r_split.archive_path.suffix.lower(), ".exe")
            self.assertTrue(r_split.archive_path.is_file())
            self.assertTrue(r_split.archive_path.with_suffix(".7z.001").is_file())
        finally:
            packager_mod.SFX_MAX_BYTES = orig_limit


if __name__ == "__main__":
    unittest.main()
