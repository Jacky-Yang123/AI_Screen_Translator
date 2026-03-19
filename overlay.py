# -*- coding: utf-8 -*-
"""覆盖框模块 - 源区域框 + 翻译结果框（置顶、透明、可拖拽调整大小）"""

from PyQt5.QtCore import Qt, QPoint, QRect, pyqtSignal, QSize
from PyQt5.QtGui import QPainter, QColor, QFont, QPen, QBrush, QCursor
from PyQt5.QtWidgets import QWidget, QLabel, QVBoxLayout, QSizeGrip, QApplication

# 调整大小的边距
RESIZE_MARGIN = 8


class _DraggableOverlay(QWidget):
    """可拖拽、可调整大小的置顶无边框透明窗口基类"""

    geometry_changed = pyqtSignal()  # 窗口移动/缩放时发射

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowFlags(
            Qt.FramelessWindowHint
            | Qt.WindowStaysOnTopHint
            | Qt.Tool
        )
        self.setAttribute(Qt.WA_TranslucentBackground, True)

        self._drag_pos = None
        self._resizing = False
        self._resize_edge = None
        self._border_width = 3
        self._opacity_pct = 50  # 0-100

    # ─── 边框 & 透明度设置 ───

    def set_border_width(self, w: int):
        self._border_width = max(0, min(100, w))
        self.update()

    def set_opacity_pct(self, pct: int):
        self._opacity_pct = max(0, min(100, pct))
        self.update()

    # ─── 拖拽 & 缩放 ───

    def _edge_at(self, pos):
        """判断鼠标所在的边缘方向"""
        r = self.rect()
        m = RESIZE_MARGIN
        edges = 0
        if pos.x() < m:
            edges |= 1  # left
        elif pos.x() > r.width() - m:
            edges |= 2  # right
        if pos.y() < m:
            edges |= 4  # top
        elif pos.y() > r.height() - m:
            edges |= 8  # bottom
        return edges

    def _update_cursor(self, edges):
        if edges in (1, 2):
            self.setCursor(Qt.SizeHorCursor)
        elif edges in (4, 8):
            self.setCursor(Qt.SizeVerCursor)
        elif edges in (5, 10):  # top-left, bottom-right
            self.setCursor(Qt.SizeFDiagCursor)
        elif edges in (6, 9):  # top-right, bottom-left
            self.setCursor(Qt.SizeBDiagCursor)
        else:
            self.setCursor(Qt.ArrowCursor)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            edges = self._edge_at(event.pos())
            if edges:
                self._resizing = True
                self._resize_edge = edges
                self._drag_pos = event.globalPos()
                self._start_geo = self.geometry()
            else:
                self._resizing = False
                self._drag_pos = event.globalPos() - self.frameGeometry().topLeft()

    def mouseMoveEvent(self, event):
        if self._drag_pos is None:
            self._update_cursor(self._edge_at(event.pos()))
            return
        if self._resizing and self._resize_edge:
            delta = event.globalPos() - self._drag_pos
            geo = QRect(self._start_geo)
            e = self._resize_edge
            if e & 1:  # left
                geo.setLeft(geo.left() + delta.x())
            if e & 2:  # right
                geo.setRight(geo.right() + delta.x())
            if e & 4:  # top
                geo.setTop(geo.top() + delta.y())
            if e & 8:  # bottom
                geo.setBottom(geo.bottom() + delta.y())
            if geo.width() >= 60 and geo.height() >= 40:
                self.setGeometry(geo)
                self.geometry_changed.emit()
        else:
            self.move(event.globalPos() - self._drag_pos)
            self.geometry_changed.emit()

    def mouseReleaseEvent(self, event):
        self._drag_pos = None
        self._resizing = False
        self._resize_edge = None
        self.geometry_changed.emit()

    def get_inner_rect(self):
        """返回去掉边框后的内部区域（屏幕坐标）"""
        bw = self._border_width
        geo = self.geometry()
        return QRect(geo.x() + bw, geo.y() + bw,
                     geo.width() - 2 * bw, geo.height() - 2 * bw)

    def _handle_rect(self):
        """右上角拖拽手柄区域"""
        bw = self._border_width
        r = 6
        cx = self.width() - bw - r - 4
        cy = bw + r + 4
        return QRect(int(cx - r), int(cy - r), int(r * 2), int(r * 2))

    def _draw_drag_handle(self, painter):
        """绘制拖拽手柄"""
        hr = self._handle_rect()
        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(QColor(255, 255, 255, 200))) # 白色半透明
        painter.drawEllipse(hr)
        # 画一个内部小圆增加质感
        painter.setBrush(QBrush(QColor(100, 100, 100, 200)))
        painter.drawEllipse(hr.adjusted(3, 3, -3, -3))


# ═══════════════════════════════════════════════════════
#  源区域框
# ═══════════════════════════════════════════════════════

class SourceOverlay(_DraggableOverlay):
    """
    源区域框：
    - 中间完全透明，仅绘制边框
    - 左上角状态指示灯（红/绿）
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self._border_color = QColor("#FF4444")
        self._is_running = False  # 翻译监控运行状态
        self.setMinimumSize(60, 40)

    def set_border_color(self, color_str: str):
        self._border_color = QColor(color_str)
        self.update()

    def set_running(self, running: bool):
        self._is_running = running
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        bw = self._border_width
        alpha = int(self._opacity_pct / 100 * 255)
        border_c = QColor(self._border_color)
        border_c.setAlpha(alpha)

        # 绘制边框
        if bw > 0:
            pen = QPen(border_c, bw)
            painter.setPen(pen)
            painter.setBrush(Qt.NoBrush)
            half = bw / 2
            painter.drawRect(int(half), int(half),
                             int(self.width() - bw), int(self.height() - bw))

        # 左上角状态指示灯
        dot_color = QColor("#22CC44") if self._is_running else QColor("#FF4444")
        dot_color.setAlpha(230)
        dot_r = max(6, bw + 4)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(dot_color))
        painter.drawEllipse(bw + 4, bw + 4, dot_r, dot_r)

        # 右上角拖拽手柄
        self._draw_drag_handle(painter)

        painter.end()


# ═══════════════════════════════════════════════════════
#  翻译结果框
# ═══════════════════════════════════════════════════════

class TranslationOverlay(_DraggableOverlay):
    """
    翻译结果框：
    - 半透明背景
    - 显示翻译文本，支持流式更新
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self._bg_color = QColor("#1a1a2e")
        self._border_color = QColor("#4488FF")
        self._font_color = QColor("#FFFFFF")
        self._font_size = 16
        self._text = ""
        self._auto_expand = False
        self._base_geometry = None
        self.setMinimumSize(60, 40)

        # 文本标签
        self._label = QLabel(self)
        self._label.setWordWrap(True)
        self._label.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        self._label.setStyleSheet("background: transparent;")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.addWidget(self._label)

        self._apply_font()

    def set_bg_color(self, color_str: str):
        self._bg_color = QColor(color_str)
        self.update()

    def set_border_color(self, color_str: str):
        self._border_color = QColor(color_str)
        self.update()

    def set_font_color(self, color_str: str):
        self._font_color = QColor(color_str)
        self._apply_font()

    def set_font_size(self, size: int):
        self._font_size = size
        self._apply_font()

    def _apply_font(self):
        self._label.setStyleSheet(
            f"background: transparent; color: {self._font_color.name()}; "
            f"font-family: 'Microsoft YaHei', 'PingFang SC', sans-serif; "
            f"font-size: {self._font_size}px; padding: 4px;"
        )

    def set_auto_expand(self, enable: bool):
        self._auto_expand = enable
        
    def showEvent(self, event):
        super().showEvent(event)
        if self._base_geometry is None:
            self._base_geometry = self.geometry()

    def mouseReleaseEvent(self, event):
        super().mouseReleaseEvent(event)
        self._base_geometry = self.geometry()

    def _adjust_geometry(self):
        if not self._auto_expand or not self._base_geometry:
            return
            
        from PyQt5.QtGui import QFontMetrics
        from PyQt5.QtWidgets import QApplication
        
        fm = QFontMetrics(self._label.font())
        base_w = self._base_geometry.width()
        base_h = self._base_geometry.height()
        
        rect = fm.boundingRect(
            0, 0, base_w - 20, 10000,
            Qt.TextWordWrap | Qt.AlignLeft | Qt.AlignTop,
            self._text
        )
        needed_h = rect.height() + 20
        
        if needed_h > base_h:
            low = base_w
            high = 4000
            best_w = base_w
            while low <= high:
                mid = (low + high) // 2
                test_rect = fm.boundingRect(
                    0, 0, mid - 20, 10000,
                    Qt.TextWordWrap | Qt.AlignLeft | Qt.AlignTop,
                    self._text
                )
                if test_rect.height() + 20 <= base_h:
                    best_w = mid
                    high = mid - 1
                else:
                    low = mid + 1
            
            screen_geom = QApplication.desktop().screenGeometry(self)
            max_w = screen_geom.width() - self._base_geometry.x() - 10
            final_w = min(best_w, max_w)
            
            self.setGeometry(
                self._base_geometry.x(),
                self._base_geometry.y(),
                final_w,
                base_h
            )

    def set_text(self, text: str):
        self._text = text
        self._label.setText(text)
        self._adjust_geometry()

    def append_text(self, text: str):
        self._text += text
        self._label.setText(self._text)
        self._adjust_geometry()

    def clear_text(self):
        self._text = ""
        self._label.setText("")
        if self._auto_expand and self._base_geometry:
            self.setGeometry(self._base_geometry)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        bw = self._border_width
        alpha = int(self._opacity_pct / 100 * 255)

        # 背景
        bg = QColor(self._bg_color)
        bg.setAlpha(alpha)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(bg))
        painter.drawRoundedRect(self.rect(), 4, 4)

        # 边框
        if bw > 0:
            border_c = QColor(self._border_color)
            border_c.setAlpha(min(255, alpha + 40))
            pen = QPen(border_c, bw)
            painter.setPen(pen)
            painter.setBrush(Qt.NoBrush)
            half = bw / 2
            painter.drawRoundedRect(int(half), int(half),
                                    int(self.width() - bw), int(self.height() - bw), 4, 4)

        # 右上角拖拽手柄
        self._draw_drag_handle(painter)

        painter.end()
