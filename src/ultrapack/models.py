"""Data models and enumerations for UltraPack."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Optional


class OutputMode(str, Enum):
    OPTIMIZE = "optimize"
    ARCHIVE_7Z = "archive_7z"
    SFX_EXE = "sfx_exe"


class VideoCodec(str, Enum):
    AV1 = "av1"
    HEVC = "hevc"


class VideoProfile(str, Enum):
    VISUALLY_LOSSLESS = "visually_lossless"
    AGGRESSIVE = "aggressive"


class ImageFormat(str, Enum):
    AUTO = "auto"
    JXL = "jxl"
    AVIF = "avif"
    WEBP = "webp"
    KEEP = "keep"


class FileStatus(str, Enum):
    COMPRESSED = "compressed"
    KEPT_ORIGINAL = "kept_original"
    SKIPPED = "skipped"
    FAILED = "failed"
    PLANNED = "planned"


@dataclass
class ToolInfo:
    name: str
    found: bool
    path: Optional[str] = None
    version: str = ""
    required_for: str = ""
    install_cmd: str = ""
    download_url: str = ""


@dataclass
class CompressionConfig:
    mode: OutputMode = OutputMode.OPTIMIZE
    output_path: Optional[Path] = None
    recursive: bool = True
    dry_run: bool = False
    convert_modern: bool = True
    video_codec: VideoCodec = VideoCodec.AV1
    video_profile: VideoProfile = VideoProfile.VISUALLY_LOSSLESS
    use_gpu: bool = False
    reencode_audio: bool = False
    image_format: ImageFormat = ImageFormat.AUTO
    compress_general_in_optimize: bool = True
    in_place: bool = True
    separate_packages: bool = False
    large_sfx_mode: str = "auto_7z"
    log_file: Optional[Path] = None


@dataclass
class FilePlan:
    source: Path
    relative_path: Path
    category: str  # "video", "image", "general", "archive"
    original_size: int
    planned_action: str
    target_format: str
    will_skip: bool = False
    skip_reason: str = ""


@dataclass
class FileResult:
    source: Path
    output: Optional[Path]
    category: str
    status: FileStatus
    original_size: int
    final_size: int
    method: str = ""
    message: str = ""

    @property
    def saved_bytes(self) -> int:
        return max(0, self.original_size - self.final_size)

    @property
    def saved_percent(self) -> float:
        if self.original_size <= 0:
            return 0.0
        return (self.original_size - self.final_size) / self.original_size * 100.0


@dataclass
class BatchReport:
    mode: OutputMode
    dry_run: bool
    started_at: str
    finished_at: str = ""
    archive_path: Optional[Path] = None
    archive_paths: list[Path] = field(default_factory=list)
    archive_size: int = 0
    plans: list[FilePlan] = field(default_factory=list)
    results: list[FileResult] = field(default_factory=list)
    log_path: Optional[Path] = None
    cancelled: bool = False

    @property
    def total_original_bytes(self) -> int:
        if self.dry_run and self.plans:
            return sum(p.original_size for p in self.plans)
        return sum(r.original_size for r in self.results)

    @property
    def total_final_bytes(self) -> int:
        if self.archive_path and self.archive_size > 0 and not self.dry_run:
            return self.archive_size
        return sum(r.final_size for r in self.results)

    @property
    def total_saved_bytes(self) -> int:
        return max(0, self.total_original_bytes - self.total_final_bytes)

    @property
    def total_saved_percent(self) -> float:
        orig = self.total_original_bytes
        if orig <= 0:
            return 0.0
        return (orig - self.total_final_bytes) / orig * 100.0
