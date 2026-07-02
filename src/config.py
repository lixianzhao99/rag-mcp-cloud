"""配置加载模块。

优先级：环境变量 > config.yaml

支持两种启动模式：
1. 本地开发：使用 config.yaml
2. 云端部署：环境变量优先，config.yaml 缺失时自动从 env 构造
"""
from __future__ import annotations
import os
import secrets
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


def _build_from_env() -> dict:
    """当 config.yaml 不存在时，从环境变量构造完整配置（云端部署用）。"""
    api_key = os.environ.get("SILICONFLOW_API_KEY")
    if not api_key:
        raise RuntimeError(
            "云端模式必须设置 SILICONFLOW_API_KEY 环境变量；"
            "或挂载 config.yaml（设 CONFIG_PATH 指向它）"
        )
    admin_jwt = os.environ.get("ADMIN_JWT_SECRET") or secrets.token_urlsafe(48)
    return {
        "server": {
            "host": "0.0.0.0",
            "port": int(os.environ.get("PORT", "7860")),
        },
        "embedding": {
            "provider": "siliconflow",
            "api_key": api_key,
            "base_url": os.environ.get("SILICONFLOW_BASE_URL", "https://api.siliconflow.cn/v1"),
            "model": os.environ.get("SILICONFLOW_MODEL", "BAAI/bge-m3"),
        },
        "vector_store": {"backend": "chroma"},
        "chunker": {"chunk_size": 500, "chunk_overlap": 50},
        "search": {"top_k": 5, "min_score": 0.3},
        "quota": {
            "max_users": int(os.environ.get("MAX_USERS", "30")),
            "max_doc_size_mb": int(os.environ.get("MAX_DOC_SIZE_MB", "100")),
            "max_total_size_mb": int(os.environ.get("MAX_TOTAL_SIZE_MB", "500")),
            "allowed_extensions": [".pdf", ".docx", ".xlsx", ".md", ".txt"],
        },
        "admin": {
            "username": os.environ.get("ADMIN_USERNAME", "admin"),
            "password_hash": os.environ.get("ADMIN_PASSWORD_HASH", ""),
            "jwt_secret": admin_jwt,
        },
    }


def _apply_env_overrides(data: dict) -> dict:
    """环境变量覆盖 yaml 中的同名项。"""
    if sf_key := os.environ.get("SILICONFLOW_API_KEY"):
        data.setdefault("embedding", {})["api_key"] = sf_key
    if port := os.environ.get("PORT"):
        data.setdefault("server", {})["port"] = int(port)
    if admin_jwt := os.environ.get("ADMIN_JWT_SECRET"):
        data.setdefault("admin", {})["jwt_secret"] = admin_jwt
    if admin_user := os.environ.get("ADMIN_USERNAME"):
        data.setdefault("admin", {})["username"] = admin_user
    if pwd_hash := os.environ.get("ADMIN_PASSWORD_HASH"):
        data.setdefault("admin", {})["password_hash"] = pwd_hash
    return data


def load_config(path: str | Path | None = None) -> AppConfig:
    """加载配置。

    顺序：
    1. CONFIG_PATH 指向的文件（默认 config.yaml）
    2. 文件不存在 → 从环境变量构造（云端模式）
    3. 最后用环境变量覆盖文件中的同名项
    """
    path = Path(path) if path else CONFIG_PATH
    if path.is_file():
        with path.open("r", encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
        data = _apply_env_overrides(data)
    else:
        # 云端模式：仅靠环境变量
        data = _build_from_env()
    return AppConfig(**data)


def get_data_dir() -> Path:
    """数据根目录（用户文档、向量库、用户清单）。"""
    return Path(os.environ.get("DATA_DIR", "data")).resolve()


def get_users_file() -> Path:
    return get_data_dir() / "users.json"


def get_user_data_dir(user_id: str) -> Path:
    return get_data_dir() / "users" / user_id
