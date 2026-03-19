# -*- coding: utf-8 -*-
"""主控制器 - 协调屏幕截图、变化检测、翻译和显示"""

import time
import traceback

from PyQt5.QtCore import QThread, pyqtSignal, QTimer, QObject

from config import Config
from capture import capture_region, image_to_numpy
from detector import StabilityDetector
from history import TranslationHistory
import translator as trans


class TranslationWorker(QThread):
    """
    翻译工作线程。
    负责: 截图 → 检测稳定 → 翻译 → 发射信号更新UI → 循环。
    """

    # ── 信号 ──
    status_changed = pyqtSignal(bool)          # True=运行中, False=停止
    translation_start = pyqtSignal()           # 开始一次翻译
    translation_chunk = pyqtSignal(str)        # 流式输出的增量文本
    translation_done = pyqtSignal(str, str)    # (源文本, 翻译结果)
    translation_error = pyqtSignal(str)        # 错误信息

    def __init__(self, config: Config, history: TranslationHistory,
                 get_source_rect, parent=None):
        super().__init__(parent)
        self.cfg = config
        self.history = history
        self._get_source_rect = get_source_rect  # callable -> (x, y, w, h)
        self._running = False
        self._stop_flag = False

    def start_monitoring(self):
        self._stop_flag = False
        if not self.isRunning():
            self.start()

    def stop_monitoring(self):
        self._stop_flag = True

    def run(self):
        self._running = True
        self.status_changed.emit(True)

        detector = StabilityDetector(
            stable_seconds=self.cfg["stable_wait_seconds"],
            threshold=self.cfg["change_threshold"],
        )

        # 首次需要等待画面稳定
        last_translated_frame = None  # 用于检测"是否有新内容需要翻译"

        while not self._stop_flag:
            try:
                # 刷新检测参数（支持运行时修改设置）
                detector.update_params(
                    self.cfg["stable_wait_seconds"],
                    self.cfg["change_threshold"],
                )

                # 获取截图区域
                rect = self._get_source_rect()
                if rect is None or rect[2] <= 0 or rect[3] <= 0:
                    self.msleep(500)
                    continue

                x, y, w, h = rect
                img = capture_region(x, y, w, h)
                frame = image_to_numpy(img)
                now = time.time()

                stable = detector.feed(frame, now)

                if stable:
                    # 画面已稳定 — 检查是否与上次翻译的内容不同
                    from detector import compute_difference
                    if last_translated_frame is not None:
                        diff = compute_difference(last_translated_frame, frame)
                        if diff < self.cfg["change_threshold"]:
                            # 和上次翻译的画面相同，跳过
                            self.msleep(int(self.cfg["check_interval"] * 1000))
                            continue

                    last_translated_frame = frame.copy()
                    detector.reset()

                    # ── 执行翻译 ──
                    self.translation_start.emit()
                    cfg_dict = self.cfg.all()
                    mode = cfg_dict["translation_mode"]
                    streaming = cfg_dict["streaming_output"]
                    context_count = cfg_dict.get("context_history_count", 0)

                    history_records = []
                    if context_count > 0:
                        records = self.history.get_all()
                        history_records = records[-context_count:] if len(records) > context_count else records

                    source_text = ""
                    translated_text = ""

                    try:
                        max_chars = cfg_dict.get("max_translation_chars", 500)
                        
                        if mode == "ocr_ai":
                            # 先 OCR
                            source_text = trans.ocr_extract(img)
                            if not source_text.strip():
                                self.translation_error.emit("OCR 未识别到文字")
                                self.msleep(int(self.cfg["check_interval"] * 1000))
                                continue

                            # 再翻译
                            if streaming:
                                chunks = []
                                for chunk in trans.translate_text_stream(source_text, cfg_dict, history_records):
                                    chunks.append(chunk)
                                    self.translation_chunk.emit(chunk)
                                    translated_text = "".join(chunks)
                                    
                                    if len(translated_text) > max_chars:
                                        raise Exception("翻译字数超限，自动掐断")
                                    if r"\\" in chunk or translated_text.count("\\") > 8:
                                        raise Exception("检测到无意义内容，自动掐断")
                                        
                                    if self._stop_flag:
                                        break
                            else:
                                translated_text = trans.translate_text(source_text, cfg_dict, history_records)
                                if len(translated_text) > max_chars or r"\\" in translated_text:
                                    raise Exception("翻译字数超限或无意义内容，自动掐断")
                        else:
                            # 视觉模型直接翻译
                            source_text = "[图片输入]"
                            if streaming:
                                chunks = []
                                for chunk in trans.translate_vision_stream(img, cfg_dict, history_records):
                                    chunks.append(chunk)
                                    self.translation_chunk.emit(chunk)
                                    translated_text = "".join(chunks)
                                    
                                    if len(translated_text) > max_chars:
                                        raise Exception("翻译字数超限，自动掐断")
                                    if r"\\" in chunk or translated_text.count("\\") > 8:
                                        raise Exception("检测到无意义内容，自动掐断")
                                        
                                    if self._stop_flag:
                                        break
                            else:
                                translated_text = trans.translate_vision(img, cfg_dict, history_records)
                                if len(translated_text) > max_chars or r"\\" in translated_text:
                                    raise Exception("翻译字数超限或无意义内容，自动掐断")

                        # 保存历史
                        self.history.add(
                            source_text, translated_text, mode,
                            cfg_dict["source_language"], cfg_dict["target_language"],
                        )
                        self.translation_done.emit(source_text, translated_text)

                    except Exception as e:
                        msg = str(e)
                        if "掐断" in msg:
                            self.translation_error.emit(f"⚠ {msg}")
                            self.msleep(2000)
                            self.translation_error.emit("[CLEAR]")
                        else:
                            self.translation_error.emit(f"翻译出错: {e}")
                            traceback.print_exc()

                # 间隔等待
                self.msleep(int(self.cfg["check_interval"] * 1000))

            except Exception as e:
                self.translation_error.emit(f"监控出错: {e}")
                traceback.print_exc()
                self.msleep(1000)

        self._running = False
        self.status_changed.emit(False)


class MainController(QObject):
    """
    主控制器：
    - 管理浮窗
    - 注册全局快捷键
    - 协调 TranslationWorker
    """

    def __init__(self, config: Config, history: TranslationHistory,
                 source_overlay, translation_overlay, parent=None):
        super().__init__(parent)
        self.cfg = config
        self.history = history
        self.source_ov = source_overlay
        self.trans_ov = translation_overlay
        self._is_monitoring = False

        # 创建工作线程
        self.worker = TranslationWorker(
            config, history,
            get_source_rect=self._get_source_inner_rect,
        )
        self.worker.status_changed.connect(self._on_status_changed)
        self.worker.translation_start.connect(self._on_translation_start)
        self.worker.translation_chunk.connect(self._on_translation_chunk)
        self.worker.translation_done.connect(self._on_translation_done)
        self.worker.translation_error.connect(self._on_translation_error)

        # 注册全局快捷键
        self._hotkey_id = None
        self._register_hotkey()

    # ─── 快捷键 ───

    def _register_hotkey(self):
        import keyboard
        hk = self.cfg["hotkey"]
        if self._hotkey_id is not None:
            try:
                keyboard.unhook_key(self._hotkey_id)
            except Exception:
                pass
            try:
                keyboard.remove_hotkey(self._hotkey_id)
            except Exception:
                pass
        try:
            self._hotkey_id = keyboard.add_hotkey(hk, self.toggle_monitoring)
        except Exception as e:
            print(f"[快捷键注册失败] {e}")

    def toggle_monitoring(self):
        if self._is_monitoring:
            self.stop_monitoring()
        else:
            self.start_monitoring()

    def start_monitoring(self):
        self._is_monitoring = True
        self.trans_ov.clear_text()
        self.worker.start_monitoring()

    def stop_monitoring(self):
        self._is_monitoring = False
        self.worker.stop_monitoring()

    # ─── 信号处理 ───

    def _on_status_changed(self, running: bool):
        self.source_ov.set_running(running)
        self._is_monitoring = running

    def _on_translation_start(self):
        self.trans_ov.clear_text()
        self.trans_ov.set_text("翻译中…")

    def _on_translation_chunk(self, chunk: str):
        # 如果是第一个 chunk，先清掉"翻译中…"
        if self.trans_ov._text == "翻译中…":
            self.trans_ov.clear_text()
        self.trans_ov.append_text(chunk)

    def _on_translation_done(self, source: str, translated: str):
        if not self.cfg["streaming_output"]:
            self.trans_ov.set_text(translated)

    def _on_translation_error(self, msg: str):
        if msg == "[CLEAR]":
            self.trans_ov.clear_text()
        else:
            self.trans_ov.set_text(msg if msg.startswith("⚠") else f"⚠ {msg}")

    # ─── 内部方法 ───

    def _get_source_inner_rect(self):
        """获取源区域框的内部区域（去掉边框，屏幕坐标）"""
        r = self.source_ov.get_inner_rect()
        return (r.x(), r.y(), r.width(), r.height())

    # ─── 设置刷新 ───

    def refresh_settings(self):
        """设置保存后调用，刷新各模块参数"""
        c = self.cfg

        # 源区域框
        self.source_ov.set_border_width(c["source_border_width"])
        self.source_ov.set_opacity_pct(c["source_opacity"])
        self.source_ov.set_border_color(c["source_border_color"])

        # 翻译结果框
        self.trans_ov.set_border_width(c["target_border_width"])
        self.trans_ov.set_opacity_pct(c["target_opacity"])
        self.trans_ov.set_border_color(c["target_border_color"])
        self.trans_ov.set_bg_color(c["target_bg_color"])
        self.trans_ov.set_font_color(c["target_font_color"])
        self.trans_ov.set_font_size(c["target_font_size"])
        self.trans_ov.set_auto_expand(c.get("auto_expand_target", True))

        # 快捷键
        self._register_hotkey()

    def save_geometry(self):
        """保存窗口位置/大小到配置"""
        sg = self.source_ov.geometry()
        self.cfg["source_geometry"] = [sg.x(), sg.y(), sg.width(), sg.height()]
        tg = self.trans_ov.geometry()
        self.cfg["target_geometry"] = [tg.x(), tg.y(), tg.width(), tg.height()]
        self.cfg.save()

    def cleanup(self):
        """退出前清理"""
        self.stop_monitoring()
        self.worker.wait(3000)
        self.save_geometry()
        import keyboard
        if self._hotkey_id is not None:
            try:
                keyboard.remove_hotkey(self._hotkey_id)
            except Exception:
                pass
