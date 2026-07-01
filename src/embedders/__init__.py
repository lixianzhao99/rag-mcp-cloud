"""Embedding 提供商。"""
from .base import Embedder
from .siliconflow import SiliconFlowEmbedder


def create_embedder(config) -> "Embedder":
    if config.provider == "siliconflow":
        return SiliconFlowEmbedder(
            api_key=config.api_key,
            base_url=config.base_url,
            model=config.model,
            batch_size=config.batch_size,
        )
    raise ValueError(f"Unknown embedding provider: {config.provider}")
