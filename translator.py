# -*- coding: utf-8 -*-
"""翻译模块 - 支持 OCR+AI 和视觉模型两种模式"""

import json
import requests
from capture import image_to_base64
from PIL import Image


def _build_headers(api_key: str) -> dict:
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    return headers


def _format_prompt(prompt: str, src: str, tgt: str) -> str:
    """安全的字符串格式化，避免用户去掉 {source_lang} 导致出错"""
    return prompt.replace("{source_lang}", src).replace("{target_lang}", tgt)


def _build_history_messages(history_records: list) -> list:
    """将历史记录转换为 OpenAI 兼容的多轮对话消息格式"""
    msgs = []
    if history_records:
        for r in history_records:
            if r.get("source_text") and r.get("translated_text"):
                msgs.append({"role": "user", "content": r["source_text"]})
                msgs.append({"role": "assistant", "content": r["translated_text"]})
    return msgs

# ──────────────────── OCR ────────────────────

def ocr_extract(img: Image.Image) -> str:
    """使用 rapidocr 提取图片中的文字（离线，无需安装 Tesseract）"""
    try:
        from rapidocr_onnxruntime import RapidOCR
        engine = RapidOCR()
        import numpy as np
        arr = np.array(img)
        result, _ = engine(arr)
        if result:
            return "\n".join([line[1] for line in result])
    except ImportError:
        # 回退到简单提示
        return "[OCR 引擎未安装，请 pip install rapidocr-onnxruntime]"
    return ""


# ──────────────────── AI 文本翻译 (非流式) ────────────────────

def translate_text(text: str, cfg: dict, history_records: list = None) -> str:
    """通过 AI 模型翻译文本（非流式）"""
    prompt = _format_prompt(cfg["translation_prompt"], cfg["source_language"], cfg["target_language"])
    messages = [{"role": "system", "content": prompt}]
    messages.extend(_build_history_messages(history_records))
    messages.append({"role": "user", "content": text})
    
    payload = {
        "model": cfg["model_name"],
        "messages": messages,
        "stream": False,
    }
    resp = requests.post(
        cfg["api_url"], headers=_build_headers(cfg["api_key"]),
        json=payload, timeout=60,
    )
    resp.encoding = "utf-8"
    resp.raise_for_status()
    data = resp.json()
    return data["choices"][0]["message"]["content"].strip()


# ──────────────────── AI 文本翻译 (流式) ────────────────────

def translate_text_stream(text: str, cfg: dict, history_records: list = None):
    """通过 AI 模型翻译文本（流式），yield 每个增量文本块"""
    prompt = _format_prompt(cfg["translation_prompt"], cfg["source_language"], cfg["target_language"])
    messages = [{"role": "system", "content": prompt}]
    messages.extend(_build_history_messages(history_records))
    messages.append({"role": "user", "content": text})

    payload = {
        "model": cfg["model_name"],
        "messages": messages,
        "stream": True,
    }
    resp = requests.post(
        cfg["api_url"], headers=_build_headers(cfg["api_key"]),
        json=payload, timeout=120, stream=True,
    )
    resp.encoding = "utf-8"
    resp.raise_for_status()
    for line in resp.iter_lines(decode_unicode=True):
        if not line or not line.startswith("data: "):
            continue
        data_str = line[6:]
        if data_str.strip() == "[DONE]":
            break
        try:
            chunk = json.loads(data_str)
            delta = chunk["choices"][0].get("delta", {})
            content = delta.get("content", "")
            if content:
                yield content
        except (json.JSONDecodeError, KeyError, IndexError):
            continue


# ──────────────────── 视觉模型翻译 (非流式) ────────────────────

def translate_vision(img: Image.Image, cfg: dict, history_records: list = None) -> str:
    """通过视觉模型直接翻译图片中的文字（非流式）"""
    b64 = image_to_base64(img)
    prompt = _format_prompt(cfg["vision_prompt"], cfg["source_language"], cfg["target_language"])
    messages = [{"role": "system", "content": prompt}]
    messages.extend(_build_history_messages(history_records))
    messages.append({
        "role": "user",
        "content": [
            {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}},
        ],
    })

    payload = {
        "model": cfg["model_name"],
        "messages": messages,
        "stream": False,
    }
    resp = requests.post(
        cfg["api_url"], headers=_build_headers(cfg["api_key"]),
        json=payload, timeout=120,
    )
    resp.encoding = "utf-8"
    resp.raise_for_status()
    data = resp.json()
    return data["choices"][0]["message"]["content"].strip()


# ──────────────────── 视觉模型翻译 (流式) ────────────────────

def translate_vision_stream(img: Image.Image, cfg: dict, history_records: list = None):
    """通过视觉模型直接翻译图片中的文字（流式），yield 每个增量文本块"""
    b64 = image_to_base64(img)
    prompt = _format_prompt(cfg["vision_prompt"], cfg["source_language"], cfg["target_language"])
    messages = [{"role": "system", "content": prompt}]
    messages.extend(_build_history_messages(history_records))
    messages.append({
        "role": "user",
        "content": [
            {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}},
        ],
    })

    payload = {
        "model": cfg["model_name"],
        "messages": messages,
        "stream": True,
    }
    resp = requests.post(
        cfg["api_url"], headers=_build_headers(cfg["api_key"]),
        json=payload, timeout=120, stream=True,
    )
    resp.encoding = "utf-8"
    resp.raise_for_status()
    for line in resp.iter_lines(decode_unicode=True):
        if not line or not line.startswith("data: "):
            continue
        data_str = line[6:]
        if data_str.strip() == "[DONE]":
            break
        try:
            chunk = json.loads(data_str)
            delta = chunk["choices"][0].get("delta", {})
            content = delta.get("content", "")
            if content:
                yield content
        except (json.JSONDecodeError, KeyError, IndexError):
            continue
