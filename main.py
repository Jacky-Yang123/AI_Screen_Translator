# -*- coding: utf-8 -*-
"""屏幕翻译器 - 主入口"""

import sys
import os

# 确保模块搜索路径正确
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QIcon, QFont
from PyQt5.QtWidgets import (
    QApplication, QSystemTrayIcon, QMenu, QAction, QMessageBox,
)

from config import Config
from history import TranslationHistory
from overlay import SourceOverlay, TranslationOverlay
from settings_window import SettingsWindow
from main_controller import MainController


class ScreenTranslatorApp:
    """应用程序主类"""

    def __init__(self):
        self.app = QApplication(sys.argv)
        self.app.setQuitOnLastWindowClosed(False)

        # 设置全局中文字体防止乱码
        font = QFont("Microsoft YaHei", 9)
        self.app.setFont(font)

        # 全局深色样式
        self.app.setStyleSheet("""
            QToolTip {
                background: #2a2a3e; color: #cdd6f4;
                border: 1px solid #555; padding: 4px;
            }
        """)

        # 加载配置和历史
        self.config = Config()
        self.history = TranslationHistory()

        # 创建覆盖框
        self.source_overlay = SourceOverlay()
        self.trans_overlay = TranslationOverlay()

        # 应用配置
        self._apply_config_to_overlays()

        # 恢复窗口位置和大小
        sg = self.config["source_geometry"]
        self.source_overlay.setGeometry(sg[0], sg[1], sg[2], sg[3])
        tg = self.config["target_geometry"]
        self.trans_overlay.setGeometry(tg[0], tg[1], tg[2], tg[3])

        # 创建主控制器
        self.controller = MainController(
            self.config, self.history,
            self.source_overlay, self.trans_overlay,
        )

        # 系统托盘
        self._setup_tray()

        # 显示窗口
        self.source_overlay.show()
        self.trans_overlay.show()

        # 连接覆盖框的几何变化信号，延迟保存
        self._save_timer = QTimer()
        self._save_timer.setSingleShot(True)
        self._save_timer.setInterval(1000)
        self._save_timer.timeout.connect(self.controller.save_geometry)
        self.source_overlay.geometry_changed.connect(self._save_timer.start)
        self.trans_overlay.geometry_changed.connect(self._save_timer.start)

    def _apply_config_to_overlays(self):
        c = self.config

        self.source_overlay.set_border_width(c["source_border_width"])
        self.source_overlay.set_opacity_pct(c["source_opacity"])
        self.source_overlay.set_border_color(c["source_border_color"])

        self.trans_overlay.set_border_width(c["target_border_width"])
        self.trans_overlay.set_opacity_pct(c["target_opacity"])
        self.trans_overlay.set_border_color(c["target_border_color"])
        self.trans_overlay.set_bg_color(c["target_bg_color"])
        self.trans_overlay.set_font_color(c["target_font_color"])
        self.trans_overlay.set_font_size(c["target_font_size"])

    def _setup_tray(self):
        self.tray = QSystemTrayIcon(self.app)
        # 使用默认图标（不依赖外部文件）
        from PyQt5.QtGui import QPixmap, QPainter, QColor
        pix = QPixmap(32, 32)
        pix.fill(Qt.transparent)
        p = QPainter(pix)
        p.setBrush(QColor("#7a7aff"))
        p.setPen(Qt.NoPen)
        p.drawRoundedRect(2, 2, 28, 28, 6, 6)
        p.setPen(QColor("#fff"))
        f = QFont("Arial", 16, QFont.Bold)
        p.setFont(f)
        p.drawText(pix.rect(), Qt.AlignCenter, "译")
        p.end()
        self.tray.setIcon(QIcon(pix))
        self.tray.setToolTip("屏幕翻译器")

        menu = QMenu()

        act_toggle = QAction("▶ 开始/停止翻译", menu)
        act_toggle.triggered.connect(self.controller.toggle_monitoring)
        menu.addAction(act_toggle)

        menu.addSeparator()

        act_settings = QAction("⚙ 设置", menu)
        act_settings.triggered.connect(self._open_settings)
        menu.addAction(act_settings)

        act_show = QAction("👁 显示/隐藏窗口", menu)
        act_show.triggered.connect(self._toggle_overlays)
        menu.addAction(act_show)

        menu.addSeparator()

        act_quit = QAction("❌ 退出", menu)
        act_quit.triggered.connect(self._quit)
        menu.addAction(act_quit)

        self.tray.setContextMenu(menu)
        self.tray.show()

        # 双击托盘图标打开设置
        self.tray.activated.connect(self._on_tray_activated)

    def _on_tray_activated(self, reason):
        if reason == QSystemTrayIcon.DoubleClick:
            self._open_settings()

    def _open_settings(self):
        dlg = SettingsWindow(self.config, self.history)
        dlg.settings_saved.connect(self.controller.refresh_settings)
        dlg.exec_()

    def _toggle_overlays(self):
        if self.source_overlay.isVisible():
            self.source_overlay.hide()
            self.trans_overlay.hide()
        else:
            self.source_overlay.show()
            self.trans_overlay.show()

    def _quit(self):
        self.controller.cleanup()
        self.tray.hide()
        self.app.quit()

    def run(self):
        hotkey = self.config["hotkey"]
        self.tray.showMessage(
            "屏幕翻译器已启动",
            f"按 {hotkey} 开始/停止翻译\n右键托盘图标打开菜单",
            QSystemTrayIcon.Information,
            3000,
        )
        return self.app.exec_()


def main():
    app = ScreenTranslatorApp()
    sys.exit(app.run())


if __name__ == "__main__":
    main()
