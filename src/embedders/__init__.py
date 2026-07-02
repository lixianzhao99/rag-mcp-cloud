"""Embedding 提供商。"""
from .base import Embedder
from .local_st import LocalEmbedder
from .siliconflow import SiliconFlowEmbedder


def create_embedder(config) -> "Embedder":
    """按 provider 字段构造 Embedder。

    支持：
      - siliconflow：云端 API
      - local：本地 sentence-transformers（推荐免费方案）
    """
    if config.provider == "siliconflow":
        return SiliconFlowEmbedder(
            api_key=config.api_key,
            base_url=config.base_url,
            model=config.model,
            batch_size=config.batch_size,
        )
    if config.provider == "local":
        return LocalEmbedder(
            model_name=config.model,
            device=getattr(config, "device", "cpu"),
            batch_size=config.batch_size,
            local_dir=getattr(config, "local_dir", None),
        )
    raise ValueError(f"Unknown embedding provider: {config.provider}")
