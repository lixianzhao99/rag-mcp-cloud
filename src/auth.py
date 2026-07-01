"""API Key 认证。

用户 API Key 形如 "user_xxxxxxxx"，管理员用单独的 admin token。
"""
from __future__ import annotations
import secrets
from dataclasses import dataclass
from typing import Optional

from fastapi import Header, HTTPException, status

from .users import UserStore, User


@dataclass
class AuthContext:
    user: User
    is_admin: bool = False


def generate_api_key() -> str:
    """生成新用户 API Key。"""
    return "user_" + secrets.token_urlsafe(24)


async def get_current_user(
    authorization: Optional[str] = Header(None),
) -> User:
    """从 Authorization 头解析用户。"""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid Authorization header",
        )
    token = authorization[7:].strip()
    user = UserStore.get_instance().find_by_api_key(token)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API key",
        )
    if not user.enabled:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User disabled",
        )
    return user


async def get_admin(
    authorization: Optional[str] = Header(None),
    config_admin_password_hash: str = "",
    config_admin_jwt_secret: str = "",
    config_admin_username: str = "",
) -> str:
    """管理员鉴权（简化版：直接对比密码哈希）。

    实际请求时由 web.app 注入配置。
    """
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Admin auth required",
        )
    token = authorization[7:].strip()
    if token != config_admin_jwt_secret:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid admin token",
        )
    return config_admin_username
