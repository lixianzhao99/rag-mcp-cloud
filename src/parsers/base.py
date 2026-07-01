"""Parser 抽象基类。"""
from __future__ import annotations
from abc import ABC, abstractmethod
from pathlib import Path


class Parser(ABC):
    @abstractmethod
    def parse(self, path: Path) -> str:
        """解析文件返回纯文本。"""
