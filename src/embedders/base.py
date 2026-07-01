"""Embedder 抽象基类。"""
from __future__ import annotations
from abc import ABC, abstractmethod


class Embedder(ABC):
    @abstractmethod
    def embed(self, texts: list[str]) -> list[list[float]]:
        """把文本列表转成向量列表。"""

    @property
    @abstractmethod
    def dim(self) -> int:
        """向量维度。"""
