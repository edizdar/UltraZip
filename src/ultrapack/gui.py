"""Responsive PySide6 desktop GUI for UltraPack."""

from __future__ import annotations

import ctypes
import os
import subprocess
import sys
import threading
from pathlib import Path
from typing import Optional

from PySide6.QtCore import QLibraryInfo, QObject, Qt, QThread, QTranslator, QUrl, Signal
from PySide6.QtGui import QColor, QDesktopServices, QDragEnterEvent, QDropEvent, QIcon, QPixmap
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QListView,
    QListWidget,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QTextBrowser,
    QTreeView,
    QVBoxLayout,
    QWidget,
)

from .constants import (
    APP_NAME,
    APP_USER_MODEL_ID,
    ASSETS_DIR,
    AUTHOR,
    BUNDLE_DIR,
    GITHUB_OWNER,
    RELEASES_PAGE_URL,
    ROOT_DIR,
    VERSION,
    WEBSITE,
)
from .engine import (
    CompressionEngine,
    classify_file,
    export_report_csv,
    export_report_json,
    input_base_name,
    resolve_unique_archive_path,
)
from .i18n import Translator, format_bytes
from .models import (
    BatchReport,
    CompressionConfig,
    FileResult,
    FileStatus,
    ImageFormat,
    OutputMode,
    VideoCodec,
    VideoProfile,
)
from .packager import HybridPackager
from .store import (
    DEFAULT_STORE_APPS,
    StoreApp,
    download_release_file,
    fetch_latest_release,
    fetch_store_apps,
)
from .tools import ToolManager
from .updater import UpdateResult, check_for_updates


DARK_STYLESHEET = """
QMainWindow, QWidget {
    background-color: #0B1120;
    color: #E2E8F0;
    font-family: 'Segoe UI', sans-serif;
    font-size: 13px;
}
QGroupBox {
    background-color: #111C33;
    border: 1px solid #24334F;
    border-radius: 10px;
    margin-top: 10px;
    padding: 10px 10px 8px 10px;
    font-weight: 600;
    color: #38BDF8;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 14px;
    padding: 0 8px;
    background-color: #0B1120;
    border-radius: 4px;
}
QFrame#storeCard {
    background-color: #111C33;
    border: 1px solid #24334F;
    border-radius: 12px;
}
QFrame#storeCard:hover {
    border-color: #38BDF8;
    background-color: #152340;
}
QFrame#advBar {
    background-color: #111C33;
    border: 1px solid #24334F;
    border-radius: 10px;
}
QLabel#pillBadge {
    background-color: #0C4A6E;
    color: #7DD3FC;
    border-radius: 8px;
    padding: 2px 8px;
    font-size: 11px;
    font-weight: 600;
}
QLabel#currentBadge {
    background-color: #064E3B;
    color: #6EE7B7;
    border-radius: 8px;
    padding: 2px 8px;
    font-size: 11px;
    font-weight: 600;
}
QLabel#versionBadge {
    background-color: #1E293B;
    color: #94A3B8;
    border-radius: 8px;
    padding: 2px 8px;
    font-size: 11px;
    font-weight: 500;
}
QPushButton {
    background-color: #182640;
    border: 1px solid #2D4063;
    border-radius: 7px;
    padding: 5px 11px;
    color: #F1F5F9;
    font-weight: 500;
}
QPushButton:hover {
    background-color: #223557;
    border-color: #38BDF8;
}
QPushButton:disabled {
    color: #64748B;
    background-color: #101A2E;
    border-color: #1E293B;
}
QPushButton#primaryBtn {
    background-color: #0284C7;
    border-color: #38BDF8;
    color: #FFFFFF;
    font-weight: 600;
}
QPushButton#primaryBtn:hover {
    background-color: #0369A1;
}
QPushButton#accentBtn {
    background-color: #059669;
    border-color: #10B981;
    color: #FFFFFF;
    font-weight: 600;
}
QPushButton#accentBtn:hover {
    background-color: #047857;
}
QPushButton#warnBtn {
    background-color: #D97706;
    border-color: #F59E0B;
    color: #FFFFFF;
    font-weight: 600;
}
QPushButton#warnBtn:hover {
    background-color: #B45309;
}
QPushButton#warnBtn:disabled {
    color: #64748B;
    background-color: #101A2E;
    border-color: #1E293B;
}
QPushButton#dangerBtn {
    background-color: #BE123C;
    border-color: #F43F5E;
    color: #FFFFFF;
    font-weight: 600;
}
QPushButton#dangerBtn:hover {
    background-color: #9F1239;
}
QPushButton#dangerBtn:disabled {
    color: #64748B;
    background-color: #101A2E;
    border-color: #1E293B;
}
QPushButton#storeBtn {
    background-color: #4F46E5;
    border-color: #818CF8;
    color: #FFFFFF;
    font-weight: 600;
}
QPushButton#storeBtn:hover {
    background-color: #4338CA;
}
QPushButton#toggleBtn {
    background-color: transparent;
    border: none;
    color: #38BDF8;
    font-weight: 600;
    padding: 4px 6px;
    text-align: left;
}
QPushButton#toggleBtn:hover {
    color: #7DD3FC;
}
QLineEdit, QComboBox, QListWidget, QTableWidget {
    background-color: #0F172A;
    border: 1px solid #24334F;
    border-radius: 7px;
    padding: 4px 8px;
    color: #F1F5F9;
    selection-background-color: #0284C7;
}
QLineEdit:focus, QComboBox:focus {
    border-color: #38BDF8;
}
QTableWidget {
    alternate-background-color: #13203A;
    gridline-color: #1E2D4A;
}
QHeaderView::section {
    background-color: #16233D;
    color: #94A3B8;
    border: none;
    border-bottom: 1px solid #24334F;
    padding: 7px 8px;
    font-weight: 600;
}
QTabWidget::pane {
    border: 1px solid #24334F;
    border-radius: 10px;
    background-color: #0B1120;
    padding: 6px;
    top: -1px;
}
QTabBar::tab {
    background-color: #111C33;
    color: #94A3B8;
    border: 1px solid transparent;
    padding: 7px 14px;
    margin-right: 5px;
    border-top-left-radius: 7px;
    border-top-right-radius: 7px;
    font-weight: 500;
}
QTabBar::tab:hover {
    color: #E2E8F0;
    background-color: #182640;
}
QTabBar::tab:selected {
    background-color: #0284C7;
    color: #FFFFFF;
    font-weight: 600;
}
QProgressBar {
    background-color: #111C33;
    border: 1px solid #24334F;
    border-radius: 6px;
    text-align: center;
    color: #F8FAFC;
    font-weight: 600;
    height: 18px;
}
QProgressBar::chunk {
    background-color: #10B981;
    border-radius: 6px;
}
QScrollBar:vertical {
    background: #0B1120;
    width: 12px;
    border-radius: 6px;
}
QScrollBar::handle:vertical {
    background: #3B527A;
    border-radius: 6px;
    min-height: 30px;
}
QScrollBar::handle:vertical:hover {
    background: #38BDF8;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}
QScrollBar:horizontal {
    background: #0B1120;
    height: 12px;
    border-radius: 6px;
}
QScrollBar::handle:horizontal {
    background: #3B527A;
    border-radius: 6px;
    min-width: 36px;
}
QScrollBar::handle:horizontal:hover {
    background: #38BDF8;
}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
    width: 0px;
}
"""


class DropListWidget(QListWidget):
    """QListWidget accepting file and folder drag-and-drop."""

    paths_dropped = Signal(list)

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setAcceptDrops(True)
        self.setMinimumHeight(82)
        self.setMaximumHeight(115)

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
        else:
            super().dragEnterEvent(event)

    def dragMoveEvent(self, event) -> None:
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
        else:
            super().dragMoveEvent(event)

    def dropEvent(self, event: QDropEvent) -> None:
        if event.mimeData().hasUrls():
            paths = [u.toLocalFile() for u in event.mimeData().urls() if u.isLocalFile()]
            if paths:
                self.paths_dropped.emit(paths)
            event.acceptProposedAction()
        else:
            super().dropEvent(event)


class CompressionWorker(QObject):
    progress = Signal(int, int, str)
    finished = Signal(object)

    def __init__(
        self,
        engine: CompressionEngine,
        inputs: list[Path],
        cfg: CompressionConfig,
        cancel_event: threading.Event,
        pause_event: threading.Event,
    ) -> None:
        super().__init__()
        self.engine = engine
        self.inputs = inputs
        self.cfg = cfg
        self.cancel_event = cancel_event
        self.pause_event = pause_event

    def run(self) -> None:
        try:
            report = self.engine.run(
                self.inputs,
                self.cfg,
                progress_cb=lambda idx, total, name: self.progress.emit(idx, total, name),
                cancel_event=self.cancel_event,
                pause_event=self.pause_event,
            )
        except Exception as exc:
            report = BatchReport(
                mode=self.cfg.mode,
                dry_run=self.cfg.dry_run,
                started_at="",
                finished_at="",
                results=[
                    FileResult(
                        source=self.cfg.output_path or Path("."),
                        output=None,
                        category="package",
                        status=FileStatus.FAILED,
                        original_size=0,
                        final_size=0,
                        method="worker",
                        message=str(exc),
                    )
                ],
            )
        self.finished.emit(report)


class ExtractWorker(QObject):
    finished = Signal(bool, str, str)

    def __init__(self, packager: HybridPackager, arch: Path, dest: Path) -> None:
        super().__init__()
        self.packager = packager
        self.arch = arch
        self.dest = dest

    def run(self) -> None:
        ok, msg = self.packager.extract(self.arch, self.dest)
        self.finished.emit(ok, msg, str(self.dest))


class UpdateWorker(QObject):
    done = Signal(object, bool)

    def __init__(self, manual: bool) -> None:
        super().__init__()
        self.manual = manual

    def run(self) -> None:
        res = check_for_updates()
        self.done.emit(res, self.manual)


class StoreFetchWorker(QObject):
    done = Signal(list, bool)

    def run(self) -> None:
        apps, is_live = fetch_store_apps(GITHUB_OWNER)
        self.done.emit(apps, is_live)


class StoreReleaseWorker(QObject):
    done = Signal(object, dict)

    def __init__(self, app_info: StoreApp) -> None:
        super().__init__()
        self.app_info = app_info

    def run(self) -> None:
        info = fetch_latest_release(self.app_info.repo, GITHUB_OWNER)
        self.done.emit(self.app_info, info)


class StoreDownloadWorker(QObject):
    progress = Signal(int, int, str)
    done = Signal(bool, str)

    def __init__(self, url: str, dest: Path, label: str, cancel_event: threading.Event) -> None:
        super().__init__()
        self.url = url
        self.dest = dest
        self.label = label
        self.cancel_event = cancel_event

    def run(self) -> None:
        ok, msg = download_release_file(
            self.url,
            self.dest,
            progress_cb=lambda cur, tot: self.progress.emit(cur, tot, self.label),
            cancel_event=self.cancel_event,
        )
        self.done.emit(ok, msg)


def _build_app_icon() -> QIcon:
    """Build multi-size QIcon from bundled icon.ico and icon.png."""
    icon = QIcon()
    ico = ASSETS_DIR / "icon.ico"
    png = ASSETS_DIR / "icon.png"
    if ico.is_file():
        icon.addFile(str(ico))
    if png.is_file():
        icon.addFile(str(png))
    return icon


class UltraPackWindow(QMainWindow):
    """Main responsive UltraZip window."""

    def __init__(self) -> None:
        super().__init__()
        self._win_icon_applied: bool = False
        self.tr_mgr = Translator("TR")
        self.tools = ToolManager()
        self.engine = CompressionEngine(self.tools)
        self.packager = HybridPackager(self.tools)
        self.last_report: Optional[BatchReport] = None
        self.cancel_event = threading.Event()
        self.pause_event = threading.Event()
        self._worker_thread: Optional[QThread] = None
        self._worker: Optional[CompressionWorker] = None
        self._update_thread: Optional[QThread] = None
        self._update_worker: Optional[UpdateWorker] = None
        self._extract_thread: Optional[QThread] = None
        self._extract_worker: Optional[ExtractWorker] = None
        self._store_fetch_thread: Optional[QThread] = None
        self._store_fetch_worker: Optional[StoreFetchWorker] = None
        self._store_rel_thread: Optional[QThread] = None
        self._store_rel_worker: Optional[StoreReleaseWorker] = None
        self._store_dl_thread: Optional[QThread] = None
        self._store_dl_worker: Optional[StoreDownloadWorker] = None
        self._store_dl_cancel = threading.Event()
        self._store_apps: list[StoreApp] = list(DEFAULT_STORE_APPS)
        self._store_auto_loaded: bool = False
        self._store_is_live: bool = False
        self._adv_expanded: bool = True
        self._last_auto_output: str = ""
        self._custom_output_dir: Optional[Path] = None
        self._last_status_text: str = ""
        self._qt_translator: Optional[QTranslator] = None

        self._setup_icon()
        self.setMinimumSize(820, 620)
        self.resize(1120, 780)
        self.setStyleSheet(DARK_STYLESHEET)

        self._install_qt_translator(self.tr_mgr.lang)
        self._build_ui()
        self._apply_translations()
        self._refresh_tools_table()
        self._start_update_check(manual=False)

    def _setup_icon(self) -> None:
        icon = _build_app_icon()
        if not icon.isNull():
            self.setWindowIcon(icon)

    def showEvent(self, event) -> None:
        super().showEvent(event)
        if os.name == "nt" and not self._win_icon_applied:
            self._win_icon_applied = True
            ico = ASSETS_DIR / "icon.ico"
            if ico.is_file():
                try:
                    user32 = ctypes.windll.user32
                    hwnd = int(self.winId())
                    IMAGE_ICON = 1
                    LR_LOADFROMFILE = 0x0010
                    LR_DEFAULTSIZE = 0x0040
                    WM_SETICON = 0x0080
                    ICON_SMALL = 0
                    ICON_BIG = 1
                    hicon_big = user32.LoadImageW(None, str(ico), IMAGE_ICON, 0, 0, LR_LOADFROMFILE | LR_DEFAULTSIZE)
                    hicon_small = user32.LoadImageW(None, str(ico), IMAGE_ICON, 16, 16, LR_LOADFROMFILE)
                    if hicon_big:
                        user32.SendMessageW(hwnd, WM_SETICON, ICON_BIG, hicon_big)
                    if hicon_small:
                        user32.SendMessageW(hwnd, WM_SETICON, ICON_SMALL, hicon_small)
                except Exception:
                    pass

    def _build_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        root_layout = QVBoxLayout(central)
        root_layout.setContentsMargins(10, 6, 10, 6)
        root_layout.setSpacing(6)

        # Header
        header = QHBoxLayout()
        self.logo_label = QLabel()
        png_path = ASSETS_DIR / "icon.png"
        if png_path.is_file():
            pix = QPixmap(str(png_path)).scaled(30, 30, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            self.logo_label.setPixmap(pix)
        header.addWidget(self.logo_label)

        title_col = QVBoxLayout()
        title_col.setSpacing(0)
        self.title_lbl = QLabel(f"{APP_NAME}  v{VERSION}")
        self.title_lbl.setStyleSheet("font-size: 18px; font-weight: 700; color: #F8FAFC;")
        self.subtitle_lbl = QLabel()
        self.subtitle_lbl.setStyleSheet("font-size: 12px; color: #94A3B8;")
        title_col.addWidget(self.title_lbl)
        title_col.addWidget(self.subtitle_lbl)
        header.addLayout(title_col, 1)

        self.btn_store = QPushButton()
        self.btn_store.setObjectName("storeBtn")
        self.btn_store.clicked.connect(lambda: self.tabs.setCurrentWidget(self.tab_store))
        self.lang_lbl = QLabel()
        self.lang_combo = QComboBox()
        self.lang_combo.addItems(["TR", "EN"])
        self.lang_combo.currentTextChanged.connect(self._on_lang_changed)
        self.btn_updates = QPushButton()
        self.btn_updates.clicked.connect(lambda: self._start_update_check(manual=True))
        self.btn_about = QPushButton()
        self.btn_about.clicked.connect(self._show_about)

        header.addWidget(self.lang_lbl)
        header.addWidget(self.lang_combo)
        header.addWidget(self.btn_updates)
        header.addWidget(self.btn_about)
        root_layout.addLayout(header)

        # Tabs
        self.tabs = QTabWidget()
        root_layout.addWidget(self.tabs, 1)

        # Tab 1: Compress & Pack
        self.tab_compress = QWidget()
        self._build_compress_tab()
        self.tabs.addTab(self.tab_compress, "")

        # Tab 2: Extract
        self.tab_extract = QWidget()
        self._build_extract_tab()
        self.tabs.addTab(self.tab_extract, "")

        # Tab 3: Tools
        self.tab_tools = QWidget()
        self._build_tools_tab()
        self.tabs.addTab(self.tab_tools, "")

        # Tab 4: User Guide
        self.tab_guide = QWidget()
        self._build_guide_tab()
        self.tabs.addTab(self.tab_guide, "")

        # Tab 5: ED App Store (next to User Guide)
        self.tab_store = QWidget()
        self._build_store_tab()
        self.tabs.addTab(self.tab_store, "")
        self.tabs.currentChanged.connect(self._on_tab_changed)

        # Footer
        footer = QHBoxLayout()
        self.footer_dev = QLabel(
            f'{APP_NAME} v{VERSION}  |  {AUTHOR}  |  <a href="{WEBSITE}" style="color:#38BDF8;">{WEBSITE}</a>'
        )
        self.footer_dev.setOpenExternalLinks(True)
        self.footer_dev.setStyleSheet("color: #94A3B8; font-size: 12px;")
        self.footer_update_lbl = QLabel("")
        self.footer_update_lbl.setStyleSheet("color: #34D399; font-size: 12px;")
        footer.addWidget(self.footer_dev)
        footer.addStretch(1)
        footer.addWidget(self.footer_update_lbl)
        root_layout.addLayout(footer)

    def _build_compress_tab(self) -> None:
        main_row = QHBoxLayout(self.tab_compress)
        main_row.setContentsMargins(6, 6, 6, 6)
        main_row.setSpacing(8)

        # Left column: Inputs + Actions + Progress + Resizable Results Table + Summary
        left_col = QVBoxLayout()
        left_col.setSpacing(6)

        self.grp_inputs = QGroupBox()
        inp_layout = QVBoxLayout(self.grp_inputs)
        inp_layout.setSpacing(5)
        self.input_list = DropListWidget()
        self.input_list.setMinimumHeight(76)
        self.input_list.setMaximumHeight(110)
        self.input_list.paths_dropped.connect(self._add_paths)
        inp_layout.addWidget(self.input_list)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(6)
        self.btn_add_folder = QPushButton()
        self.btn_add_folder.setObjectName("primaryBtn")
        self.btn_add_folder.clicked.connect(self._browse_folder)
        self.btn_add_files = QPushButton()
        self.btn_add_files.clicked.connect(self._browse_files)
        self.btn_clear = QPushButton()
        self.btn_clear.clicked.connect(self._clear_inputs)
        self.chk_recursive = QCheckBox()
        self.chk_recursive.setChecked(True)
        btn_row.addWidget(self.btn_add_folder)
        btn_row.addWidget(self.btn_add_files)
        btn_row.addWidget(self.btn_clear)
        btn_row.addStretch(1)
        btn_row.addWidget(self.chk_recursive)
        inp_layout.addLayout(btn_row)

        info_row = QHBoxLayout()
        self.selection_summary_lbl = QLabel()
        self.selection_summary_lbl.setStyleSheet("color: #94A3B8; font-size: 11px; background: transparent;")
        self.auto_detect_lbl = QLabel("")
        self.auto_detect_lbl.setStyleSheet("color: #38BDF8; font-size: 11px; font-weight: 500; background: transparent;")
        info_row.addWidget(self.selection_summary_lbl)
        info_row.addSpacing(8)
        info_row.addWidget(self.auto_detect_lbl, 1)
        inp_layout.addLayout(info_row)
        left_col.addWidget(self.grp_inputs)

        # Actions bar
        act_row = QHBoxLayout()
        act_row.setSpacing(6)
        self.btn_dry_run = QPushButton()
        self.btn_dry_run.setObjectName("primaryBtn")
        self.btn_dry_run.clicked.connect(lambda: self._start_job(dry_run=True))

        self.btn_start = QPushButton()
        self.btn_start.setObjectName("accentBtn")
        self.btn_start.clicked.connect(lambda: self._start_job(dry_run=False))

        self.btn_pause = QPushButton()
        self.btn_pause.setObjectName("warnBtn")
        self.btn_pause.setEnabled(False)
        self.btn_pause.clicked.connect(self._toggle_pause)

        self.btn_cancel = QPushButton()
        self.btn_cancel.setObjectName("dangerBtn")
        self.btn_cancel.setEnabled(False)
        self.btn_cancel.clicked.connect(self._cancel_job)

        self.btn_export_json = QPushButton()
        self.btn_export_json.setEnabled(False)
        self.btn_export_json.clicked.connect(self._export_json)

        self.btn_export_csv = QPushButton()
        self.btn_export_csv.setEnabled(False)
        self.btn_export_csv.clicked.connect(self._export_csv)

        act_row.addWidget(self.btn_dry_run)
        act_row.addWidget(self.btn_start)
        act_row.addWidget(self.btn_pause)
        act_row.addWidget(self.btn_cancel)
        act_row.addStretch(1)
        act_row.addWidget(self.btn_export_json)
        act_row.addWidget(self.btn_export_csv)
        left_col.addLayout(act_row)

        prog_row = QHBoxLayout()
        self.progress_bar = QProgressBar()
        self.status_lbl = QLabel()
        prog_row.addWidget(self.progress_bar, 2)
        prog_row.addWidget(self.status_lbl, 1)
        left_col.addLayout(prog_row)

        self.results_table = QTableWidget(0, 7)
        self.results_table.setAlternatingRowColors(True)
        self.results_table.setMinimumHeight(140)
        self.results_table.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.results_table.setHorizontalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.results_table.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        res_header = self.results_table.horizontalHeader()
        res_header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        res_header.setStretchLastSection(False)
        res_header.setDefaultAlignment(Qt.AlignmentFlag.AlignCenter)
        res_header.setMinimumHeight(38)
        for col_idx, col_w in ((0, 150), (1, 58), (2, 88), (3, 74), (4, 74), (5, 98), (6, 210)):
            self.results_table.setColumnWidth(col_idx, col_w)
        left_col.addWidget(self.results_table, 1)

        self.summary_lbl = QLabel()
        self.summary_lbl.setWordWrap(True)
        self.summary_lbl.setStyleSheet("font-weight: 600; color: #34D399; padding: 2px;")
        left_col.addWidget(self.summary_lbl)

        main_row.addLayout(left_col, 13)

        # Right column: Output Mode + Compression Settings underneath
        right_col = QVBoxLayout()
        right_col.setSpacing(6)

        self.grp_mode = QGroupBox()
        mode_form = QFormLayout(self.grp_mode)
        mode_form.setVerticalSpacing(5)
        mode_form.setHorizontalSpacing(8)
        self.mode_combo = QComboBox()
        self.mode_combo.addItem("", OutputMode.OPTIMIZE.value)
        self.mode_combo.addItem("", OutputMode.ARCHIVE_7Z.value)
        self.mode_combo.addItem("", OutputMode.SFX_EXE.value)
        self.mode_combo.setCurrentIndex(2 if os.name == "nt" else 1)
        self.mode_combo.currentIndexChanged.connect(self._on_mode_changed)

        out_row = QHBoxLayout()
        out_row.setSpacing(6)
        self.out_edit = QLineEdit()
        self.btn_out_browse = QPushButton()
        self.btn_out_browse.clicked.connect(self._browse_output)
        out_row.addWidget(self.out_edit, 1)
        out_row.addWidget(self.btn_out_browse)

        self.lbl_output = QLabel()
        self.lbl_pack_scope = QLabel()
        self.pack_scope_combo = QComboBox()
        self.pack_scope_combo.addItem("", "single")
        self.pack_scope_combo.addItem("", "separate")
        self.pack_scope_combo.setCurrentIndex(1)
        self.pack_scope_combo.currentIndexChanged.connect(self._on_pack_scope_changed)
        self.lbl_mode_desc = QLabel()
        self.lbl_mode_desc.setWordWrap(True)
        self.lbl_mode_desc.setStyleSheet("color: #94A3B8; font-size: 11px; background: transparent;")
        mode_form.addRow(self.mode_combo)
        mode_form.addRow(self.lbl_mode_desc)
        mode_form.addRow(self.lbl_pack_scope, self.pack_scope_combo)
        mode_form.addRow(self.lbl_output, out_row)
        right_col.addWidget(self.grp_mode)

        # Collapsible Compression Settings bar directly under Output Mode
        adv_bar = QFrame()
        adv_bar.setObjectName("advBar")
        adv_bar_layout = QHBoxLayout(adv_bar)
        adv_bar_layout.setContentsMargins(8, 4, 10, 4)
        self.btn_toggle_adv = QPushButton()
        self.btn_toggle_adv.setObjectName("toggleBtn")
        self.btn_toggle_adv.clicked.connect(self._toggle_advanced_options)
        self.adv_summary_lbl = QLabel()
        self.adv_summary_lbl.setStyleSheet("color: #94A3B8; font-size: 11px; background: transparent;")
        adv_bar_layout.addWidget(self.btn_toggle_adv)
        adv_bar_layout.addStretch(1)
        adv_bar_layout.addWidget(self.adv_summary_lbl)
        right_col.addWidget(adv_bar)

        # Compression Settings form under Output Mode (visible by default)
        self.grp_opts = QGroupBox()
        opt_form = QFormLayout(self.grp_opts)
        opt_form.setVerticalSpacing(6)
        opt_form.setHorizontalSpacing(8)
        self.lbl_vcodec = QLabel()
        self.vcodec_combo = QComboBox()
        self.vcodec_combo.addItem("AV1 (NVENC / SVT-AV1)", VideoCodec.AV1.value)
        self.vcodec_combo.addItem("HEVC (x265 / NVENC)", VideoCodec.HEVC.value)
        self.vcodec_combo.setCurrentIndex(1)
        self.vcodec_combo.currentIndexChanged.connect(self._update_option_descriptions)
        self.lbl_vcodec_desc = QLabel()

        self.lbl_vprof = QLabel()
        self.vprof_combo = QComboBox()
        self.vprof_combo.addItem("", VideoProfile.VISUALLY_LOSSLESS.value)
        self.vprof_combo.addItem("", VideoProfile.AGGRESSIVE.value)
        self.vprof_combo.setCurrentIndex(1)
        self.vprof_combo.currentIndexChanged.connect(self._update_option_descriptions)
        self.lbl_vprof_desc = QLabel()

        self.lbl_imgfmt = QLabel()
        self.imgfmt_combo = QComboBox()
        self.imgfmt_combo.addItem("Auto (JXL / AVIF / WebP)", ImageFormat.AUTO.value)
        self.imgfmt_combo.addItem("JPEG XL (.jxl)", ImageFormat.JXL.value)
        self.imgfmt_combo.addItem("AVIF (.avif)", ImageFormat.AVIF.value)
        self.imgfmt_combo.addItem("WebP (.webp)", ImageFormat.WEBP.value)
        self.imgfmt_combo.addItem("Keep Original", ImageFormat.KEEP.value)
        self.imgfmt_combo.currentIndexChanged.connect(self._update_option_descriptions)
        self.lbl_imgfmt_desc = QLabel()

        self.lbl_large_sfx = QLabel()
        self.large_sfx_combo = QComboBox()
        self.large_sfx_combo.addItem("", "auto_7z")
        self.large_sfx_combo.addItem("", "split_sfx")

        self.chk_modern = QCheckBox()
        self.chk_modern.setChecked(True)
        self.chk_gpu = QCheckBox()
        self.chk_gpu.setChecked(True)
        self.chk_gpu.stateChanged.connect(lambda _s: self._update_adv_summary())
        self.chk_audio = QCheckBox()

        opt_form.addRow(self.lbl_vcodec, self.vcodec_combo)
        opt_form.addRow(self.lbl_vprof, self.vprof_combo)
        opt_form.addRow(self.lbl_imgfmt, self.imgfmt_combo)
        opt_form.addRow(self.lbl_large_sfx, self.large_sfx_combo)
        opt_form.addRow(self.chk_modern)
        opt_form.addRow(self.chk_gpu)
        opt_form.addRow(self.chk_audio)
        self.grp_opts.setVisible(self._adv_expanded)
        right_col.addWidget(self.grp_opts)
        right_col.addStretch(1)

        main_row.addLayout(right_col, 9)

    def _build_extract_tab(self) -> None:
        layout = QVBoxLayout(self.tab_extract)
        self.grp_extract = QGroupBox()
        form = QFormLayout(self.grp_extract)

        arch_row = QHBoxLayout()
        self.ext_arch_edit = QLineEdit()
        self.btn_ext_arch = QPushButton()
        self.btn_ext_arch.clicked.connect(self._browse_extract_archive)
        arch_row.addWidget(self.ext_arch_edit, 1)
        arch_row.addWidget(self.btn_ext_arch)

        dest_row = QHBoxLayout()
        self.ext_dest_edit = QLineEdit()
        self.btn_ext_dest = QPushButton()
        self.btn_ext_dest.clicked.connect(self._browse_extract_dest)
        dest_row.addWidget(self.ext_dest_edit, 1)
        dest_row.addWidget(self.btn_ext_dest)

        self.lbl_ext_arch = QLabel()
        self.lbl_ext_dest = QLabel()
        self.btn_do_extract = QPushButton()
        self.btn_do_extract.setObjectName("accentBtn")
        self.btn_do_extract.clicked.connect(self._run_extract)
        self.ext_status_lbl = QLabel()

        form.addRow(self.lbl_ext_arch, arch_row)
        form.addRow(self.lbl_ext_dest, dest_row)
        form.addRow(self.btn_do_extract)
        form.addRow(self.ext_status_lbl)
        layout.addWidget(self.grp_extract)
        layout.addStretch(1)

    def _build_store_tab(self) -> None:
        layout = QVBoxLayout(self.tab_store)
        layout.setSpacing(10)

        top = QHBoxLayout()
        self.store_title_lbl = QLabel()
        self.store_title_lbl.setStyleSheet("font-size: 16px; font-weight: 700; color: #F8FAFC;")
        self.btn_store_refresh = QPushButton()
        self.btn_store_refresh.setObjectName("primaryBtn")
        self.btn_store_refresh.clicked.connect(self._refresh_store_catalog)
        self.btn_store_profile = QPushButton()
        self.btn_store_profile.clicked.connect(
            lambda: QDesktopServices.openUrl(QUrl(f"https://github.com/{GITHUB_OWNER}?tab=repositories"))
        )
        top.addWidget(self.store_title_lbl, 1)
        top.addWidget(self.btn_store_refresh)
        top.addWidget(self.btn_store_profile)
        layout.addLayout(top)

        filter_row = QHBoxLayout()
        self.store_search_edit = QLineEdit()
        self.store_search_edit.setClearButtonEnabled(True)
        self.store_search_edit.textChanged.connect(lambda _t: self._render_store_cards())
        self.store_platform_combo = QComboBox()
        self.store_platform_combo.addItem("", "all")
        self.store_platform_combo.addItem("Windows", "Windows")
        self.store_platform_combo.addItem("Android / TV", "Android")
        self.store_platform_combo.addItem("Chrome", "Chrome")
        self.store_platform_combo.addItem("Linux", "Linux")
        self.store_platform_combo.currentIndexChanged.connect(lambda _i: self._render_store_cards())
        filter_row.addWidget(self.store_search_edit, 1)
        filter_row.addWidget(self.store_platform_combo)
        layout.addLayout(filter_row)

        self.store_scroll = QScrollArea()
        self.store_scroll.setWidgetResizable(True)
        self.store_scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        self.store_grid_host = QWidget()
        self.store_grid = QGridLayout(self.store_grid_host)
        self.store_grid.setSpacing(12)
        self.store_grid.setContentsMargins(2, 4, 8, 8)
        self.store_grid.setColumnStretch(0, 1)
        self.store_grid.setColumnStretch(1, 1)
        self.store_scroll.setWidget(self.store_grid_host)
        layout.addWidget(self.store_scroll, 1)

        dl_row = QHBoxLayout()
        self.store_status_lbl = QLabel("")
        self.store_status_lbl.setStyleSheet("color: #94A3B8; font-size: 12px;")
        self.store_dl_bar = QProgressBar()
        self.store_dl_bar.setVisible(False)
        self.store_dl_bar.setMaximumWidth(260)
        dl_row.addWidget(self.store_status_lbl, 1)
        dl_row.addWidget(self.store_dl_bar)
        layout.addLayout(dl_row)

    def _build_tools_tab(self) -> None:
        layout = QVBoxLayout(self.tab_tools)
        top = QHBoxLayout()
        self.tools_lbl = QLabel()
        self.tools_lbl.setStyleSheet("font-weight: 600; font-size: 14px;")
        self.btn_tools_refresh = QPushButton()
        self.btn_tools_refresh.clicked.connect(self._refresh_tools_table)
        self.btn_tools_install = QPushButton()
        self.btn_tools_install.setObjectName("accentBtn")
        self.btn_tools_install.clicked.connect(self._run_install_script)
        self.btn_tools_copy = QPushButton()
        self.btn_tools_copy.clicked.connect(self._copy_install_script)
        top.addWidget(self.tools_lbl, 1)
        top.addWidget(self.btn_tools_refresh)
        top.addWidget(self.btn_tools_install)
        top.addWidget(self.btn_tools_copy)
        layout.addLayout(top)

        self.tools_table = QTableWidget(0, 4)
        self.tools_table.setAlternatingRowColors(True)
        tools_hdr = self.tools_table.horizontalHeader()
        tools_hdr.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        tools_hdr.setStretchLastSection(True)
        for col_idx, col_w in ((0, 120), (1, 100), (2, 260)):
            self.tools_table.setColumnWidth(col_idx, col_w)
        layout.addWidget(self.tools_table, 1)

    def _build_guide_tab(self) -> None:
        layout = QVBoxLayout(self.tab_guide)
        self.guide_browser = QTextBrowser()
        self.guide_browser.setOpenExternalLinks(True)
        self.guide_browser.setStyleSheet(
            "background-color: #1E293B; border: 1px solid #334155; border-radius: 8px; padding: 12px;"
        )
        layout.addWidget(self.guide_browser, 1)

    def _apply_translations(self) -> None:
        t = self.tr_mgr.t
        self.setWindowTitle(f"{APP_NAME} v{VERSION}")
        self.subtitle_lbl.setText(t("app_subtitle"))
        self.btn_store.setText(t("btn_store_header"))
        self.lang_lbl.setText(t("lang_label"))
        self.btn_updates.setText(t("check_updates"))
        self.btn_about.setText(t("about"))

        self.tabs.setTabText(0, t("tab_compress"))
        self.tabs.setTabText(1, t("tab_extract"))
        self.tabs.setTabText(2, t("tab_tools"))
        self.tabs.setTabText(3, t("tab_guide"))
        self.tabs.setTabText(4, t("tab_store"))
        self.guide_browser.setHtml(t("guide_html"))
        self.btn_toggle_adv.setText(t("adv_options_hide") if self._adv_expanded else t("adv_options_show"))
        self._update_adv_summary()

        self.store_title_lbl.setText(t("store_title"))
        self.btn_store_refresh.setText(t("store_refresh"))
        self.btn_store_profile.setText(t("store_open_profile"))
        self.store_search_edit.setPlaceholderText(t("store_search_ph"))
        self.store_platform_combo.setItemText(0, t("store_filter_all"))
        if self._store_apps:
            self.store_status_lbl.setText(
                t("store_status_live" if self._store_is_live else "store_status_cached", count=len(self._store_apps))
            )
        self._render_store_cards()

        self.grp_inputs.setTitle(t("inputs_title"))
        self.btn_add_files.setText(t("add_files"))
        self.btn_add_folder.setText(t("add_folder"))
        self.btn_clear.setText(t("clear_list"))
        self.chk_recursive.setText(t("recursive"))
        self._update_selection_summary()

        self.grp_mode.setTitle(t("mode_title"))
        self.mode_combo.setItemText(0, t("mode_optimize"))
        self.mode_combo.setItemText(1, t("mode_archive_7z"))
        self.mode_combo.setItemText(2, t("mode_sfx_exe"))
        self.lbl_pack_scope.setText(t("pack_scope_label"))
        self.pack_scope_combo.setItemText(0, t("pack_scope_single"))
        self.pack_scope_combo.setItemText(1, t("pack_scope_separate"))
        self._update_output_label()
        self.btn_out_browse.setText(t("browse"))

        self.grp_opts.setTitle(t("options_title"))
        self.lbl_vcodec.setText(t("video_codec"))
        self.lbl_vprof.setText(t("video_profile"))
        self.vprof_combo.setItemText(0, t("profile_lossless"))
        self.vprof_combo.setItemText(1, t("profile_aggressive"))
        self.lbl_imgfmt.setText(t("image_format"))
        self.imgfmt_combo.setItemText(4, t("img_keep_original"))
        self.lbl_large_sfx.setText(t("large_sfx_label"))
        self.large_sfx_combo.setItemText(0, t("large_sfx_auto_7z"))
        self.large_sfx_combo.setItemText(1, t("large_sfx_split"))
        self.chk_modern.setText(t("convert_modern"))
        self.chk_gpu.setText(t("use_gpu"))
        self.chk_audio.setText(t("reencode_audio"))

        self.btn_dry_run.setText(t("btn_dry_run"))
        self.btn_start.setText(t("btn_start"))
        self.btn_pause.setText(t("btn_resume") if self.pause_event.is_set() else t("btn_pause"))
        self.btn_cancel.setText(t("btn_cancel"))
        self.btn_export_json.setText(t("btn_export_json"))
        self.btn_export_csv.setText(t("btn_export_csv"))
        if not self._worker_thread or not self._worker_thread.isRunning():
            self.status_lbl.setText(t("status_ready"))

        self.results_table.setHorizontalHeaderLabels([
            t("col_file"),
            t("col_category"),
            t("col_status"),
            t("col_before"),
            t("col_after"),
            t("col_saved"),
            t("col_method"),
        ])

        self.grp_extract.setTitle(t("extract_title"))
        self.lbl_ext_arch.setText(t("extract_archive"))
        self.lbl_ext_dest.setText(t("extract_dest"))
        self.btn_ext_arch.setText(t("browse"))
        self.btn_ext_dest.setText(t("browse"))
        self.btn_do_extract.setText(t("extract_btn"))

        self.tools_lbl.setText(t("tools_title"))
        self.btn_tools_refresh.setText(t("tools_refresh"))
        self.btn_tools_install.setText(t("tools_install_now"))
        self.btn_tools_copy.setText(t("tools_copy_ps"))
        self.tools_table.setHorizontalHeaderLabels([
            t("tools_col_name"),
            t("tools_col_status"),
            t("tools_col_purpose"),
            t("tools_col_cmd"),
        ])
        self._update_option_descriptions()
        self._update_auto_detect_label()

    def _on_tab_changed(self, index: int) -> None:
        if index == 2:
            self._refresh_tools_table()
        elif index == 4 and not self._store_auto_loaded:
            self._store_auto_loaded = True
            self._refresh_store_catalog()

    def _toggle_advanced_options(self) -> None:
        self._adv_expanded = not self._adv_expanded
        self.grp_opts.setVisible(self._adv_expanded)
        t = self.tr_mgr.t
        self.btn_toggle_adv.setText(t("adv_options_hide") if self._adv_expanded else t("adv_options_show"))

    def _update_adv_summary(self) -> None:
        vcodec = (self.vcodec_combo.currentData() or "hevc").upper()
        imgfmt = (self.imgfmt_combo.currentData() or "auto").upper()
        gpu = "GPU" if self.chk_gpu.isChecked() else "CPU"
        self.adv_summary_lbl.setText(f"{vcodec} ({gpu})  •  {imgfmt}")

    def _render_store_cards(self) -> None:
        t = self.tr_mgr.t
        while self.store_grid.count():
            item = self.store_grid.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()

        query = self.store_search_edit.text().strip().lower()
        plat_filter = str(self.store_platform_combo.currentData() or "all")
        filtered: list[StoreApp] = []
        for app_info in self._store_apps:
            if plat_filter != "all" and plat_filter.lower() not in app_info.platform.lower():
                continue
            if query and query not in f"{app_info.name} {app_info.repo} {app_info.description}".lower():
                continue
            filtered.append(app_info)

        for idx, app_info in enumerate(filtered):
            card = QFrame()
            card.setObjectName("storeCard")
            cl = QVBoxLayout(card)
            cl.setContentsMargins(14, 12, 14, 12)
            cl.setSpacing(6)

            hdr = QHBoxLayout()
            name_lbl = QLabel(app_info.name)
            name_lbl.setStyleSheet("font-size: 14px; font-weight: 700; color: #F8FAFC; background: transparent;")
            hdr.addWidget(name_lbl, 1)

            if app_info.version:
                ver_lbl = QLabel(app_info.version)
                ver_lbl.setObjectName("versionBadge")
                hdr.addWidget(ver_lbl)

            plat_lbl = QLabel(app_info.platform)
            plat_lbl.setObjectName("pillBadge")
            hdr.addWidget(plat_lbl)
            cl.addLayout(hdr)

            desc_lbl = QLabel(app_info.description or app_info.repo)
            desc_lbl.setWordWrap(True)
            desc_lbl.setStyleSheet("color: #94A3B8; font-size: 12px; background: transparent;")
            cl.addWidget(desc_lbl, 1)

            btn_row = QHBoxLayout()
            if app_info.is_current_app:
                cur_badge = QLabel(t("store_current_badge"))
                cur_badge.setObjectName("currentBadge")
                btn_row.addWidget(cur_badge)
            btn_row.addStretch(1)

            btn_gh = QPushButton(t("store_open_github"))
            btn_gh.clicked.connect(lambda _c=False, url=app_info.repo_url: QDesktopServices.openUrl(QUrl(url)))
            btn_row.addWidget(btn_gh)

            if not app_info.is_current_app:
                btn_dl = QPushButton(t("store_download"))
                btn_dl.setObjectName("accentBtn")
                btn_dl.clicked.connect(lambda _c=False, a=app_info: self._start_store_download(a))
                btn_row.addWidget(btn_dl)
            cl.addLayout(btn_row)

            self.store_grid.addWidget(card, idx // 2, idx % 2)

        spacer_row = (len(filtered) + 1) // 2
        self.store_grid.setRowStretch(spacer_row, 1)

    def _refresh_store_catalog(self) -> None:
        if self._store_fetch_thread and self._store_fetch_thread.isRunning():
            return
        self.btn_store_refresh.setEnabled(False)
        self.store_status_lbl.setText(self.tr_mgr.t("store_status_loading"))
        self._store_fetch_thread = QThread()
        self._store_fetch_worker = StoreFetchWorker()
        self._store_fetch_worker.moveToThread(self._store_fetch_thread)
        self._store_fetch_thread.started.connect(self._store_fetch_worker.run)
        self._store_fetch_worker.done.connect(self._on_store_catalog_loaded)
        self._store_fetch_worker.done.connect(self._store_fetch_thread.quit)
        self._store_fetch_thread.start()

    def _on_store_catalog_loaded(self, apps: list[StoreApp], is_live: bool) -> None:
        self.btn_store_refresh.setEnabled(True)
        self._store_apps = apps
        self._store_is_live = is_live
        t = self.tr_mgr.t
        self.store_status_lbl.setText(
            t("store_status_live" if is_live else "store_status_cached", count=len(apps))
        )
        self._render_store_cards()

    def _start_store_download(self, app_info: StoreApp) -> None:
        if (self._store_rel_thread and self._store_rel_thread.isRunning()) or (
            self._store_dl_thread and self._store_dl_thread.isRunning()
        ):
            return
        self.store_status_lbl.setText(self.tr_mgr.t("store_checking_release", name=app_info.name))
        self._store_rel_thread = QThread()
        self._store_rel_worker = StoreReleaseWorker(app_info)
        self._store_rel_worker.moveToThread(self._store_rel_thread)
        self._store_rel_thread.started.connect(self._store_rel_worker.run)
        self._store_rel_worker.done.connect(self._on_store_release_checked)
        self._store_rel_worker.done.connect(self._store_rel_thread.quit)
        self._store_rel_thread.start()

    def _on_store_release_checked(self, app_info: StoreApp, info: dict) -> None:
        t = self.tr_mgr.t
        if not info.get("found") or not info.get("download_url"):
            target_url = str(info.get("release_url") or app_info.release_url or app_info.repo_url)
            QDesktopServices.openUrl(QUrl(target_url))
            self.store_status_lbl.setText(t("store_no_release_opened", name=app_info.name))
            return

        asset_name = str(info["asset_name"])
        default_dir = Path.home() / "Downloads"
        default_path = str(default_dir / asset_name)
        save_path, _ = QFileDialog.getSaveFileName(self, t("store_download"), default_path)
        if not save_path:
            self.store_status_lbl.setText("")
            return

        self._store_dl_cancel.clear()
        self.store_dl_bar.setValue(0)
        self.store_dl_bar.setVisible(True)
        self.store_status_lbl.setText(t("store_downloading", name=asset_name, pct=0))

        self._store_dl_thread = QThread()
        self._store_dl_worker = StoreDownloadWorker(
            str(info["download_url"]), Path(save_path), asset_name, self._store_dl_cancel
        )
        self._store_dl_worker.moveToThread(self._store_dl_thread)
        self._store_dl_thread.started.connect(self._store_dl_worker.run)
        self._store_dl_worker.progress.connect(self._on_store_download_progress)
        self._store_dl_worker.done.connect(self._on_store_download_done)
        self._store_dl_worker.done.connect(self._store_dl_thread.quit)
        self._store_dl_thread.start()

    def _on_store_download_progress(self, cur: int, tot: int, label: str) -> None:
        pct = int(cur / tot * 100) if tot > 0 else 0
        self.store_dl_bar.setValue(pct)
        self.store_status_lbl.setText(self.tr_mgr.t("store_downloading", name=label, pct=pct))

    def _on_store_download_done(self, ok: bool, msg: str) -> None:
        t = self.tr_mgr.t
        self.store_dl_bar.setVisible(False)
        if ok:
            self.store_status_lbl.setText(t("store_download_done", path=msg))
            ans = QMessageBox.question(
                self,
                APP_NAME,
                t("store_open_folder_q", path=msg),
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            if ans == QMessageBox.StandardButton.Yes:
                QDesktopServices.openUrl(QUrl.fromLocalFile(str(Path(msg).parent)))
        else:
            self.store_status_lbl.setText(msg)
            QMessageBox.warning(self, APP_NAME, msg)

    def _install_qt_translator(self, lang: str) -> None:
        app = QApplication.instance()
        if app is None:
            return
        if self._qt_translator is not None:
            app.removeTranslator(self._qt_translator)
            self._qt_translator = None
        if lang.upper() == "TR":
            tr = QTranslator(self)
            candidates = [
                QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath),
                str(BUNDLE_DIR / "PySide6" / "translations"),
            ]
            for tr_dir in candidates:
                if tr_dir and tr.load("qtbase_tr", tr_dir):
                    app.installTranslator(tr)
                    self._qt_translator = tr
                    break

    def _on_lang_changed(self, code: str) -> None:
        self.tr_mgr.set_lang(code)
        self._install_qt_translator(code)
        self._apply_translations()
        self._refresh_tools_table()

    def _update_selection_summary(self) -> None:
        folders = 0
        files = 0
        for i in range(self.input_list.count()):
            p = Path(self.input_list.item(i).text())
            if p.is_dir():
                folders += 1
            else:
                files += 1
        self.selection_summary_lbl.setText(
            self.tr_mgr.t("selection_summary", folders=folders, files=files)
        )

    def _is_separate_packages(self) -> bool:
        mode = OutputMode(self.mode_combo.currentData())
        return mode in (OutputMode.ARCHIVE_7Z, OutputMode.SFX_EXE) and self.pack_scope_combo.currentData() == "separate"

    def _current_package_ext(self) -> str:
        mode = OutputMode(self.mode_combo.currentData())
        if mode == OutputMode.SFX_EXE:
            return ".exe"
        return ".7z" if self.tools.get("7z").found else ".zip"

    def _update_output_label(self) -> None:
        t = self.tr_mgr.t
        mode = OutputMode(self.mode_combo.currentData())
        if mode == OutputMode.OPTIMIZE:
            self.lbl_output.setText(t("output_path_optimize"))
        elif self._is_separate_packages():
            self.lbl_output.setText(t("output_dir_label"))
        else:
            self.lbl_output.setText(t("output_path"))

    def _suggest_output_path(self, force_update: bool = False) -> None:
        mode = OutputMode(self.mode_combo.currentData())
        is_pkg = mode in (OutputMode.ARCHIVE_7Z, OutputMode.SFX_EXE)
        self.pack_scope_combo.setEnabled(is_pkg)
        self.lbl_pack_scope.setEnabled(is_pkg)
        self._update_output_label()

        cur_out = self.out_edit.text().strip()
        if mode == OutputMode.OPTIMIZE:
            if cur_out and (cur_out == self._last_auto_output or force_update):
                if self._custom_output_dir:
                    suggested = str(self._custom_output_dir)
                    self.out_edit.setText(suggested)
                    self._last_auto_output = suggested
                else:
                    self.out_edit.clear()
                    self._last_auto_output = ""
            return

        if not force_update and cur_out and cur_out != self._last_auto_output:
            # Respect manual edits unless switching mode/scope
            return

        if self.input_list.count() == 0:
            if self._is_separate_packages() and self._custom_output_dir:
                suggested = str(self._custom_output_dir)
                self.out_edit.setText(suggested)
                self._last_auto_output = suggested
            return

        first_path = Path(self.input_list.item(0).text())
        if self._custom_output_dir is not None:
            target_dir = self._custom_output_dir
        elif cur_out and Path(cur_out).exists() and Path(cur_out).is_dir():
            target_dir = Path(cur_out)
        elif cur_out and cur_out != self._last_auto_output and Path(cur_out).suffix.lower() in (".7z", ".exe", ".zip"):
            target_dir = Path(cur_out).parent
        else:
            target_dir = first_path.parent

        if self._is_separate_packages():
            suggested = str(target_dir)
        else:
            ext = self._current_package_ext()
            base_name = input_base_name(first_path)
            suggested = str(resolve_unique_archive_path(target_dir, base_name, ext))

        self.out_edit.setText(suggested)
        self._last_auto_output = suggested

    def _update_option_descriptions(self) -> None:
        t = self.tr_mgr.t
        mode = self.mode_combo.currentData()
        mode_map = {
            OutputMode.SFX_EXE.value: "desc_mode_sfx",
            OutputMode.ARCHIVE_7Z.value: "desc_mode_7z",
            OutputMode.OPTIMIZE.value: "desc_mode_opt",
        }
        self.lbl_mode_desc.setText(t(mode_map.get(mode, "desc_mode_sfx")))

        vcodec = self.vcodec_combo.currentData()
        vcodec_desc = t("desc_vcodec_hevc" if vcodec == VideoCodec.HEVC.value else "desc_vcodec_av1")
        self.lbl_vcodec_desc.setText(vcodec_desc)
        self.vcodec_combo.setToolTip(vcodec_desc)

        vprof = self.vprof_combo.currentData()
        vprof_desc = t("desc_vprof_lossless" if vprof == VideoProfile.VISUALLY_LOSSLESS.value else "desc_vprof_aggr")
        self.lbl_vprof_desc.setText(vprof_desc)
        self.vprof_combo.setToolTip(vprof_desc)

        imgfmt = self.imgfmt_combo.currentData()
        img_map = {
            ImageFormat.AUTO.value: "desc_img_auto",
            ImageFormat.JXL.value: "desc_img_jxl",
            ImageFormat.AVIF.value: "desc_img_avif",
            ImageFormat.WEBP.value: "desc_img_webp",
            ImageFormat.KEEP.value: "desc_img_keep",
        }
        imgfmt_desc = t(img_map.get(imgfmt, "desc_img_auto"))
        self.lbl_imgfmt_desc.setText(imgfmt_desc)
        self.imgfmt_combo.setToolTip(imgfmt_desc)
        self._update_adv_summary()

    def _update_auto_detect_label(self) -> None:
        t = self.tr_mgr.t
        inputs = [Path(self.input_list.item(i).text()) for i in range(self.input_list.count())]
        if not inputs:
            self.auto_detect_lbl.setText("")
            return
        discovered = self.engine.discover_files(inputs, recursive=self.chk_recursive.isChecked())[:500]
        v = sum(1 for src, _ in discovered if classify_file(src) == "video")
        i = sum(1 for src, _ in discovered if classify_file(src) == "image")
        g = len(discovered) - v - i

        if v > 0 and i == 0:
            self.auto_detect_lbl.setText(t("auto_detect_video"))
        elif i > 0 and v == 0:
            self.auto_detect_lbl.setText(t("auto_detect_image"))
        elif v > 0 and i > 0:
            self.auto_detect_lbl.setText(t("auto_detect_mixed", v=v, i=i, g=g))
        elif g > 0:
            self.auto_detect_lbl.setText(t("auto_detect_general"))
        else:
            self.auto_detect_lbl.setText("")

    def _auto_configure_for_inputs(self) -> None:
        inputs = [Path(self.input_list.item(i).text()) for i in range(self.input_list.count())]
        if not inputs:
            self.auto_detect_lbl.setText("")
            return
        discovered = self.engine.discover_files(inputs, recursive=self.chk_recursive.isChecked())[:500]
        v = sum(1 for src, _ in discovered if classify_file(src) == "video")
        i = sum(1 for src, _ in discovered if classify_file(src) == "image")

        if v > 0 and i == 0:
            self.chk_modern.setChecked(True)
        elif i > 0 and v == 0:
            self.chk_modern.setChecked(True)
            self.imgfmt_combo.setCurrentIndex(0)
        elif v > 0 and i > 0:
            self.chk_modern.setChecked(True)
        self._update_auto_detect_label()

    def _on_mode_changed(self) -> None:
        mode = OutputMode(self.mode_combo.currentData())
        self._suggest_output_path(force_update=True)
        self._update_option_descriptions()
        if mode == OutputMode.ARCHIVE_7Z and not self.out_edit.text().strip():
            self.out_edit.setPlaceholderText("e.g. D:\\Backup\\folder.7z")
        elif mode == OutputMode.SFX_EXE and not self.out_edit.text().strip():
            self.out_edit.setPlaceholderText("e.g. D:\\Backup\\folder.exe")
        else:
            self.out_edit.setPlaceholderText("")

    def _on_pack_scope_changed(self) -> None:
        self._suggest_output_path(force_update=True)

    def _add_paths(self, paths: list[str]) -> None:
        existing = {self.input_list.item(i).text() for i in range(self.input_list.count())}
        for p in paths:
            if p not in existing:
                self.input_list.addItem(p)
                existing.add(p)
        self._update_selection_summary()
        self._suggest_output_path()
        self._auto_configure_for_inputs()

    def _clear_inputs(self) -> None:
        self.input_list.clear()
        self._update_selection_summary()
        self._auto_configure_for_inputs()
        if self.out_edit.text().strip() == self._last_auto_output:
            self.out_edit.clear()
            self._last_auto_output = ""

    def _browse_files(self) -> None:
        files, _ = QFileDialog.getOpenFileNames(self, self.tr_mgr.t("add_files"))
        if files:
            self._add_paths(files)

    def _browse_folder(self) -> None:
        t = self.tr_mgr.t
        dialog = QFileDialog(self, t("add_folder"))
        dialog.setFileMode(QFileDialog.FileMode.Directory)
        dialog.setOption(QFileDialog.Option.DontUseNativeDialog, True)
        dialog.setOption(QFileDialog.Option.ShowDirsOnly, True)
        dialog.setLabelText(QFileDialog.DialogLabel.LookIn, t("dlg_look_in"))
        dialog.setLabelText(QFileDialog.DialogLabel.FileName, t("dlg_directory"))
        dialog.setLabelText(QFileDialog.DialogLabel.FileType, t("dlg_file_type"))
        dialog.setLabelText(QFileDialog.DialogLabel.Accept, t("dlg_choose"))
        dialog.setLabelText(QFileDialog.DialogLabel.Reject, t("dlg_cancel"))
        dialog.resize(780, 480)
        for view in dialog.findChildren(QListView):
            view.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        for view in dialog.findChildren(QTreeView):
            view.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
            view.header().resizeSection(0, 280)
        if dialog.exec():
            folders = dialog.selectedFiles()
            if folders:
                self._add_paths(folders)

    def _browse_output(self) -> None:
        mode = OutputMode(self.mode_combo.currentData())
        cur_txt = self.out_edit.text().strip()
        if mode == OutputMode.OPTIMIZE or self._is_separate_packages():
            start_dir = ""
            if self._custom_output_dir:
                start_dir = str(self._custom_output_dir)
            elif cur_txt:
                p = Path(cur_txt)
                start_dir = str(p if p.is_dir() else p.parent)
            elif self.input_list.count() > 0:
                start_dir = str(Path(self.input_list.item(0).text()).parent)
            folder = QFileDialog.getExistingDirectory(self, self.lbl_output.text(), start_dir)
            if folder:
                self._custom_output_dir = Path(folder)
                self.out_edit.setText(folder)
                self._last_auto_output = folder
        else:
            ext = self._current_package_ext()
            base = input_base_name(Path(self.input_list.item(0).text())) if self.input_list.count() > 0 else "archive"
            if self._custom_output_dir:
                start_dir = self._custom_output_dir
            elif cur_txt:
                p = Path(cur_txt)
                start_dir = p if p.is_dir() else p.parent
            elif self.input_list.count() > 0:
                start_dir = Path(self.input_list.item(0).text()).parent
            else:
                start_dir = Path.cwd()
            initial_path = str(resolve_unique_archive_path(start_dir, base, ext))
            file_filter = (
                "7z Archive (*.7z);;ZIP Archive (*.zip)"
                if mode == OutputMode.ARCHIVE_7Z
                else "Self-Extracting EXE (*.exe)"
            )
            path, _ = QFileDialog.getSaveFileName(
                self, self.tr_mgr.t("output_path"), initial_path, file_filter
            )
            if path:
                chosen = Path(path)
                self._custom_output_dir = chosen.parent
                self.out_edit.setText(path)
                if chosen.stem == base or chosen.stem.startswith(f"{base}_"):
                    self._last_auto_output = path
                else:
                    self._last_auto_output = ""

    def _start_job(self, dry_run: bool) -> None:
        t = self.tr_mgr.t
        inputs = [Path(self.input_list.item(i).text()) for i in range(self.input_list.count())]
        if not inputs:
            QMessageBox.warning(self, APP_NAME, t("warn_no_inputs"))
            return

        mode = OutputMode(self.mode_combo.currentData())
        out_txt = self.out_edit.text().strip()
        if not dry_run and mode in (OutputMode.ARCHIVE_7Z, OutputMode.SFX_EXE) and not out_txt:
            QMessageBox.warning(self, APP_NAME, t("warn_no_output"))
            return

        if not dry_run:
            self._refresh_tools_table()
            if mode == OutputMode.SFX_EXE:
                missing_sfx = [n for n in ("7z", "7z.sfx") if not self.tools.get(n).found]
                if missing_sfx:
                    QMessageBox.warning(self, APP_NAME, t("warn_missing_tools", tools=", ".join(missing_sfx)))
                    return
            discovered = self.engine.discover_files(inputs, recursive=self.chk_recursive.isChecked())
            has_video = any(classify_file(src) == "video" for src, _ in discovered)
            if has_video:
                missing_vid = [n for n in ("ffmpeg", "ffprobe") if not self.tools.get(n).found]
                if missing_vid:
                    QMessageBox.warning(self, APP_NAME, t("warn_missing_tools", tools=", ".join(missing_vid)))
                    return

        out_path = Path(out_txt) if out_txt else None
        cfg = CompressionConfig(
            mode=mode,
            output_path=out_path,
            recursive=self.chk_recursive.isChecked(),
            dry_run=dry_run,
            convert_modern=self.chk_modern.isChecked(),
            video_codec=VideoCodec(self.vcodec_combo.currentData()),
            video_profile=VideoProfile(self.vprof_combo.currentData()),
            use_gpu=self.chk_gpu.isChecked(),
            reencode_audio=self.chk_audio.isChecked(),
            image_format=ImageFormat(self.imgfmt_combo.currentData()),
            in_place=(out_path is None and mode == OutputMode.OPTIMIZE),
            separate_packages=self._is_separate_packages(),
            large_sfx_mode=str(self.large_sfx_combo.currentData() or "auto_7z"),
        )

        self.cancel_event.clear()
        self.pause_event.clear()
        self.btn_dry_run.setEnabled(False)
        self.btn_start.setEnabled(False)
        self.btn_pause.setEnabled(True)
        self.btn_pause.setText(t("btn_pause"))
        self.btn_cancel.setEnabled(True)
        self.progress_bar.setValue(0)
        self._last_status_text = t("status_scanning")
        self.status_lbl.setText(self._last_status_text)
        self.results_table.setRowCount(0)

        if self._worker_thread and self._worker_thread.isRunning():
            self._worker_thread.quit()
            self._worker_thread.wait(2000)

        self._worker_thread = QThread()
        self._worker = CompressionWorker(self.engine, inputs, cfg, self.cancel_event, self.pause_event)
        self._worker.moveToThread(self._worker_thread)
        self._worker_thread.started.connect(self._worker.run)
        self._worker.progress.connect(self._on_progress)
        self._worker.finished.connect(self._on_finished)
        self._worker.finished.connect(self._worker_thread.quit)
        self._worker_thread.start()

    def _on_progress(self, current: int, total: int, name: str) -> None:
        if total > 0:
            self.progress_bar.setValue(int(current / total * 100))
        if name == "__PACKING__":
            status_text = self.tr_mgr.t("status_packing")
        elif name.startswith("__PACKING__:"):
            pkg_name = name.split(":", 1)[1]
            status_text = self.tr_mgr.t("status_packing_named", name=pkg_name)
        else:
            status_text = self.tr_mgr.t("status_running", current=current, total=total, name=name)
        self._last_status_text = status_text
        if not self.pause_event.is_set():
            self.status_lbl.setText(status_text)

    def _on_finished(self, report: BatchReport) -> None:
        t = self.tr_mgr.t
        self.last_report = report
        self.pause_event.clear()
        self.btn_dry_run.setEnabled(True)
        self.btn_start.setEnabled(True)
        self.btn_pause.setEnabled(False)
        self.btn_pause.setText(t("btn_pause"))
        self.btn_cancel.setEnabled(False)
        self.btn_export_json.setEnabled(True)
        self.btn_export_csv.setEnabled(True)
        self.progress_bar.setValue(100 if not report.cancelled else self.progress_bar.value())
        self.status_lbl.setText(t("status_cancelled") if report.cancelled else t("status_done"))

        self.results_table.setRowCount(len(report.results))
        for row, r in enumerate(report.results):
            self.results_table.setItem(row, 0, QTableWidgetItem(str(r.source.name)))
            self.results_table.setItem(row, 1, QTableWidgetItem(r.category))
            status_item = QTableWidgetItem(r.status.value)
            if r.status == FileStatus.COMPRESSED:
                status_item.setForeground(QColor("#34D399"))
            elif r.status == FileStatus.FAILED:
                status_item.setForeground(QColor("#F87171"))
            elif r.status == FileStatus.KEPT_ORIGINAL:
                status_item.setForeground(QColor("#FBBF24"))
            self.results_table.setItem(row, 2, status_item)
            self.results_table.setItem(row, 3, QTableWidgetItem(format_bytes(r.original_size)))
            self.results_table.setItem(row, 4, QTableWidgetItem(format_bytes(r.final_size)))
            self.results_table.setItem(row, 5, QTableWidgetItem(f"{format_bytes(r.saved_bytes)} ({r.saved_percent:.1f}%)"))
            self.results_table.setItem(row, 6, QTableWidgetItem(f"{r.method} | {r.message}"))

        ok_cnt = sum(1 for r in report.results if r.status == FileStatus.COMPRESSED)
        kept_cnt = sum(1 for r in report.results if r.status == FileStatus.KEPT_ORIGINAL)
        skip_cnt = sum(1 for r in report.results if r.status == FileStatus.SKIPPED)
        fail_cnt = sum(1 for r in report.results if r.status == FileStatus.FAILED)

        summary = t(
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
        if len(report.archive_paths) > 1:
            summary += "  |  " + t(
                "summary_packages_multi",
                count=len(report.archive_paths),
                size=format_bytes(report.archive_size),
            )
        elif report.archive_path:
            summary += f"  |  {report.archive_path.name} ({format_bytes(report.archive_size)})"
        self.summary_lbl.setText(summary)

    def _toggle_pause(self) -> None:
        t = self.tr_mgr.t
        if self.pause_event.is_set():
            self.pause_event.clear()
            self.btn_pause.setText(t("btn_pause"))
            self.status_lbl.setText(self._last_status_text or t("status_resuming"))
        else:
            self.pause_event.set()
            self.btn_pause.setText(t("btn_resume"))
            self.status_lbl.setText(t("status_paused"))

    def _cancel_job(self) -> None:
        self.pause_event.clear()
        self.cancel_event.set()

    def _export_json(self) -> None:
        if not self.last_report:
            return
        path, _ = QFileDialog.getSaveFileName(self, "JSON", "ultrapack_report.json", "JSON (*.json)")
        if path:
            try:
                export_report_json(self.last_report, Path(path))
                QMessageBox.information(self, APP_NAME, self.tr_mgr.t("report_saved", path=path))
            except OSError as exc:
                QMessageBox.warning(self, APP_NAME, str(exc))

    def _export_csv(self) -> None:
        if not self.last_report:
            return
        path, _ = QFileDialog.getSaveFileName(self, "CSV", "ultrapack_report.csv", "CSV (*.csv)")
        if path:
            try:
                export_report_csv(self.last_report, Path(path))
                QMessageBox.information(self, APP_NAME, self.tr_mgr.t("report_saved", path=path))
            except OSError as exc:
                QMessageBox.warning(self, APP_NAME, str(exc))

    def _browse_extract_archive(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            self.tr_mgr.t("extract_archive"),
            "",
            "Archives (*.7z *.zip *.exe *.zst *.xz);;All Files (*.*)",
        )
        if path:
            self.ext_arch_edit.setText(path)
            if not self.ext_dest_edit.text().strip():
                p = Path(path)
                self.ext_dest_edit.setText(str(p.parent / p.stem))

    def _browse_extract_dest(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, self.tr_mgr.t("extract_dest"))
        if folder:
            self.ext_dest_edit.setText(folder)

    def _run_extract(self) -> None:
        t = self.tr_mgr.t
        arch_txt = self.ext_arch_edit.text().strip()
        dest_txt = self.ext_dest_edit.text().strip()
        if not arch_txt or not dest_txt:
            QMessageBox.warning(self, APP_NAME, t("extract_warn_empty"))
            return
        if self._extract_thread and self._extract_thread.isRunning():
            return

        self.btn_do_extract.setEnabled(False)
        self.ext_status_lbl.setText(t("extract_running"))
        self._extract_thread = QThread()
        self._extract_worker = ExtractWorker(self.packager, Path(arch_txt), Path(dest_txt))
        self._extract_worker.moveToThread(self._extract_thread)
        self._extract_thread.started.connect(self._extract_worker.run)
        self._extract_worker.finished.connect(self._on_extract_finished)
        self._extract_worker.finished.connect(self._extract_thread.quit)
        self._extract_thread.start()

    def _on_extract_finished(self, ok: bool, msg: str, dest: str) -> None:
        self.btn_do_extract.setEnabled(True)
        if ok:
            txt = self.tr_mgr.t("extract_done", dest=dest)
            self.ext_status_lbl.setText(txt)
            QMessageBox.information(self, APP_NAME, txt)
        else:
            self.ext_status_lbl.setText(msg)
            QMessageBox.warning(self, APP_NAME, msg)

    def _refresh_tools_table(self) -> None:
        t = self.tr_mgr.t
        tools = self.tools.refresh()
        items = list(tools.values())
        self.tools_table.setRowCount(len(items))
        for row, info in enumerate(items):
            self.tools_table.setItem(row, 0, QTableWidgetItem(info.name))
            st_item = QTableWidgetItem(t("tools_installed") if info.found else t("tools_missing"))
            st_item.setForeground(QColor("#34D399") if info.found else QColor("#F87171"))
            self.tools_table.setItem(row, 1, st_item)
            self.tools_table.setItem(row, 2, QTableWidgetItem(info.required_for))
            self.tools_table.setItem(row, 3, QTableWidgetItem(info.path or info.install_cmd))

    def _resolve_install_ps(self) -> Path:
        for candidate in (ROOT_DIR / "install_tools.ps1", BUNDLE_DIR / "install_tools.ps1"):
            if candidate.is_file():
                return candidate
        return ROOT_DIR / "install_tools.ps1"

    def _run_install_script(self) -> None:
        ps_path = self._resolve_install_ps()
        if os.name == "nt" and ps_path.is_file():
            subprocess.Popen(
                ["powershell", "-NoExit", "-ExecutionPolicy", "Bypass", "-File", str(ps_path)],
            )
        else:
            self._copy_install_script()

    def _copy_install_script(self) -> None:
        ps_path = self._resolve_install_ps()
        cmd = f'powershell -ExecutionPolicy Bypass -File "{ps_path}"'
        QApplication.clipboard().setText(cmd)
        QMessageBox.information(self, APP_NAME, cmd)

    def _start_update_check(self, manual: bool) -> None:
        if self._update_thread and self._update_thread.isRunning():
            return
        if manual:
            self.footer_update_lbl.setText(self.tr_mgr.t("update_checking"))
        self._update_thread = QThread()
        self._update_worker = UpdateWorker(manual)
        self._update_worker.moveToThread(self._update_thread)
        self._update_thread.started.connect(self._update_worker.run)
        self._update_worker.done.connect(self._on_update_result)
        self._update_worker.done.connect(self._update_thread.quit)
        self._update_thread.start()

    def _on_update_result(self, res: UpdateResult, manual: bool) -> None:
        t = self.tr_mgr.t
        if res.status == "available":
            msg = t("update_available", latest=res.latest_version, current=res.current_version)
            self.footer_update_lbl.setText(msg)
            box = QMessageBox(self)
            box.setWindowTitle(APP_NAME)
            box.setText(f"{msg}\n\n{res.notes}" if res.notes else msg)
            open_btn = box.addButton("GitHub Release", QMessageBox.ButtonRole.AcceptRole)
            box.addButton(QMessageBox.StandardButton.Close)
            box.exec()
            if box.clickedButton() == open_btn:
                QDesktopServices.openUrl(QUrl(res.release_url or RELEASES_PAGE_URL))
        elif res.status == "latest":
            self.footer_update_lbl.setText("")
            if manual:
                QMessageBox.information(self, APP_NAME, t("update_latest", ver=res.current_version))
        else:
            self.footer_update_lbl.setText("")
            if manual:
                QMessageBox.information(self, APP_NAME, t("update_offline"))

    def _show_about(self) -> None:
        t = self.tr_mgr.t
        QMessageBox.information(
            self,
            t("about"),
            t("about_text", app=APP_NAME, ver=VERSION, author=AUTHOR, web=WEBSITE),
        )

    def closeEvent(self, event) -> None:
        self.pause_event.clear()
        self.cancel_event.set()
        self._store_dl_cancel.set()
        for thr in (
            self._update_thread,
            self._extract_thread,
            self._store_fetch_thread,
            self._store_rel_thread,
            self._store_dl_thread,
            self._worker_thread,
        ):
            if thr and thr.isRunning():
                thr.quit()
                thr.wait(2500)
        super().closeEvent(event)


def launch_gui() -> int:
    if os.name == "nt":
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_USER_MODEL_ID)
        except Exception:
            pass
    app = QApplication.instance() or QApplication(sys.argv)
    icon = _build_app_icon()
    if not icon.isNull():
        app.setWindowIcon(icon)
    win = UltraPackWindow()
    win.show()
    return app.exec()
