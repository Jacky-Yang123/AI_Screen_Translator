# -*- coding: utf-8 -*-
"""翻译历史记录模块 - 支持 JSON / CSV 导出"""

import csv
import json
import os
from datetime import datetime

HISTORY_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "translation_history.json")


class TranslationHistory:
    """管理翻译历史记录"""

    def __init__(self):
        self._records: list[dict] = []
        self.load()

    # ---------- 持久化 ----------

    def load(self):
        if os.path.exists(HISTORY_FILE):
            try:
                with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                    self._records = json.load(f)
            except Exception:
                self._records = []

    def save(self):
        with open(HISTORY_FILE, "w", encoding="utf-8") as f:
            json.dump(self._records, f, ensure_ascii=False, indent=2)

    # ---------- 操作 ----------

    def add(self, source_text: str, translated_text: str, mode: str,
            source_lang: str = "", target_lang: str = ""):
        record = {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "mode": mode,
            "source_language": source_lang,
            "target_language": target_lang,
            "source_text": source_text,
            "translated_text": translated_text,
        }
        self._records.append(record)
        self.save()

    def get_all(self) -> list[dict]:
        return list(self._records)

    def clear(self):
        self._records.clear()
        self.save()

    def count(self) -> int:
        return len(self._records)

    # ---------- 导出 ----------

    def export_json(self, filepath: str):
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(self._records, f, ensure_ascii=False, indent=2)

    def export_csv(self, filepath: str):
        if not self._records:
            return
        fieldnames = ["timestamp", "mode", "source_language", "target_language",
                       "source_text", "translated_text"]
        with open(filepath, "w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            for r in self._records:
                writer.writerow(r)
