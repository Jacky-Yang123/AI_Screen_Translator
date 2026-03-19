# -*- coding: utf-8 -*-
"""画面变化检测模块"""

import cv2
import numpy as np


def compute_difference(img1: np.ndarray, img2: np.ndarray) -> float:
    """
    计算两帧之间发生变化的像素百分比 (0-100)。
    如果局部有明显文字出现，会有大量突变像素，从而能被敏锐检测到。
    """
    if img1 is None or img2 is None:
        return 100.0

    # 确保两张图片尺寸一致
    if img1.shape != img2.shape:
        img2 = cv2.resize(img2, (img1.shape[1], img1.shape[0]))

    # 转灰度
    gray1 = cv2.cvtColor(img1, cv2.COLOR_BGR2GRAY)
    gray2 = cv2.cvtColor(img2, cv2.COLOR_BGR2GRAY)

    # 计算绝对差值
    diff = cv2.absdiff(gray1, gray2)

    # 超过 20 个灰度级的差异被认为是变化像素
    _, thresh = cv2.threshold(diff, 20, 255, cv2.THRESH_BINARY)
    changed_pixels = cv2.countNonZero(thresh)
    total_pixels = img1.shape[0] * img1.shape[1]

    # 返回变化像素的百分比
    percent_changed = (changed_pixels / total_pixels) * 100.0
    return percent_changed


class StabilityDetector:
    """
    画面稳定性检测器。
    当画面在指定秒数内变化均低于阈值时，判定为"画面稳定"。
    """

    def __init__(self, stable_seconds: float = 2.0, threshold: float = 5.0):
        self.stable_seconds = stable_seconds
        self.threshold = threshold
        self._last_frame = None
        self._stable_since = None  # 最近一次变得稳定的时间

    def update_params(self, stable_seconds: float, threshold: float):
        self.stable_seconds = stable_seconds
        self.threshold = threshold

    def feed(self, frame: np.ndarray, current_time: float) -> bool:
        """
        输入新帧和当前时间戳，返回是否达到稳定条件。
        """
        if self._last_frame is None:
            self._last_frame = frame
            self._stable_since = current_time
            return False

        diff = compute_difference(self._last_frame, frame)
        self._last_frame = frame

        if diff > self.threshold:
            # 有较大变化，重置稳定计时
            self._stable_since = current_time
            return False

        # 变化在阈值内 — 检查稳定时长
        if current_time - self._stable_since >= self.stable_seconds:
            return True

        return False

    def reset(self):
        """重置检测器状态"""
        self._last_frame = None
        self._stable_since = None
