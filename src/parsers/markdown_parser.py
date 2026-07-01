"""Markdown 解析（去掉标记，保留文本结构）。"""
import re
from pathlib import Path

from .base import Parser


_MD_PATTERNS = [
    (re.compile(r"^#+\s+", re.MULTILINE), ""),       # 标题
    (re.compile(r"\*\*(.+?)\*\*"), r"\1"),         # 加粗
    (re.compile(r"\*(.+?)\*"), r"\1"),                # 斜体
    (re.compile(r"`(.+?)`"), r"\1"),                    # 行内代码
    (re.compile(r"```[\s\S]+?```"), ""),               # 代码块
    (re.compile(r"!\[[^\]]*\]\([^)]*\)"), ""),     # 图片
    (re.compile(r"\[([^\]]+)\]\([^)]*\)"), r"\1"),  # 链接
    (re.compile(r"^\s*[-*+]\s+", re.MULTILINE), ""),  # 列表
    (re.compile(r"^\s*\d+\.\s+", re.MULTILINE), ""),# 有序列表
    (re.compile(r"^---+\s*$", re.MULTILINE), ""),      # 分隔线
]


class MarkdownParser(Parser):
    def parse(self, path: Path) -> str:
        text = path.read_text(encoding="utf-8", errors="ignore")
        for pat, repl in _MD_PATTERNS:
            text = pat.sub(repl, text)
        # 多余空行
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip()
