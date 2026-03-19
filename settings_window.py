# -*- coding: utf-8 -*-
"""设置窗口 - 选项卡式设置 UI"""

from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QFont, QColor, QIcon
from PyQt5.QtWidgets import (
    QDialog, QTabWidget, QVBoxLayout, QHBoxLayout, QFormLayout,
    QWidget, QLabel, QLineEdit, QSpinBox, QDoubleSpinBox,
    QComboBox, QCheckBox, QPushButton, QKeySequenceEdit,
    QTextEdit, QTableWidget, QTableWidgetItem, QHeaderView,
    QFileDialog, QMessageBox, QGroupBox, QScrollArea,
    QColorDialog, QSlider, QFrame, QInputDialog,
)
from config import Config, SUPPORTED_LANGUAGES
from history import TranslationHistory


def _make_section(title: str) -> QGroupBox:
    grp = QGroupBox(title)
    grp.setStyleSheet("""
        QGroupBox {
            font-weight: bold; font-size: 13px;
            border: 1px solid #555; border-radius: 6px;
            margin-top: 14px; padding-top: 18px;
        }
        QGroupBox::title {
            subcontrol-origin: margin;
            left: 12px; padding: 0 6px;
        }
    """)
    return grp


class SettingsWindow(QDialog):
    """设置窗口"""

    settings_saved = pyqtSignal()  # 保存后通知主控制器刷新

    def __init__(self, config: Config, history: TranslationHistory, parent=None):
        super().__init__(parent)
        self.cfg = config
        self.history = history
        self.setWindowTitle("屏幕翻译器 - 设置")
        self.setMinimumSize(620, 520)
        self.setWindowFlags(self.windowFlags() | Qt.WindowStaysOnTopHint)

        self._build_ui()
        self._load_values()

        self.setStyleSheet("""
            QDialog { background: #1e1e2e; color: #cdd6f4; }
            QTabWidget::pane { border: 1px solid #444; border-radius: 4px; }
            QTabBar::tab {
                background: #2a2a3e; color: #cdd6f4; padding: 8px 18px;
                border-top-left-radius: 6px; border-top-right-radius: 6px;
                margin-right: 2px;
            }
            QTabBar::tab:selected { background: #3a3a5e; color: #fff; }
            QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox, QTextEdit {
                background: #2a2a3e; color: #cdd6f4; border: 1px solid #555;
                border-radius: 4px; padding: 4px 8px;
            }
            QPushButton {
                background: #3a3a5e; color: #cdd6f4; border: 1px solid #555;
                border-radius: 4px; padding: 6px 16px;
            }
            QPushButton:hover { background: #4a4a7e; }
            QSlider::groove:horizontal {
                height: 6px; background: #2a2a3e; border-radius: 3px;
            }
            QSlider::handle:horizontal {
                width: 16px; height: 16px; margin: -5px 0;
                background: #7a7aff; border-radius: 8px;
            }
            QGroupBox { color: #89b4fa; }
            QLabel { color: #cdd6f4; }
            QTableWidget {
                background: #2a2a3e; color: #cdd6f4;
                gridline-color: #444;
            }
            QHeaderView::section {
                background: #3a3a5e; color: #cdd6f4;
                padding: 4px; border: 1px solid #444;
            }
        """)

    # ═══════════════════════════════════════
    #  UI 构建
    # ═══════════════════════════════════════

    def _build_ui(self):
        layout = QVBoxLayout(self)
        tabs = QTabWidget()

        tabs.addTab(self._build_api_tab(), "🌐 API 设置")
        tabs.addTab(self._build_translate_tab(), "📝 翻译设置")
        tabs.addTab(self._build_monitor_tab(), "🔍 监控设置")
        tabs.addTab(self._build_display_tab(), "🎨 显示设置")
        tabs.addTab(self._build_history_tab(), "📜 历史记录")

        layout.addWidget(tabs)

        # 底部按钮
        btn_row = QHBoxLayout()
        btn_save = QPushButton("💾 保存")
        btn_save.clicked.connect(self._on_save)
        btn_cancel = QPushButton("取消")
        btn_cancel.clicked.connect(self.reject)
        btn_row.addStretch()
        btn_row.addWidget(btn_save)
        btn_row.addWidget(btn_cancel)
        layout.addLayout(btn_row)

    # ─── API 选项卡 ───

    def _build_api_tab(self) -> QWidget:
        w = QWidget()
        form = QFormLayout(w)
        form.setSpacing(12)

        # 顶部配置切换
        row = QHBoxLayout()
        self.cmb_api_profile = QComboBox()
        self.cmb_api_profile.currentIndexChanged.connect(self._on_profile_changed)
        
        btn_save_p = QPushButton("保存为新")
        btn_save_p.clicked.connect(self._save_profile_as_new)
        btn_update_p = QPushButton("更新配置")
        btn_update_p.clicked.connect(self._update_current_profile)
        btn_del_p = QPushButton("删除")
        btn_del_p.clicked.connect(self._delete_current_profile)

        row.addWidget(QLabel("预设:"))
        row.addWidget(self.cmb_api_profile, 1)
        row.addWidget(btn_save_p)
        row.addWidget(btn_update_p)
        row.addWidget(btn_del_p)
        
        form.addRow(row)
        form.addRow(QLabel(" ")) # 空白分隔符

        self.inp_api_url = QLineEdit()
        self.inp_api_url.setPlaceholderText("https://api.openai.com/v1/chat/completions")
        form.addRow("API URL:", self.inp_api_url)

        self.inp_api_key = QLineEdit()
        self.inp_api_key.setEchoMode(QLineEdit.Password)
        self.inp_api_key.setPlaceholderText("sk-...")
        form.addRow("API Key:", self.inp_api_key)

        self.inp_model = QLineEdit()
        self.inp_model.setPlaceholderText("gpt-4o")
        form.addRow("模型名称:", self.inp_model)

        self._loading_profile = False
        return w

    # ─── 翻译选项卡 ───

    def _build_translate_tab(self) -> QWidget:
        w = QWidget()
        form = QFormLayout(w)
        form.setSpacing(12)

        # 顶部配置切换
        row = QHBoxLayout()
        self.cmb_prompt_profile = QComboBox()
        self.cmb_prompt_profile.currentIndexChanged.connect(self._on_prompt_profile_changed)
        
        btn_save_p = QPushButton("保存为新")
        btn_save_p.clicked.connect(self._save_prompt_profile_as_new)
        btn_update_p = QPushButton("更新配置")
        btn_update_p.clicked.connect(self._update_current_prompt_profile)
        btn_del_p = QPushButton("删除")
        btn_del_p.clicked.connect(self._delete_current_prompt_profile)

        row.addWidget(QLabel("提示词预设:"))
        row.addWidget(self.cmb_prompt_profile, 1)
        row.addWidget(btn_save_p)
        row.addWidget(btn_update_p)
        row.addWidget(btn_del_p)
        
        form.addRow(row)
        form.addRow(QLabel(" ")) # 空白分隔符

        self.cmb_mode = QComboBox()
        self.cmb_mode.addItems(["vision - 视觉模型直接翻译", "ocr_ai - 先OCR再AI翻译"])
        form.addRow("翻译模式:", self.cmb_mode)

        self.cmb_source_lang = QComboBox()
        self.cmb_source_lang.addItems(SUPPORTED_LANGUAGES)
        self.cmb_source_lang.setEditable(True)
        form.addRow("源语言:", self.cmb_source_lang)

        self.cmb_target_lang = QComboBox()
        self.cmb_target_lang.addItems(SUPPORTED_LANGUAGES)
        self.cmb_target_lang.setEditable(True)
        form.addRow("目标语言:", self.cmb_target_lang)

        self.txt_trans_prompt = QTextEdit()
        self.txt_trans_prompt.setMaximumHeight(70)
        form.addRow("OCR翻译提示词:", self.txt_trans_prompt)

        self.txt_vision_prompt = QTextEdit()
        self.txt_vision_prompt.setMaximumHeight(70)
        form.addRow("视觉翻译提示词:", self.txt_vision_prompt)

        self.spn_context = QSpinBox()
        self.spn_context.setRange(0, 50)
        self.spn_context.setToolTip("选择 0 代表不携带上下文，否则将把之前翻译的源文本和结果送入模型进行多轮对话参考。")
        form.addRow("参考上下文记录轮数:", self.spn_context)

        self.spn_max_chars = QSpinBox()
        self.spn_max_chars.setRange(10, 5000)
        self.spn_max_chars.setToolTip("开启流式输出时生效。当返回字符大于此值或出现无意义重复时将自动截断并重置。")
        form.addRow("大模型乱码截断字数:", self.spn_max_chars)

        self._loading_prompt_profile = False
        return w

    # ─── 监控选项卡 ───

    def _build_monitor_tab(self) -> QWidget:
        w = QWidget()
        form = QFormLayout(w)
        form.setSpacing(12)

        self.inp_hotkey = QLineEdit()
        self.inp_hotkey.setPlaceholderText("ctrl+alt+t")
        form.addRow("开始/停止快捷键:", self.inp_hotkey)

        self.spn_stable = QDoubleSpinBox()
        self.spn_stable.setRange(0.1, 60.0)
        self.spn_stable.setSingleStep(0.5)
        self.spn_stable.setSuffix(" 秒")
        form.addRow("画面稳定等待时间:", self.spn_stable)

        self.spn_threshold = QDoubleSpinBox()
        self.spn_threshold.setRange(0.1, 100.0)
        self.spn_threshold.setSingleStep(0.5)
        self.spn_threshold.setToolTip("值越小越敏感，推荐 2-10")
        form.addRow("变化阈值 (0-100):", self.spn_threshold)

        self.spn_interval = QDoubleSpinBox()
        self.spn_interval.setRange(0.1, 10.0)
        self.spn_interval.setSingleStep(0.1)
        self.spn_interval.setSuffix(" 秒")
        form.addRow("检测间隔:", self.spn_interval)

        return w

    # ─── 显示选项卡 ───

    def _build_display_tab(self) -> QWidget:
        w = QWidget()
        main_layout = QVBoxLayout(w)

        # 源区域框设置
        grp_src = _make_section("源区域框")
        form_src = QFormLayout()

        self.sld_src_opacity = QSlider(Qt.Horizontal)
        self.sld_src_opacity.setRange(0, 100)
        self.lbl_src_opacity = QLabel("50")
        self.sld_src_opacity.valueChanged.connect(lambda v: self.lbl_src_opacity.setText(str(v)))
        row_src_opa = QHBoxLayout()
        row_src_opa.addWidget(self.sld_src_opacity)
        row_src_opa.addWidget(self.lbl_src_opacity)
        form_src.addRow("透明度 (0-100):", row_src_opa)

        self.spn_src_border = QSpinBox()
        self.spn_src_border.setRange(0, 100)
        form_src.addRow("边框粗细 (0-100):", self.spn_src_border)

        self.btn_src_color = QPushButton("选择颜色")
        self._src_color = "#FF4444"
        self.btn_src_color.clicked.connect(lambda: self._pick_color("source"))
        form_src.addRow("边框颜色:", self.btn_src_color)

        grp_src.setLayout(form_src)
        main_layout.addWidget(grp_src)

        # 翻译结果框设置
        grp_tgt = _make_section("翻译结果框")
        form_tgt = QFormLayout()

        self.sld_tgt_opacity = QSlider(Qt.Horizontal)
        self.sld_tgt_opacity.setRange(0, 100)
        self.lbl_tgt_opacity = QLabel("85")
        self.sld_tgt_opacity.valueChanged.connect(lambda v: self.lbl_tgt_opacity.setText(str(v)))
        row_tgt_opa = QHBoxLayout()
        row_tgt_opa.addWidget(self.sld_tgt_opacity)
        row_tgt_opa.addWidget(self.lbl_tgt_opacity)
        form_tgt.addRow("透明度 (0-100):", row_tgt_opa)

        self.spn_tgt_border = QSpinBox()
        self.spn_tgt_border.setRange(0, 100)
        form_tgt.addRow("边框粗细 (0-100):", self.spn_tgt_border)

        self.btn_tgt_color = QPushButton("选择颜色")
        self._tgt_color = "#4488FF"
        self.btn_tgt_color.clicked.connect(lambda: self._pick_color("target"))
        form_tgt.addRow("边框颜色:", self.btn_tgt_color)

        self.btn_tgt_bg = QPushButton("选择颜色")
        self._tgt_bg = "#1a1a2e"
        self.btn_tgt_bg.clicked.connect(lambda: self._pick_color("target_bg"))
        form_tgt.addRow("背景颜色:", self.btn_tgt_bg)

        self.btn_font_color = QPushButton("选择颜色")
        self._font_color = "#FFFFFF"
        self.btn_font_color.clicked.connect(lambda: self._pick_color("font"))
        form_tgt.addRow("字体颜色:", self.btn_font_color)

        self.spn_font_size = QSpinBox()
        self.spn_font_size.setRange(8, 120)
        form_tgt.addRow("字体大小:", self.spn_font_size)

        self.chk_streaming = QCheckBox("启用流式输出")
        form_tgt.addRow("流式传输:", self.chk_streaming)

        self.chk_auto_expand = QCheckBox("超出高度时自动向右侧拓展框体")
        form_tgt.addRow("自适应排版:", self.chk_auto_expand)

        grp_tgt.setLayout(form_tgt)
        main_layout.addWidget(grp_tgt)
        main_layout.addStretch()

        return w

    # ─── 历史记录选项卡 ───

    def _build_history_tab(self) -> QWidget:
        w = QWidget()
        layout = QVBoxLayout(w)

        # 按钮
        btn_row = QHBoxLayout()
        btn_refresh = QPushButton("🔄 刷新")
        btn_refresh.clicked.connect(self._refresh_history)
        btn_export_json = QPushButton("📤 导出 JSON")
        btn_export_json.clicked.connect(lambda: self._export_history("json"))
        btn_export_csv = QPushButton("📤 导出 CSV")
        btn_export_csv.clicked.connect(lambda: self._export_history("csv"))
        btn_clear = QPushButton("🗑 清空")
        btn_clear.clicked.connect(self._clear_history)
        btn_row.addWidget(btn_refresh)
        btn_row.addWidget(btn_export_json)
        btn_row.addWidget(btn_export_csv)
        btn_row.addWidget(btn_clear)
        btn_row.addStretch()
        layout.addLayout(btn_row)

        # 表格
        self.tbl_history = QTableWidget()
        self.tbl_history.setColumnCount(5)
        self.tbl_history.setHorizontalHeaderLabels(["时间", "模式", "语言", "源文本", "翻译"])
        self.tbl_history.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.tbl_history.setEditTriggers(QTableWidget.NoEditTriggers)
        self.tbl_history.setSelectionBehavior(QTableWidget.SelectRows)
        layout.addWidget(self.tbl_history)

        return w

    # ─── API 配置预设逻辑 ───

    def _on_profile_changed(self, idx: int):
        if hasattr(self, "_loading_profile") and self._loading_profile:
            return
        if idx < 0:
            return
        p = self.cmb_api_profile.itemData(idx)
        if p:
            self.inp_api_url.setText(p.get("api_url", ""))
            self.inp_api_key.setText(p.get("api_key", ""))
            self.inp_model.setText(p.get("model_name", ""))

    def _save_profile_as_new(self):
        name, ok = QInputDialog.getText(self, "保存配置", "请输入新配置名称:")
        if ok and name.strip():
            p = {
                "name": name.strip(),
                "api_url": self.inp_api_url.text().strip(),
                "api_key": self.inp_api_key.text().strip(),
                "model_name": self.inp_model.text().strip(),
            }
            self.cfg["api_profiles"].append(p)
            self._loading_profile = True
            self.cmb_api_profile.addItem(p["name"], userData=p)
            self.cmb_api_profile.setCurrentIndex(self.cmb_api_profile.count() - 1)
            self._loading_profile = False
            QMessageBox.information(self, "成功", "已保存为新配置！")

    def _update_current_profile(self):
        idx = self.cmb_api_profile.currentIndex()
        if idx >= 0:
            p = self.cmb_api_profile.itemData(idx)
            p["api_url"] = self.inp_api_url.text().strip()
            p["api_key"] = self.inp_api_key.text().strip()
            p["model_name"] = self.inp_model.text().strip()
            self.cmb_api_profile.setItemData(idx, p)
            self.cfg["api_profiles"][idx] = p
            QMessageBox.information(self, "成功", "当前配置已更新！")

    def _delete_current_profile(self):
        if self.cmb_api_profile.count() <= 1:
            QMessageBox.warning(self, "无法删除", "必须保留至少一个配置！")
            return
        idx = self.cmb_api_profile.currentIndex()
        if idx >= 0:
            name = self.cmb_api_profile.itemText(idx)
            ret = QMessageBox.question(self, "删除配置", f"确定删除配置 '{name}' 吗？")
            if ret == QMessageBox.Yes:
                self.cfg["api_profiles"].pop(idx)
                self._loading_profile = True
                self.cmb_api_profile.removeItem(idx)
                self._loading_profile = False
                self._on_profile_changed(self.cmb_api_profile.currentIndex())

    # ─── 提示词配置预设逻辑 ───

    def _on_prompt_profile_changed(self, idx: int):
        if hasattr(self, "_loading_prompt_profile") and self._loading_prompt_profile:
            return
        if idx < 0:
            return
        p = self.cmb_prompt_profile.itemData(idx)
        if p:
            self.txt_trans_prompt.setPlainText(p.get("translation_prompt", ""))
            self.txt_vision_prompt.setPlainText(p.get("vision_prompt", ""))

    def _save_prompt_profile_as_new(self):
        name, ok = QInputDialog.getText(self, "保存提示词配置", "请输入新提示词配置名称:")
        if ok and name.strip():
            p = {
                "name": name.strip(),
                "translation_prompt": self.txt_trans_prompt.toPlainText(),
                "vision_prompt": self.txt_vision_prompt.toPlainText(),
            }
            self.cfg["prompt_profiles"].append(p)
            self._loading_prompt_profile = True
            self.cmb_prompt_profile.addItem(p["name"], userData=p)
            self.cmb_prompt_profile.setCurrentIndex(self.cmb_prompt_profile.count() - 1)
            self._loading_prompt_profile = False
            QMessageBox.information(self, "成功", "已保存为新提示词配置！")

    def _update_current_prompt_profile(self):
        idx = self.cmb_prompt_profile.currentIndex()
        if idx >= 0:
            p = self.cmb_prompt_profile.itemData(idx)
            p["translation_prompt"] = self.txt_trans_prompt.toPlainText()
            p["vision_prompt"] = self.txt_vision_prompt.toPlainText()
            self.cmb_prompt_profile.setItemData(idx, p)
            self.cfg["prompt_profiles"][idx] = p
            QMessageBox.information(self, "成功", "当前提示词配置已更新！")

    def _delete_current_prompt_profile(self):
        if self.cmb_prompt_profile.count() <= 1:
            QMessageBox.warning(self, "无法删除", "必须保留至少一个提示词配置！")
            return
        idx = self.cmb_prompt_profile.currentIndex()
        if idx >= 0:
            name = self.cmb_prompt_profile.itemText(idx)
            ret = QMessageBox.question(self, "删除配置", f"确定删除提示词 '{name}' 吗？")
            if ret == QMessageBox.Yes:
                self.cfg["prompt_profiles"].pop(idx)
                self._loading_prompt_profile = True
                self.cmb_prompt_profile.removeItem(idx)
                self._loading_prompt_profile = False
                self._on_prompt_profile_changed(self.cmb_prompt_profile.currentIndex())
                
    # ═══════════════════════════════════════
    #  值 加载 / 保存
    # ═══════════════════════════════════════

    def _load_values(self):
        c = self.cfg

        self._loading_profile = True
        self.cmb_api_profile.clear()
        for p in c["api_profiles"]:
            self.cmb_api_profile.addItem(p["name"], userData=p)
        
        idx = c.get("current_profile_index", 0)
        if idx < 0 or idx >= self.cmb_api_profile.count():
            idx = 0
        self.cmb_api_profile.setCurrentIndex(idx)
        self._loading_profile = False

        # 触发一次手动填充
        self._on_profile_changed(idx)

        idx2 = 0 if c["translation_mode"] == "vision" else 1
        self.cmb_mode.setCurrentIndex(idx2)

        self._set_combo(self.cmb_source_lang, c["source_language"])
        self._set_combo(self.cmb_target_lang, c["target_language"])

        self._loading_prompt_profile = True
        self.cmb_prompt_profile.clear()
        for p in c["prompt_profiles"]:
            self.cmb_prompt_profile.addItem(p["name"], userData=p)
        
        idx_p = c.get("current_prompt_profile_index", 0)
        if idx_p < 0 or idx_p >= self.cmb_prompt_profile.count():
            idx_p = 0
        self.cmb_prompt_profile.setCurrentIndex(idx_p)
        self._loading_prompt_profile = False

        self._on_prompt_profile_changed(idx_p)

        self.spn_context.setValue(c.get("context_history_count", 0))
        self.spn_max_chars.setValue(c.get("max_translation_chars", 500))

        self.inp_hotkey.setText(c["hotkey"])
        self.spn_stable.setValue(c["stable_wait_seconds"])
        self.spn_threshold.setValue(c["change_threshold"])
        self.spn_interval.setValue(c["check_interval"])

        self.sld_src_opacity.setValue(c["source_opacity"])
        self.spn_src_border.setValue(c["source_border_width"])
        self._src_color = c["source_border_color"]
        self._update_color_btn(self.btn_src_color, self._src_color)

        self.sld_tgt_opacity.setValue(c["target_opacity"])
        self.spn_tgt_border.setValue(c["target_border_width"])
        self._tgt_color = c["target_border_color"]
        self._update_color_btn(self.btn_tgt_color, self._tgt_color)
        self._tgt_bg = c["target_bg_color"]
        self._update_color_btn(self.btn_tgt_bg, self._tgt_bg)
        self._font_color = c["target_font_color"]
        self._update_color_btn(self.btn_font_color, self._font_color)

        self.spn_font_size.setValue(c["target_font_size"])
        self.chk_streaming.setChecked(c["streaming_output"])
        self.chk_auto_expand.setChecked(c.get("auto_expand_target", True))

        self._refresh_history()

    def _on_save(self):
        c = self.cfg

        c["current_profile_index"] = self.cmb_api_profile.currentIndex()
        c["api_url"] = self.inp_api_url.text().strip()
        c["api_key"] = self.inp_api_key.text().strip()
        c["model_name"] = self.inp_model.text().strip()

        # 自动同步更新到当前预设上
        idx = self.cmb_api_profile.currentIndex()
        if idx >= 0:
            p = self.cmb_api_profile.itemData(idx)
            p["api_url"] = c["api_url"]
            p["api_key"] = c["api_key"]
            p["model_name"] = c["model_name"]
            c["api_profiles"][idx] = p

        c["translation_mode"] = "vision" if self.cmb_mode.currentIndex() == 0 else "ocr_ai"
        c["source_language"] = self.cmb_source_lang.currentText()
        c["target_language"] = self.cmb_target_lang.currentText()
        c["translation_prompt"] = self.txt_trans_prompt.toPlainText()
        c["vision_prompt"] = self.txt_vision_prompt.toPlainText()
        c["context_history_count"] = self.spn_context.value()
        c["max_translation_chars"] = self.spn_max_chars.value()

        c["current_prompt_profile_index"] = self.cmb_prompt_profile.currentIndex()
        idx_p = self.cmb_prompt_profile.currentIndex()
        if idx_p >= 0:
            p = self.cmb_prompt_profile.itemData(idx_p)
            p["translation_prompt"] = c["translation_prompt"]
            p["vision_prompt"] = c["vision_prompt"]
            c["prompt_profiles"][idx_p] = p

        c["hotkey"] = self.inp_hotkey.text().strip()
        c["stable_wait_seconds"] = self.spn_stable.value()
        c["change_threshold"] = self.spn_threshold.value()
        c["check_interval"] = self.spn_interval.value()

        c["source_opacity"] = self.sld_src_opacity.value()
        c["source_border_width"] = self.spn_src_border.value()
        c["source_border_color"] = self._src_color

        c["target_opacity"] = self.sld_tgt_opacity.value()
        c["target_border_width"] = self.spn_tgt_border.value()
        c["target_border_color"] = self._tgt_color
        c["target_bg_color"] = self._tgt_bg
        c["target_font_color"] = self._font_color
        c["target_font_size"] = self.spn_font_size.value()
        c["streaming_output"] = self.chk_streaming.isChecked()
        c["auto_expand_target"] = self.chk_auto_expand.isChecked()

        c.save()
        self.settings_saved.emit()
        self.accept()

    # ═══════════════════════════════════════
    #  辅助方法
    # ═══════════════════════════════════════

    @staticmethod
    def _set_combo(combo: QComboBox, value: str):
        idx = combo.findText(value)
        if idx >= 0:
            combo.setCurrentIndex(idx)
        else:
            combo.setCurrentText(value)

    def _pick_color(self, target: str):
        cur = {"source": self._src_color, "target": self._tgt_color,
               "target_bg": self._tgt_bg, "font": self._font_color}.get(target, "#FFF")
        color = QColorDialog.getColor(QColor(cur), self, "选择颜色")
        if color.isValid():
            name = color.name()
            if target == "source":
                self._src_color = name
                self._update_color_btn(self.btn_src_color, name)
            elif target == "target":
                self._tgt_color = name
                self._update_color_btn(self.btn_tgt_color, name)
            elif target == "target_bg":
                self._tgt_bg = name
                self._update_color_btn(self.btn_tgt_bg, name)
            elif target == "font":
                self._font_color = name
                self._update_color_btn(self.btn_font_color, name)

    @staticmethod
    def _update_color_btn(btn: QPushButton, color: str):
        btn.setStyleSheet(
            f"QPushButton {{ background: {color}; color: {'#000' if QColor(color).lightness() > 128 else '#fff'}; "
            f"border: 1px solid #555; border-radius: 4px; padding: 6px 16px; }}"
        )
        btn.setText(color)

    def _refresh_history(self):
        records = self.history.get_all()
        self.tbl_history.setRowCount(len(records))
        for i, r in enumerate(reversed(records)):
            self.tbl_history.setItem(i, 0, QTableWidgetItem(r.get("timestamp", "")))
            self.tbl_history.setItem(i, 1, QTableWidgetItem(r.get("mode", "")))
            lang = f'{r.get("source_language", "")} → {r.get("target_language", "")}'
            self.tbl_history.setItem(i, 2, QTableWidgetItem(lang))
            src = r.get("source_text", "")
            if len(src) > 80:
                src = src[:80] + "…"
            self.tbl_history.setItem(i, 3, QTableWidgetItem(src))
            tgt = r.get("translated_text", "")
            if len(tgt) > 80:
                tgt = tgt[:80] + "…"
            self.tbl_history.setItem(i, 4, QTableWidgetItem(tgt))

    def _export_history(self, fmt: str):
        if fmt == "json":
            path, _ = QFileDialog.getSaveFileName(self, "导出 JSON", "translation_history.json",
                                                   "JSON Files (*.json)")
            if path:
                self.history.export_json(path)
                QMessageBox.information(self, "导出成功", f"已导出到: {path}")
        else:
            path, _ = QFileDialog.getSaveFileName(self, "导出 CSV", "translation_history.csv",
                                                   "CSV Files (*.csv)")
            if path:
                self.history.export_csv(path)
                QMessageBox.information(self, "导出成功", f"已导出到: {path}")

    def _clear_history(self):
        ret = QMessageBox.question(self, "确认清空", "确定要清空所有翻译历史记录吗？",
                                    QMessageBox.Yes | QMessageBox.No)
        if ret == QMessageBox.Yes:
            self.history.clear()
            self._refresh_history()
