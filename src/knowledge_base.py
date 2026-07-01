"""单用户知识库核心逻辑。

每个用户一个 KnowledgeBase 实例，封装：
  - 文档扫描（data/users/{user_id}/source/）
  - 解析 → 分块 → embedding → 存向量
  - 检索
"""
from __future__ import annotations
import hashlib
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .chunker import split_text
from .embedders import Embedder
from .parsers import get_parser
from .vector_store.chroma_store import ChromaStore


# 排除目录
_EXCLUDED_DIRS = {".git", ".venv", "venv", "__pycache__", ".idea", ".vscode"}


@dataclass
class BuildResult:
    total_files: int = 0
    success_files: int = 0
    failed_files: int = 0
    new_chunks: int = 0
    skipped_chunks: int = 0
    total_chunks: int = 0
    errors: list[str] = field(default_factory=list)
    duration_sec: float = 0.0


class KnowledgeBase:
    """单用户知识库。"""

    def __init__(
        self,
        user_id: str,
        user_data_dir: Path,
        embedder: Embedder,
        chunk_size: int = 500,
        chunk_overlap: int = 50,
    ):
        self.user_id = user_id
        self.source_dir = user_data_dir / "source"
        self.chroma_dir = user_data_dir / "chroma"
        self.embedder = embedder
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.source_dir.mkdir(parents=True, exist_ok=True)
        self.chroma_dir.mkdir(parents=True, exist_ok=True)
        self.store = ChromaStore(self.chroma_dir)

    # --------------------------------------------------------- 构建
    def build(self, force: bool = False) -> BuildResult:
        """扫描源目录、解析、分块、embedding、入库。"""
        result = BuildResult()
        start = time.time()
        # 已存在的 chunk ID（按 source_file 计算）
        existing_files: set[str] = set()
        if not force:
            for d in self.store.list_documents(self.user_id):
                existing_files.add(d["source_file"])

        files = list(self._walk_files())
        result.total_files = len(files)
        for f in files:
            try:
                rel = str(f.relative_to(self.source_dir)).replace("\\", "/")
                if not force and rel in existing_files:
                    result.skipped_chunks += 1
                    result.success_files += 1
                    continue
                text = get_parser(f.suffix).parse(f) if get_parser(f.suffix) else ""
                if not text.strip():
                    result.failed_files += 1
                    result.errors.append(f"{rel}: 解析为空")
                    continue
                chunks = split_text(text, self.chunk_size, self.chunk_overlap)
                if not chunks:
                    result.failed_files += 1
                    result.errors.append(f"{rel}: 分块为空")
                    continue
                # 生成 embedding
                embeddings = self.embedder.embed(chunks)
                ids = [self._chunk_id(rel, i, c) for i, c in enumerate(chunks)]
                metadatas = [
                    {
                        "source_file": rel,
                        "chunk_index": i,
                        "size_bytes": f.stat().st_size,
                    }
                    for i in range(len(chunks))
                ]
                self.store.add(
                    self.user_id,
                    ids=ids,
                    embeddings=embeddings,
                    documents=chunks,
                    metadatas=metadatas,
                )
                result.new_chunks += len(chunks)
                result.success_files += 1
            except Exception as e:
                result.failed_files += 1
                result.errors.append(f"{f.name}: {e}")
        result.total_chunks = self.store.count(self.user_id)
        result.duration_sec = time.time() - start
        return result

    def _walk_files(self):
        for p in self.source_dir.rglob("*"):
            if not p.is_file():
                continue
            if any(part in _EXCLUDED_DIRS for part in p.parts):
                continue
            if get_parser(p.suffix) is None:
                continue
            yield p

    def _chunk_id(self, source_file: str, idx: int, text: str) -> str:
        h = hashlib.md5(f"{source_file}:{idx}:{text[:50]}".encode("utf-8")).hexdigest()[:16]
        return f"{self.user_id}_{h}"

    # --------------------------------------------------------- 检索
    def search(self, query: str, top_k: int = 5, min_score: float = 0.3) -> list[dict[str, Any]]:
        if not query.strip():
            return []
        q_emb = self.embedder.embed([query])[0]
        hits = self.store.search(self.user_id, q_emb, top_k=top_k)
        return [h for h in hits if h["score"] >= min_score]

    # --------------------------------------------------------- 文档管理
    def list_documents(self) -> list[dict[str, Any]]:
        return self.store.list_documents(self.user_id)

    def count(self) -> int:
        return self.store.count(self.user_id)

    def delete_document(self, source_file: str) -> int:
        """删除指定文件的所有 chunk，返回删除数量。"""
        coll = self.store.get_or_create_collection(self.user_id)
        result = coll.get(where={"source_file": source_file})
        ids = result.get("ids", [])
        if ids:
            coll.delete(ids=ids)
        return len(ids)

    def clear(self) -> None:
        self.store.delete(self.user_id)
