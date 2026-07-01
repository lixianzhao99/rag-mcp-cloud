"""文档分块（递归字符分割）。"""
from __future__ import annotations
from typing import Iterable


def split_text(text: str, chunk_size: int = 500, overlap: int = 50) -> list[str]:
    """递归字符切分。

    1. 优先按段落（\n\n）切
    2. 段落太长按句号（。!?）切
    3. 还太长按固定字符切
    """
    if not text or not text.strip():
        return []
    text = text.strip()
    if len(text) <= chunk_size:
        return [text]

    # 第一层：按段落
    chunks: list[str] = _split_by_separator(text, ["\n\n", "\n"], chunk_size)
    # 第二层：按句号
    chunks = _split_by_separator_recursive(chunks, ["。", "！", "？", ". ", "! ", "? "], chunk_size)
    # 第三层：按字符硬切
    chunks = _split_by_separator_recursive(chunks, ["", " "], chunk_size, min_size=0)

    # 加 overlap
    if overlap > 0 and len(chunks) > 1:
        chunks = _add_overlap(chunks, overlap)

    return [c.strip() for c in chunks if c.strip()]


def _split_by_separator(text: str, seps: list[str], max_size: int) -> list[str]:
    """按优先级分隔符切分。"""
    for sep in seps:
        if sep and sep in text:
            parts = text.split(sep)
            result: list[str] = []
            buf = ""
            for p in parts:
                candidate = (buf + sep + p) if buf else p
                if len(candidate) <= max_size:
                    buf = candidate
                else:
                    if buf:
                        result.append(buf)
                    buf = p
            if buf:
                result.append(buf)
            if any(len(r) <= max_size for r in result):
                return result
    return [text]  # 没切动就整个返回


def _split_by_separator_recursive(
    chunks: list[str], seps: list[str], max_size: int, min_size: int = 0
) -> list[str]:
    """对每个超长块再切。"""
    result: list[str] = []
    for chunk in chunks:
        if len(chunk) <= max_size:
            result.append(chunk)
            continue
        sub = _split_by_separator(chunk, seps, max_size)
        if len(sub) == 1 and len(sub[0]) > max_size:
            # 仍然太长，硬切
            result.extend(_hard_split(sub[0], max_size, min_size))
        else:
            result.extend(sub)
    return result


def _hard_split(text: str, max_size: int, min_size: int) -> list[str]:
    """按字符硬切。"""
    return [text[i : i + max_size] for i in range(0, len(text), max_size - min_size)]


def _add_overlap(chunks: list[str], overlap: int) -> list[str]:
    """给相邻块加 overlap。"""
    if overlap <= 0 or len(chunks) < 2:
        return chunks
    result = [chunks[0]]
    for i in range(1, len(chunks)):
        prev = chunks[i - 1]
        tail = prev[-overlap:] if len(prev) > overlap else prev
        result.append(tail + chunks[i])
    return result
