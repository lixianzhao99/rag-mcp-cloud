"""本地 sentence-transformers Embedder（基于 BGE）。

复用 D:\\RagMCPServer\\.hf_cache\\huggingface\\local_models 下的模型（避免重复下载）。
"""
from __future__ import annotations
import logging
import os
from pathlib import Path

from .base import Embedder

log = logging.getLogger(__name__)


class LocalEmbedder(Embedder):
    """使用 sentence-transformers 在本地跑 BGE 系列模型。

    模型存放位置（按优先级）：
    1. 显式传入的 local_dir
    2. 环境变量 LOCAL_EMBEDDING_DIR
    3. D:\\RagMCPServer\\.hf_cache\\huggingface\\local_models\\<sanitized_model_name>
    4. HF_HOME 下的 local_models 子目录

    首次启动会 lazy 下载到上述目录（无 symlink，避免 Windows WinError 14007）。
    """

    def __init__(
        self,
        model_name: str = "BAAI/bge-small-zh-v1.5",
        device: str = "cpu",
        batch_size: int = 32,
        local_dir: str | None = None,
    ):
        self._name = f"local::{model_name}"
        self.model_name = model_name
        self.device = device
        self.batch_size = batch_size

        # 决定模型目录
        if local_dir:
            self.local_dir = local_dir
        else:
            env_dir = os.environ.get("LOCAL_EMBEDDING_DIR")
            if env_dir:
                self.local_dir = env_dir
            else:
                # 优先复用 RagMCPServer 已下载的模型
                fallback = Path(r"D:\RagMCPServer\.hf_cache\huggingface\local_models") / model_name.replace("/", "--")
                if fallback.is_dir() and any(fallback.rglob("*.safetensors")):
                    self.local_dir = str(fallback)
                else:
                    hf_home = os.environ.get("HF_HOME", r"D:\RagMCPServer\.hf_cache\huggingface")
                    self.local_dir = str(Path(hf_home) / "local_models" / model_name.replace("/", "--"))
        Path(self.local_dir).mkdir(parents=True, exist_ok=True)
        log.info("LocalEmbedder 模型目录: %s", self.local_dir)

        self._model = None
        self._dim = 0

    def _download_if_needed(self) -> None:
        """如果 local_dir 下没模型文件，从 HF 下载到 local_dir（无 symlink）"""
        has_weights = any(Path(self.local_dir).rglob("*.safetensors")) or any(Path(self.local_dir).rglob("*.bin"))
        has_config = (Path(self.local_dir) / "config.json").is_file()
        if has_weights and has_config:
            return
        log.info("首次下载 Embedding 模型到: %s", self.local_dir)
        from huggingface_hub import snapshot_download
        snapshot_download(
            repo_id=self.model_name,
            local_dir=self.local_dir,
            local_dir_use_symlinks=False,
            allow_patterns=[
                "*.json", "*.txt", "*.model",
                "*.safetensors", "*.bin",
                "*.py", "tokenizer.*", "vocab.*",
                "merges.txt", "special_tokens_map.json",
            ],
        )

    def _load(self):
        if self._model is not None:
            return
        self._download_if_needed()
        from sentence_transformers import SentenceTransformer
        log.info("加载本地 Embedding 模型: %s (device=%s)", self.model_name, self.device)
        self._model = SentenceTransformer(self.local_dir, device=self.device)
        self._dim = int(self._model.get_embedding_dimension())
        log.info("模型加载完成, 向量维度=%d", self._dim)

    def embed(self, texts: list[str]) -> list[list[float]]:
        self._load()
        if not texts:
            return []
        vecs = self._model.encode(
            texts,
            batch_size=self.batch_size,
            normalize_embeddings=True,
            show_progress_bar=False,
            convert_to_numpy=True,
        )
        return vecs.tolist()

    @property
    def dim(self) -> int:
        self._load()
        return self._dim
