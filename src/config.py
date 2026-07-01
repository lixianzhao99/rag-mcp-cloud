"""配置加载模块。

优先级：环境变量 > config.yaml
"""
from __future__ import annotations
import os
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, Field

CONFIG_PATH = Path(os.environ.get("CONFIG_PATH", "config.yaml"))


class ServerConfig(BaseModel):
    host: str = "0.0.0.0"
    port: int = 7860


class EmbeddingConfig(BaseModel):
    provider: Literal["siliconflow"] = "siliconflow"
    api_key: str
    base_url: str = "https://api.siliconflow.cn/v1"
    model: str = "BAAI/bge-m3"
    batch_size: int = 32


class VectorStoreConfig(BaseModel):
    backend: Literal["chroma"] = "chroma"


class ChunkerConfig(BaseModel):
    chunk_size: int = 500
    chunk_overlap: int = 50


class SearchConfig(BaseModel):
    top_k: int = 5
    min_score: float = 0.3


class QuotaConfig(BaseModel):
    max_users: int = 30
    max_doc_size_mb: int = 100
    max_total_size_mb: int = 500
    allowed_extensions: list[str] = Field(
        default_factory=lambda: [".pdf", ".docx", ".xlsx", ".md", ".txt"]
    )


class AdminConfig(BaseModel):
    username: str
    password_hash: str = ""
    jwt_secret: str = ""


class AppConfig(BaseModel):
    server: ServerConfig
    embedding: EmbeddingConfig
    vector_store: VectorStoreConfig
    chunker: ChunkerConfig
    search: SearchConfig
    quota: QuotaConfig
    admin: AdminConfig


def load_config(path: str | Path | None = None) -> AppConfig:
    """加载配置。优先用入参，回退到环境变量，再回退到 config.yaml。"""
    path = Path(path) if path else CONFIG_PATH
    if not path.is_file():
        raise FileNotFoundError(
            f"配置文件不存在: {path}\n"
            f"复制 config.example.yaml 为 {path.name} 并填入真实值"
        )
    with path.open("r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
    # 环境变量覆盖
    if sf_key := os.environ.get("SILICONFLOW_API_KEY"):
        data.setdefault("embedding", {})["api_key"] = sf_key
    if port := os.environ.get("PORT"):
        data.setdefault("server", {})["port"] = int(port)
    return AppConfig(**data)


def get_data_dir() -> Path:
    """数据根目录（用户文档、向量库、用户清单）。"""
    return Path(os.environ.get("DATA_DIR", "data")).resolve()


def get_users_file() -> Path:
    return get_data_dir() / "users.json"


def get_user_data_dir(user_id: str) -> Path:
    return get_data_dir() / "users" / user_id
