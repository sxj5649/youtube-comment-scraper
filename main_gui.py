# -*- coding: utf-8 -*-
"""
YouTube 评论全量采集工具 - PySide6 图形界面
"""

import os
import sys
import threading
import time
from datetime import datetime
from typing import List, Optional

from PyQt5.QtCore import Qt, QThread, pyqtSignal as Signal
from PyQt5.QtGui import QColor, QFont
from PyQt5.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

import core_scraper as cs


APP_QSS = """
QMainWindow {
    background-color: #F4F6F9;
}
QWidget {
    font-family: "Microsoft YaHei", "Segoe UI", sans-serif;
    font-size: 13px;
    color: #1F2937;
}
QFrame#Card {
    background-color: #FFFFFF;
    border: 1px solid #E5E7EB;
    border-radius: 10px;
}
QLabel#TitleLabel {
    font-size: 18px;
    font-weight: bold;
    color: #111827;
}
QLabel#SubTitleLabel {
    font-size: 12px;
    color: #6B7280;
}
QLabel#SectionLabel {
    font-weight: bold;
    color: #374151;
}
QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox, QPlainTextEdit {
    background-color: #FFFFFF;
    border: 1px solid #D1D5DB;
    border-radius: 6px;
    padding: 6px 10px;
    selection-background-color: #1677FF;
}
QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus, QPlainTextEdit:focus {
    border: 1px solid #1677FF;
}
QLineEdit:disabled {
    background-color: #F3F4F6;
    color: #9CA3AF;
}
QPushButton {
    background-color: #FFFFFF;
    border: 1px solid #D1D5DB;
    border-radius: 6px;
    padding: 7px 14px;
    font-weight: 500;
}
QPushButton:hover {
    background-color: #F9FAFB;
    border-color: #9CA3AF;
}
QPushButton:disabled {
    background-color: #F3F4F6;
    color: #9CA3AF;
    border-color: #E5E7EB;
}
QPushButton#PrimaryBtn {
    background-color: #1677FF;
    color: #FFFFFF;
    border: none;
    font-weight: bold;
    padding: 8px 20px;
}
QPushButton#PrimaryBtn:hover {
    background-color: #4096FF;
}
QPushButton#PrimaryBtn:disabled {
    background-color: #93C5FD;
}
QPushButton#DangerBtn {
    background-color: #EF4444;
    color: #FFFFFF;
    border: none;
    font-weight: bold;
    padding: 8px 18px;
}
QPushButton#DangerBtn:hover {
    background-color: #F87171;
}
QPushButton#DangerBtn:disabled {
    background-color: #FCA5A5;
}
QPushButton#SuccessBtn {
    background-color: #10B981;
    color: #FFFFFF;
    border: none;
    font-weight: bold;
}
QPushButton#SuccessBtn:hover {
    background-color: #34D399;
}
QPushButton#SuccessBtn:disabled {
    background-color: #A7F3D0;
}
QProgressBar {
    border: 1px solid #E5E7EB;
    border-radius: 6px;
    background-color: #F3F4F6;
    text-align: center;
    height: 20px;
    font-size: 12px;
    color: #1F2937;
}
QProgressBar::chunk {
    background-color: #1677FF;
    border-radius: 5px;
}
QTabWidget::pane {
    border: 1px solid #E5E7EB;
    border-radius: 8px;
    background-color: #FFFFFF;
    top: -1px;
}
QTabBar::tab {
    background: #F3F4F6;
    border: 1px solid #E5E7EB;
    border-bottom: none;
    border-top-left-radius: 6px;
    border-top-right-radius: 6px;
    padding: 7px 16px;
    margin-right: 4px;
    color: #4B5563;
}
QTabBar::tab:selected {
    background: #FFFFFF;
    color: #1677FF;
    font-weight: bold;
}
QTableWidget {
    border: none;
    gridline-color: #F3F4F6;
    alternate-background-color: #FAFBFC;
    selection-background-color: #EFF6FF;
    selection-color: #1E40AF;
}
QHeaderView::section {
    background-color: #F9FAFB;
    color: #374151;
    font-weight: bold;
    border: none;
    border-bottom: 1px solid #E5E7EB;
    border-right: 1px solid #F3F4F6;
    padding: 6px 8px;
}
"""


def get_default_output_dir() -> str:
    """确定默认导出目录：打包为 exe 时使用 exe 所在目录，否则使用脚本所在目录的上级或本目录。"""
    if getattr(sys, "frozen", False):
        base_dir = os.path.dirname(os.path.abspath(sys.executable))
    else:
        base_dir = os.path.dirname(os.path.abspath(__file__))
    out_dir = os.path.join(base_dir, "采集导出结果")
    return out_dir


class NumericTableWidgetItem(QTableWidgetItem):
    """支持按整数大小正确排序的表格项。"""

    def __lt__(self, other):
        try:
            return int(self.data(Qt.UserRole) or 0) < int(other.data(Qt.UserRole) or 0)
        except (TypeError, ValueError):
            return super().__lt__(other)


class CookieDialog(QDialog):
    """可选的高级 Cookie 设置弹窗。"""

    def __init__(self, current_cookie: str, parent=None):
        super().__init__(parent)
        self.setWindowTitle("高级设置：导入 Cookie（可选）")
        self.resize(600, 400)

        layout = QVBoxLayout(self)
        tip = QLabel(
            "说明：\n"
            "1. 普通公开视频的评论区【无需填写 Cookie】即可全量抓取，匿名访问更安全、不消耗个人账号信用。\n"
            "2. 仅当目标视频需要登录（如年龄限制、会员专享内容）时，才需导入 Cookie。\n"
            "3. 支持直接粘贴浏览器 Cookie 插件（如 Cookie-Editor）导出的 JSON 数组，或标准分号分隔字符串。"
        )
        tip.setWordWrap(True)
        tip.setStyleSheet("color: #4B5563; background: #F9FAFB; padding: 10px; border-radius: 6px;")
        layout.addWidget(tip)

        self.editor = QPlainTextEdit()
        self.editor.setPlaceholderText('请粘贴 JSON 格式 Cookie ([{...}]) 或 key=value; 字符串，留空表示匿名访问...')
        self.editor.setPlainText(current_cookie)
        layout.addWidget(self.editor)

        btn_row = QHBoxLayout()
        clear_btn = QPushButton("清空（恢复匿名模式）")
        clear_btn.clicked.connect(self.editor.clear)
        btn_row.addWidget(clear_btn)
        btn_row.addStretch()

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Ok).setText("确定保存")
        buttons.button(QDialogButtonBox.Cancel).setText("取消")
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        btn_row.addWidget(buttons)
        layout.addLayout(btn_row)

    def get_cookie_text(self) -> str:
        return self.editor.toPlainText().strip()


class ScrapeWorker(QThread):
    """后台采集与文件导出工作线程。"""

    log_signal = Signal(str)
    meta_signal = Signal(dict)
    batch_signal = Signal(list, int)
    finished_signal = Signal(bool, str, list, str)  # success, msg, exported_files, primary_excel

    def __init__(
        self,
        url_or_id: str,
        sort_by: str,
        max_comments: int,
        include_replies: bool,
        delay: float,
        proxy_mode: str,
        custom_proxy: str,
        raw_cookie: str,
        output_dir: str,
        export_xlsx: bool,
        export_csv: bool,
        export_json: bool,
        sort_export_by_likes: bool,
    ):
        super().__init__()
        self.url_or_id = url_or_id
        self.sort_by = sort_by
        self.max_comments = max_comments
        self.include_replies = include_replies
        self.delay = delay
        self.proxy_mode = proxy_mode
        self.custom_proxy = custom_proxy
        self.raw_cookie = raw_cookie
        self.output_dir = output_dir
        self.export_xlsx = export_xlsx
        self.export_csv = export_csv
        self.export_json = export_json
        self.sort_export_by_likes = sort_export_by_likes
        self.stop_event = threading.Event()

    def request_stop(self):
        self.stop_event.set()

    def run(self):
        start_ts = time.time()
        exported_files: List[str] = []
        primary_excel = ""

        try:
            proxies = cs.build_proxies(self.proxy_mode, self.custom_proxy)
            if proxies:
                self.log_signal.emit(f"网络代理配置: {proxies.get('https') or proxies.get('http')}")
            else:
                self.log_signal.emit("网络代理配置: 直连 / 无代理")

            cookies = cs.parse_cookies(self.raw_cookie)
            if cookies:
                self.log_signal.emit(f"已加载自定义 Cookie（共 {len(cookies)} 项字段）")
            else:
                self.log_signal.emit("当前使用安全匿名访客模式")

            scraper = cs.YouTubeCommentScraper(
                proxies=proxies,
                cookies=cookies,
                delay=self.delay,
            )

            meta, comments = scraper.scrape(
                url_or_id=self.url_or_id,
                sort_by=self.sort_by,
                max_comments=self.max_comments,
                include_replies=self.include_replies,
                stop_event=self.stop_event,
                on_log=lambda m: self.log_signal.emit(m),
                on_meta=lambda m: self.meta_signal.emit(m),
                on_progress=lambda batch, total: self.batch_signal.emit(batch, total),
            )

            if not comments:
                self.finished_signal.emit(True, "采集完成，但未获取到任何评论数据。", [], "")
                return

            os.makedirs(self.output_dir, exist_ok=True)
            safe_title = cs.sanitize_filename(meta.get("title", ""), max_len=45)
            vid = meta.get("video_id", "video")
            ts_str = datetime.now().strftime("%Y%m%d_%H%M%S")
            base_name = f"{safe_title}_{vid}_{ts_str}"

            if self.export_xlsx:
                xlsx_path = os.path.join(self.output_dir, f"{base_name}.xlsx")
                self.log_signal.emit(f"正在生成 Excel 报表: {xlsx_path}")
                cs.export_to_excel(meta, comments, xlsx_path, sort_by_likes=self.sort_export_by_likes)
                exported_files.append(xlsx_path)
                primary_excel = xlsx_path

            if self.export_csv:
                csv_path = os.path.join(self.output_dir, f"{base_name}.csv")
                self.log_signal.emit(f"正在生成 CSV 文件: {csv_path}")
                cs.export_to_csv(comments, csv_path, sort_by_likes=self.sort_export_by_likes)
                exported_files.append(csv_path)

            if self.export_json:
                json_path = os.path.join(self.output_dir, f"{base_name}.json")
                self.log_signal.emit(f"正在生成 JSON 文件: {json_path}")
                cs.export_to_json(meta, comments, json_path, sort_by_likes=self.sort_export_by_likes)
                exported_files.append(json_path)

            elapsed = time.time() - start_ts
            status_tag = "（已手动提前终止并保存）" if self.stop_event.is_set() else ""
            msg = f"采集完成{status_tag}！共采集 {len(comments)} 条评论，耗时 {elapsed:.1f} 秒。"
            self.log_signal.emit(msg)
            self.finished_signal.emit(True, msg, exported_files, primary_excel)

        except Exception as exc:
            err_msg = f"采集过程中出错: {exc}"
            self.log_signal.emit(f"[错误] {err_msg}")
            self.finished_signal.emit(False, err_msg, exported_files, primary_excel)


class MainWindow(QMainWindow):
    """YouTube 评论采集工具主窗口。"""

    MAX_PREVIEW_ROWS = 2000

    def __init__(self):
        super().__init__()
        self.setWindowTitle("YouTube 评论全量采集工具 (InnerTube 极速版)")
        self.resize(1100, 780)
        self.setMinimumSize(940, 680)

        self.raw_cookie: str = ""
        self.worker: Optional[ScrapeWorker] = None
        self.all_collected: List[dict] = []
        self.last_output_dir: str = get_default_output_dir()
        self.last_excel_path: str = ""
        self.expected_total: int = 0

        self._build_ui()
        self.setStyleSheet(APP_QSS)

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root_layout = QVBoxLayout(central)
        root_layout.setContentsMargins(16, 14, 16, 14)
        root_layout.setSpacing(12)

        # ---------- 顶部标题栏 ----------
        header_row = QHBoxLayout()
        title_box = QVBoxLayout()
        title_box.setSpacing(2)
        title_lbl = QLabel("YouTube 评论全量采集工具")
        title_lbl.setObjectName("TitleLabel")
        sub_lbl = QLabel("基于 YouTube InnerTube 内部协议直连采集 · 支持普通视频 / Shorts · 兼容主评论与楼中楼回复")
        sub_lbl.setObjectName("SubTitleLabel")
        title_box.addWidget(title_lbl)
        title_box.addWidget(sub_lbl)
        header_row.addLayout(title_box)
        header_row.addStretch()

        self.cookie_status_lbl = QLabel("🟢 匿名访客模式（安全推荐）")
        self.cookie_status_lbl.setStyleSheet("color: #059669; font-weight: bold; padding-right: 6px;")
        self.cookie_btn = QPushButton("🍪 高级 Cookie (可选)")
        self.cookie_btn.clicked.connect(self._open_cookie_dialog)
        header_row.addWidget(self.cookie_status_lbl)
        header_row.addWidget(self.cookie_btn)
        root_layout.addLayout(header_row)

        # ---------- 配置卡片 ----------
        cfg_card = QFrame()
        cfg_card.setObjectName("Card")
        cfg_grid = QGridLayout(cfg_card)
        cfg_grid.setContentsMargins(16, 14, 16, 14)
        cfg_grid.setHorizontalSpacing(12)
        cfg_grid.setVerticalSpacing(10)

        # Row 0: 视频链接输入
        cfg_grid.addWidget(QLabel("视频链接 / ID:"), 0, 0)
        url_row = QHBoxLayout()
        url_row.setSpacing(8)
        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("支持标准视频 (watch?v=...)、Shorts、youtu.be 短链接或直接粘贴 11 位视频 ID")
        paste_btn = QPushButton("📋 粘贴")
        paste_btn.clicked.connect(self._paste_url)
        clear_btn = QPushButton("清空")
        clear_btn.clicked.connect(self.url_input.clear)
        url_row.addWidget(self.url_input, 1)
        url_row.addWidget(paste_btn)
        url_row.addWidget(clear_btn)
        cfg_grid.addLayout(url_row, 0, 1, 1, 5)

        # Row 1: 排序、上限、间隔、楼中楼
        cfg_grid.addWidget(QLabel("评论排序:"), 1, 0)
        self.sort_combo = QComboBox()
        self.sort_combo.addItem("最热门评论 (Top)", "top")
        self.sort_combo.addItem("最新评论 (Newest)", "newest")
        cfg_grid.addWidget(self.sort_combo, 1, 1)

        cfg_grid.addWidget(QLabel("采集数量上限:"), 1, 2)
        self.limit_spin = QSpinBox()
        self.limit_spin.setRange(0, 100000)
        self.limit_spin.setValue(0)
        self.limit_spin.setSpecialValueText("0 (全量不限)")
        self.limit_spin.setToolTip("填 0 代表不限制数量，自动翻页全量抓取完毕")
        cfg_grid.addWidget(self.limit_spin, 1, 3)

        cfg_grid.addWidget(QLabel("翻页间隔(秒):"), 1, 4)
        self.delay_spin = QDoubleSpinBox()
        self.delay_spin.setRange(0.0, 10.0)
        self.delay_spin.setSingleStep(0.1)
        self.delay_spin.setValue(0.35)
        self.delay_spin.setToolTip("每次翻页之间暂停时间，建议保持 0.3~0.5 秒避免触发 IP 频控")
        cfg_grid.addWidget(self.delay_spin, 1, 5)

        # Row 2: 代理配置与复选框
        cfg_grid.addWidget(QLabel("网络代理:"), 2, 0)
        proxy_row = QHBoxLayout()
        proxy_row.setSpacing(8)
        self.proxy_combo = QComboBox()
        self.proxy_combo.addItem("自动检测系统代理 (推荐)", "auto")
        self.proxy_combo.addItem("手动指定代理地址", "custom")
        self.proxy_combo.addItem("不使用代理 (直连)", "none")
        self.proxy_combo.currentIndexChanged.connect(self._on_proxy_mode_changed)

        self.proxy_input = QLineEdit()
        self.proxy_input.setPlaceholderText("例如: http://127.0.0.1:17897")
        self.proxy_input.setEnabled(False)
        proxy_row.addWidget(self.proxy_combo)
        proxy_row.addWidget(self.proxy_input, 1)
        cfg_grid.addLayout(proxy_row, 2, 1, 1, 3)

        opts_row = QHBoxLayout()
        opts_row.setSpacing(14)
        self.replies_cb = QCheckBox("采集楼中楼回复")
        self.replies_cb.setChecked(True)
        self.replies_cb.setToolTip("勾选后将展开每一条带回复评论下的二级楼中楼，实现真正全量")
        self.sort_likes_cb = QCheckBox("导出按获赞降序")
        self.sort_likes_cb.setChecked(True)
        opts_row.addWidget(self.replies_cb)
        opts_row.addWidget(self.sort_likes_cb)
        cfg_grid.addLayout(opts_row, 2, 4, 1, 2)

        # Row 3: 输出目录与导出格式
        cfg_grid.addWidget(QLabel("导出目录:"), 3, 0)
        dir_row = QHBoxLayout()
        dir_row.setSpacing(8)
        self.dir_input = QLineEdit(self.last_output_dir)
        browse_btn = QPushButton("选择目录...")
        browse_btn.clicked.connect(self._choose_output_dir)
        dir_row.addWidget(self.dir_input, 1)
        dir_row.addWidget(browse_btn)
        cfg_grid.addLayout(dir_row, 3, 1, 1, 3)

        fmt_row = QHBoxLayout()
        fmt_row.setSpacing(10)
        fmt_lbl = QLabel("导出格式:")
        self.xlsx_cb = QCheckBox("Excel (.xlsx)")
        self.xlsx_cb.setChecked(True)
        self.csv_cb = QCheckBox("CSV")
        self.json_cb = QCheckBox("JSON")
        fmt_row.addWidget(fmt_lbl)
        fmt_row.addWidget(self.xlsx_cb)
        fmt_row.addWidget(self.csv_cb)
        fmt_row.addWidget(self.json_cb)
        cfg_grid.addLayout(fmt_row, 3, 4, 1, 2)

        root_layout.addWidget(cfg_card)

        # ---------- 操作与状态进度卡片 ----------
        ctrl_card = QFrame()
        ctrl_card.setObjectName("Card")
        ctrl_layout = QVBoxLayout(ctrl_card)
        ctrl_layout.setContentsMargins(16, 12, 16, 12)
        ctrl_layout.setSpacing(10)

        btn_bar = QHBoxLayout()
        btn_bar.setSpacing(10)
        self.start_btn = QPushButton("🚀 开始采集")
        self.start_btn.setObjectName("PrimaryBtn")
        self.start_btn.clicked.connect(self._start_scrape)

        self.stop_btn = QPushButton("⏹ 停止并保存")
        self.stop_btn.setObjectName("DangerBtn")
        self.stop_btn.setEnabled(False)
        self.stop_btn.clicked.connect(self._stop_scrape)

        self.open_dir_btn = QPushButton("📂 打开保存目录")
        self.open_dir_btn.clicked.connect(self._open_output_dir)

        self.open_excel_btn = QPushButton("📊 打开最新表格")
        self.open_excel_btn.setObjectName("SuccessBtn")
        self.open_excel_btn.setEnabled(False)
        self.open_excel_btn.clicked.connect(self._open_last_excel)

        btn_bar.addWidget(self.start_btn)
        btn_bar.addWidget(self.stop_btn)
        btn_bar.addStretch()
        btn_bar.addWidget(self.open_dir_btn)
        btn_bar.addWidget(self.open_excel_btn)
        ctrl_layout.addLayout(btn_bar)

        self.video_info_lbl = QLabel("视频信息: 等待开始采集...")
        self.video_info_lbl.setStyleSheet("color: #374151; font-weight: bold;")
        ctrl_layout.addWidget(self.video_info_lbl)

        prog_row = QHBoxLayout()
        prog_row.setSpacing(12)
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.count_lbl = QLabel("已采集: 0 条（主评论: 0 | 回复: 0）")
        self.count_lbl.setMinimumWidth(230)
        self.count_lbl.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        prog_row.addWidget(self.progress_bar, 1)
        prog_row.addWidget(self.count_lbl)
        ctrl_layout.addLayout(prog_row)

        root_layout.addWidget(ctrl_card)

        # ---------- 底部 Tab 区：实时预览 & 运行日志 ----------
        self.tabs = QTabWidget()

        # Tab 1: 评论表格预览
        preview_widget = QWidget()
        preview_layout = QVBoxLayout(preview_widget)
        preview_layout.setContentsMargins(10, 10, 10, 10)
        preview_layout.setSpacing(8)

        search_row = QHBoxLayout()
        self.filter_input = QLineEdit()
        self.filter_input.setPlaceholderText("🔍 输入关键词过滤预览内容（支持按作者或评论文字筛选，仅作用于下方预览表）...")
        self.filter_input.textChanged.connect(self._apply_table_filter)
        self.preview_tip_lbl = QLabel("提示：点击表头可排序（表格最多预览前 2000 条，完整全量数据均会导出保存）")
        self.preview_tip_lbl.setStyleSheet("color: #6B7280; font-size: 12px;")
        search_row.addWidget(self.filter_input, 1)
        search_row.addWidget(self.preview_tip_lbl)
        preview_layout.addLayout(search_row)

        self.table = QTableWidget(0, 8)
        self.table.setHorizontalHeaderLabels(
            ["#", "层级", "评论者", "评论正文", "获赞数", "回复数", "发布时间", "标记"]
        )
        self.table.setAlternatingRowColors(True)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setSortingEnabled(True)
        self.table.verticalHeader().setVisible(False)

        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.Interactive)
        header.setSectionResizeMode(3, QHeaderView.Stretch)
        header.setSectionResizeMode(4, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(5, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(6, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(7, QHeaderView.ResizeToContents)
        self.table.setColumnWidth(2, 160)

        preview_layout.addWidget(self.table)
        self.tabs.addTab(preview_widget, "📋 实时评论预览 (0)")

        # Tab 2: 日志输出
        log_widget = QWidget()
        log_layout = QVBoxLayout(log_widget)
        log_layout.setContentsMargins(10, 10, 10, 10)
        self.log_box = QPlainTextEdit()
        self.log_box.setReadOnly(True)
        self.log_box.setStyleSheet(
            "background-color: #111827; color: #E5E7EB; font-family: Consolas, 'Microsoft YaHei'; font-size: 12px;"
        )
        log_layout.addWidget(self.log_box)
        self.tabs.addTab(log_widget, "🖥 运行日志")

        root_layout.addWidget(self.tabs, 1)

    # ---------- 交互事件 ----------
    def _paste_url(self):
        text = QApplication.clipboard().text().strip()
        if text:
            self.url_input.setText(text)

    def _on_proxy_mode_changed(self):
        mode = self.proxy_combo.currentData()
        self.proxy_input.setEnabled(mode == "custom")

    def _choose_output_dir(self):
        chosen = QFileDialog.getExistingDirectory(self, "选择导出目录", self.dir_input.text())
        if chosen:
            self.dir_input.setText(chosen)

    def _open_cookie_dialog(self):
        dlg = CookieDialog(self.raw_cookie, self)
        if dlg.exec_() == QDialog.Accepted:
            self.raw_cookie = dlg.get_cookie_text()
            parsed = cs.parse_cookies(self.raw_cookie)
            if parsed:
                self.cookie_status_lbl.setText(f"🟡 已配置 Cookie（{len(parsed)} 项）")
                self.cookie_status_lbl.setStyleSheet("color: #D97706; font-weight: bold; padding-right: 6px;")
            else:
                self.cookie_status_lbl.setText("🟢 匿名访客模式（安全推荐）")
                self.cookie_status_lbl.setStyleSheet("color: #059669; font-weight: bold; padding-right: 6px;")

    def _open_output_dir(self):
        path = self.dir_input.text().strip() or self.last_output_dir
        os.makedirs(path, exist_ok=True)
        os.startfile(path)

    def _open_last_excel(self):
        if self.last_excel_path and os.path.exists(self.last_excel_path):
            os.startfile(self.last_excel_path)

    def _append_log(self, msg: str):
        ts = datetime.now().strftime("%H:%M:%S")
        self.log_box.appendPlainText(f"[{ts}] {msg}")

    def _set_running_ui(self, running: bool):
        self.start_btn.setEnabled(not running)
        self.stop_btn.setEnabled(running)
        self.url_input.setEnabled(not running)
        self.sort_combo.setEnabled(not running)
        self.limit_spin.setEnabled(not running)
        self.delay_spin.setEnabled(not running)
        self.proxy_combo.setEnabled(not running)
        self.proxy_input.setEnabled((not running) and self.proxy_combo.currentData() == "custom")
        self.replies_cb.setEnabled(not running)
        self.cookie_btn.setEnabled(not running)

    def _start_scrape(self):
        url_text = self.url_input.text().strip()
        vid = cs.extract_video_id(url_text)
        if not vid:
            QMessageBox.warning(self, "链接格式无效", "请输入正确的 YouTube 视频链接或 11 位视频 ID！")
            return

        if not (self.xlsx_cb.isChecked() or self.csv_cb.isChecked() or self.json_cb.isChecked()):
            QMessageBox.warning(self, "提示", "请至少选择一种导出格式（如 Excel）！")
            return

        out_dir = self.dir_input.text().strip() or get_default_output_dir()
        self.last_output_dir = out_dir
        self.last_excel_path = ""
        self.open_excel_btn.setEnabled(False)

        # 清空旧数据
        self.all_collected = []
        self.expected_total = 0
        self.table.setRowCount(0)
        self.tabs.setTabText(0, "📋 实时评论预览 (0)")
        self.log_box.clear()
        self.video_info_lbl.setText("视频信息: 正在请求解析视频元数据...")
        self.count_lbl.setText("已采集: 0 条（主评论: 0 | 回复: 0）")
        self.progress_bar.setRange(0, 0)  # 未知总量前使用滚动进度动画

        self._set_running_ui(True)
        self._append_log(f"开始任务，目标视频 ID: {vid}")

        self.worker = ScrapeWorker(
            url_or_id=url_text,
            sort_by=self.sort_combo.currentData(),
            max_comments=self.limit_spin.value(),
            include_replies=self.replies_cb.isChecked(),
            delay=self.delay_spin.value(),
            proxy_mode=self.proxy_combo.currentData(),
            custom_proxy=self.proxy_input.text().strip(),
            raw_cookie=self.raw_cookie,
            output_dir=out_dir,
            export_xlsx=self.xlsx_cb.isChecked(),
            export_csv=self.csv_cb.isChecked(),
            export_json=self.json_cb.isChecked(),
            sort_export_by_likes=self.sort_likes_cb.isChecked(),
        )
        self.worker.log_signal.connect(self._append_log)
        self.worker.meta_signal.connect(self._on_meta_received)
        self.worker.batch_signal.connect(self._on_batch_received)
        self.worker.finished_signal.connect(self._on_scrape_finished)
        self.worker.start()

    def _stop_scrape(self):
        if self.worker and self.worker.isRunning():
            self.stop_btn.setEnabled(False)
            self.stop_btn.setText("正在停止...")
            self.worker.request_stop()

    def _on_meta_received(self, meta: dict):
        title = meta.get("title", "未知标题")
        author = meta.get("author", "未知作者")
        views = meta.get("view_count", 0)
        total_txt = meta.get("total_comment_count_text", "未知")
        self.expected_total = meta.get("total_comment_count", 0)

        self.video_info_lbl.setText(
            f"📺 {title}   |   👤 {author}   |   👁 播放: {views:,}   |   💬 总评论数: {total_txt}"
        )

        # 若有上限限制或页面已知总量，切换到精确百分比进度条
        limit = self.limit_spin.value()
        target = limit if limit > 0 else self.expected_total
        if target > 0:
            self.progress_bar.setRange(0, target)
            self.progress_bar.setValue(0)

    def _on_batch_received(self, new_comments: List[dict], total_so_far: int):
        self.all_collected.extend(new_comments)
        main_cnt = sum(1 for c in self.all_collected if c.get("level") == "主评论")
        rep_cnt = len(self.all_collected) - main_cnt
        self.count_lbl.setText(f"已采集: {total_so_far} 条（主评论: {main_cnt} | 回复: {rep_cnt}）")
        self.tabs.setTabText(0, f"📋 实时评论预览 ({total_so_far})")

        if self.progress_bar.maximum() > 0:
            self.progress_bar.setValue(min(total_so_far, self.progress_bar.maximum()))

        # 实时追加到表格（限制预览上限以保持极速渲染）
        if self.table.rowCount() >= self.MAX_PREVIEW_ROWS:
            return

        was_sorting = self.table.isSortingEnabled()
        self.table.setSortingEnabled(False)
        filter_kw = self.filter_input.text().strip().lower()

        for c in new_comments:
            if self.table.rowCount() >= self.MAX_PREVIEW_ROWS:
                break
            row_idx = self.table.rowCount()
            self.table.insertRow(row_idx)

            idx_item = NumericTableWidgetItem(str(row_idx + 1))
            idx_item.setData(Qt.UserRole, row_idx + 1)
            idx_item.setTextAlignment(Qt.AlignCenter)

            lvl = c.get("level", "主评论")
            lvl_item = QTableWidgetItem(lvl)
            lvl_item.setTextAlignment(Qt.AlignCenter)
            if lvl == "回复":
                lvl_item.setForeground(QColor("#6B7280"))

            author_txt = c.get("author", "")
            author_item = QTableWidgetItem(author_txt)

            content_txt = c.get("content", "").replace("\r\n", " ").replace("\n", " ")
            content_item = QTableWidgetItem(content_txt)
            content_item.setToolTip(c.get("content", ""))

            likes_val = c.get("likes", 0)
            likes_item = NumericTableWidgetItem(str(likes_val))
            likes_item.setData(Qt.UserRole, likes_val)
            likes_item.setTextAlignment(Qt.AlignCenter)
            if likes_val >= 100:
                likes_item.setForeground(QColor("#DC2626"))
                likes_item.setFont(QFont("Microsoft YaHei", 9, QFont.Bold))

            rep_val = c.get("replies", 0)
            rep_item = NumericTableWidgetItem(str(rep_val))
            rep_item.setData(Qt.UserRole, rep_val)
            rep_item.setTextAlignment(Qt.AlignCenter)

            time_item = QTableWidgetItem(c.get("published_time", ""))
            time_item.setTextAlignment(Qt.AlignCenter)

            badges = []
            if c.get("is_pinned") == "是":
                badges.append("📌置顶")
            if c.get("is_hearted") == "是":
                badges.append("❤️红心")
            badge_item = QTableWidgetItem(" ".join(badges))
            badge_item.setTextAlignment(Qt.AlignCenter)

            self.table.setItem(row_idx, 0, idx_item)
            self.table.setItem(row_idx, 1, lvl_item)
            self.table.setItem(row_idx, 2, author_item)
            self.table.setItem(row_idx, 3, content_item)
            self.table.setItem(row_idx, 4, likes_item)
            self.table.setItem(row_idx, 5, rep_item)
            self.table.setItem(row_idx, 6, time_item)
            self.table.setItem(row_idx, 7, badge_item)

            if filter_kw:
                match = (filter_kw in author_txt.lower()) or (filter_kw in content_txt.lower())
                self.table.setRowHidden(row_idx, not match)

        self.table.setSortingEnabled(was_sorting)

    def _apply_table_filter(self, text: str):
        kw = text.strip().lower()
        for r in range(self.table.rowCount()):
            if not kw:
                self.table.setRowHidden(r, False)
            else:
                author = (self.table.item(r, 2).text() if self.table.item(r, 2) else "").lower()
                content = (self.table.item(r, 3).text() if self.table.item(r, 3) else "").lower()
                self.table.setRowHidden(r, not (kw in author or kw in content))

    def _on_scrape_finished(self, success: bool, msg: str, exported_files: list, primary_excel: str):
        self._set_running_ui(False)
        self.stop_btn.setText("⏹ 停止并保存")

        if self.progress_bar.maximum() == 0:
            self.progress_bar.setRange(0, 100)
            self.progress_bar.setValue(100 if success else 0)
        elif success:
            self.progress_bar.setValue(self.progress_bar.maximum())

        if primary_excel and os.path.exists(primary_excel):
            self.last_excel_path = primary_excel
            self.open_excel_btn.setEnabled(True)

        if success:
            files_desc = "\n".join(exported_files) if exported_files else "无导出文件"
            QMessageBox.information(self, "采集任务完成", f"{msg}\n\n导出文件位置：\n{files_desc}")
        else:
            QMessageBox.critical(self, "采集出错", f"{msg}\n\n请检查网络代理连接或查看【运行日志】。")


def main():
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    win = MainWindow()
    win.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
