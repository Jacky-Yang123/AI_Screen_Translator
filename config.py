# -*- coding: utf-8 -*-
"""配置管理模块 - JSON 持久化所有设置"""

import json
import os

CONFIG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "settings.json")

DEFAULT_CONFIG = {
    # API 设置
    "api_url": "https://api.openai.com/v1/chat/completions",
    "api_key": "",
    "model_name": "gpt-4o",

    # 翻译设置
    "translation_mode": "vision",       # "ocr_ai" 或 "vision"
    "source_language": "日本語",
    "target_language": "简体中文",
    "translation_prompt": "请将以下文本从{source_lang}翻译为{target_lang}，只输出翻译结果，不要添加任何解释：",
    "vision_prompt": "请将图片中的文字从{source_lang}翻译为{target_lang}，只输出翻译结果，不要添加任何解释。",
    "context_history_count": 0,         # 携带的上下文历史轮次

    # 监控设置
    "hotkey": "ctrl+alt+t",
    "stable_wait_seconds": 2.0,         # 画面稳定等待秒数
    "change_threshold": 5.0,            # 变化阈值 (0-100, 越小越敏感)
    "check_interval": 0.5,              # 检测间隔秒数

    # 显示设置 - 源区域框
    "source_opacity": 30,               # 0-100
    "source_border_width": 3,           # 0-100
    "source_border_color": "#FF4444",

    # 显示设置 - 翻译结果框
    "target_opacity": 85,               # 0-100
    "target_border_width": 2,           # 0-100
    "target_border_color": "#4488FF",
    "target_bg_color": "#1a1a2e",
    "target_font_size": 16,
    "target_font_color": "#FFFFFF",
    "streaming_output": True,
    "auto_expand_target": True,           # 自动向右拓展翻译结果框
    "max_translation_chars": 500,         # 翻译最大字符数，超界则截断

    # 窗口位置和大小（运行时自动保存）
    "source_geometry": [100, 100, 400, 300],
    "target_geometry": [550, 100, 400, 300],

    # API 模型配置列表
    "api_profiles": [
        {
            "name": "默认 - GPT-4o",
            "api_url": "https://api.openai.com/v1/chat/completions",
            "api_key": "",
            "model_name": "gpt-4o"
        }
    ],
    "current_profile_index": 0,

    # 提示词风格配置列表
    "prompt_profiles": [
        {
            "name": "默认翻译",
            "translation_prompt": "请将以下文本从{source_lang}翻译为{target_lang}，只输出翻译结果，不要添加任何解释：",
            "vision_prompt": "请将图片中的文字从{source_lang}翻译为{target_lang}，只输出翻译结果，不要添加任何解释。"
        }
    ],
    "current_prompt_profile_index": 0,
}

SUPPORTED_LANGUAGES = [
    "简体中文", "繁體中文", "English", "日本語",
    "한국어", "Français", "Deutsch", "Español",
    "Italiano", "Português", "Русский", "العربية",
]


class Config:
    """配置管理器"""

    def __init__(self):
        self._data = dict(DEFAULT_CONFIG)
        self.load()

    # ---------- 持久化 ----------
    def load(self):
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                    saved = json.load(f)
                self._data.update(saved)
                # 兼容旧版本：如果没有 api_profiles，用当前配置生成一个
                if "api_profiles" not in saved:
                    self._data["api_profiles"] = [{
                        "name": "我的旧模型配置",
                        "api_url": self._data.get("api_url", ""),
                        "api_key": self._data.get("api_key", ""),
                        "model_name": self._data.get("model_name", ""),
                    }]
                    self._data["current_profile_index"] = 0

                # 兼容旧版本：如果没有 prompt_profiles，用当前配置生成一个
                if "prompt_profiles" not in saved:
                    self._data["prompt_profiles"] = [{
                        "name": "我的旧提示词",
                        "translation_prompt": self._data.get("translation_prompt", ""),
                        "vision_prompt": self._data.get("vision_prompt", ""),
                    }]
                    self._data["current_prompt_profile_index"] = 0
            except Exception:
                pass

    def save(self):
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(self._data, f, ensure_ascii=False, indent=2)

    # ---------- 访问接口 ----------
    def get(self, key, default=None):
        return self._data.get(key, default)

    def set(self, key, value):
        self._data[key] = value

    def all(self):
        return dict(self._data)

    def __getitem__(self, key):
        return self._data[key]

    def __setitem__(self, key, value):
        self._data[key] = value
