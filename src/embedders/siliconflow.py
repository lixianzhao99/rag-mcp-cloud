"""SiliconFlow Embedding 客户端。

文档：https://docs.siliconflow.cn/cn/api-reference/embeddings/create-embeddings
"""
from __future__ import annotations
import requests

from .base import Embedder


# 常见模型维度映射
MODEL_DIMS = {
    "BAAI/bge-m3": 1024,
    "BAAI/bge-large-zh-v1.5": 1024,
    "BAAI/bge-small-zh-v1.5": 512,
    "Pro/BAAI/bge-m3": 1024,
}


class SiliconFlowEmbedder(Embedder):
    def __init__(self, api_key: str, base_url: str, model: str, batch_size: int = 32):
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.batch_size = batch_size
        self._dim = MODEL_DIMS.get(model, 1024)

    @property
    def dim(self) -> int:
        return self._dim

    def embed(self, texts: list[str]) -> list[list[float]]:
        """批量 embedding。"""
        if not texts:
            return []
        all_vecs: list[list[float]] = []
        for i in range(0, len(texts), self.batch_size):
            batch = texts[i : i + self.batch_size]
            vecs = self._embed_batch(batch)
            all_vecs.extend(vecs)
        return all_vecs

    def _embed_batch(self, batch: list[str]) -> list[list[float]]:
        url = f"{self.base_url}/embeddings"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.model,
            "input": batch,
            "encoding_format": "float",
        }
        resp = requests.post(url, json=payload, headers=headers, timeout=60)
        if resp.status_code != 200:
            raise RuntimeError(
                f"SiliconFlow Embedding 失败: HTTP {resp.status_code} {resp.text[:300]}"
            )
        data = resp.json()
        # 按 index 排序返回
        items = sorted(data["data"], key=lambda x: x["index"])
        return [item["embedding"] for item in items]
