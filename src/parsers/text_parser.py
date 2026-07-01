"""纯文本解析。"""
from pathlib import Path

from .base import Parser


class TextParser(Parser):
    def parse(self, path: Path) -> str:
        return path.read_text(encoding="utf-8", errors="ignore")
