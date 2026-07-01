"""ChromaDB 封装（每用户独立 collection）。"""
from __future__ import annotations
from pathlib import Path
from typing import Any

import chromadb
from chromadb.config import Settings as ChromaSettings


class ChromaStore:
    """每个用户一个 collection，collection_name = "user_{user_id}"."""

    def __init__(self, persist_dir: Path):
        persist_dir.mkdir(parents=True, exist_ok=True)
        self.client = chromadb.PersistentClient(
            path=str(persist_dir),
            settings=ChromaSettings(
                anonymized_telemetry=False,
                allow_reset=True,
            ),
        )

    def get_or_create_collection(self, user_id: str):
        name = f"user_{user_id}".replace("-", "_")
        return self.client.get_or_create_collection(
            name=name,
            metadata={"hnsw:space": "cosine"},
        )

    def add(
        self,
        user_id: str,
        ids: list[str],
        embeddings: list[list[float]],
        documents: list[str],
        metadatas: list[dict[str, Any]],
    ) -> None:
        coll = self.get_or_create_collection(user_id)
        coll.add(ids=ids, embeddings=embeddings, documents=documents, metadatas=metadatas)

    def search(
        self,
        user_id: str,
        query_embedding: list[float],
        top_k: int = 5,
        where: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        coll = self.get_or_create_collection(user_id)
        kwargs: dict[str, Any] = {
            "query_embeddings": [query_embedding],
            "n_results": top_k,
        }
        if where:
            kwargs["where"] = where
        result = coll.query(**kwargs)
        # 解析 ChromaDB 返回格式
        hits: list[dict[str, Any]] = []
        if not result or not result.get("ids"):
            return hits
        for i, id_ in enumerate(result["ids"][0]):
            hits.append({
                "id": id_,
                "document": result["documents"][0][i] if result.get("documents") else "",
                "metadata": result["metadatas"][0][i] if result.get("metadatas") else {},
                "distance": result["distances"][0][i] if result.get("distances") else 1.0,
                "score": 1.0 - (result["distances"][0][i] if result.get("distances") else 1.0),
            })
        return hits

    def count(self, user_id: str) -> int:
        coll = self.get_or_create_collection(user_id)
        return coll.count()

    def delete(self, user_id: str, ids: list[str] | None = None) -> None:
        coll = self.get_or_create_collection(user_id)
        if ids:
            coll.delete(ids=ids)
        else:
            # 清空整个 collection
            name = f"user_{user_id}".replace("-", "_")
            self.client.delete_collection(name)

    def list_documents(self, user_id: str) -> list[dict[str, Any]]:
        """列出用户所有文档（按 source_file 分组）。"""
        coll = self.get_or_create_collection(user_id)
        result = coll.get(include=["metadatas"])
        if not result or not result.get("metadatas"):
            return []
        # 按 source_file 分组
        files: dict[str, dict[str, Any]] = {}
        for meta in result["metadatas"]:
            sf = meta.get("source_file", "unknown")
            if sf not in files:
                files[sf] = {
                    "source_file": sf,
                    "chunk_count": 0,
                    "size_bytes": meta.get("size_bytes", 0),
                }
            files[sf]["chunk_count"] += 1
        return list(files.values())
