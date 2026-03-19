# -*- coding: utf-8 -*-
"""屏幕截图模块"""

import base64
import io

import mss
import numpy as np
from PIL import Image


def capture_region(x, y, w, h) -> Image.Image:
    """截取屏幕指定区域，返回 PIL Image"""
    with mss.mss() as sct:
        monitor = {"left": x, "top": y, "width": w, "height": h}
        shot = sct.grab(monitor)
        img = Image.frombytes("RGB", shot.size, shot.rgb)
    return img


def image_to_base64(img: Image.Image, fmt="PNG") -> str:
    """将 PIL Image 编码为 base64 字符串"""
    buf = io.BytesIO()
    img.save(buf, format=fmt)
    return base64.b64encode(buf.getvalue()).decode("utf-8")


def image_to_numpy(img: Image.Image) -> np.ndarray:
    """将 PIL Image 转为 numpy 数组 (BGR for OpenCV)"""
    arr = np.array(img)
    # RGB -> BGR
    return arr[:, :, ::-1].copy()
