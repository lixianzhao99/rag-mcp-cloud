"""用户管理（基于 JSON 文件）。"""
from __future__ import annotations
import json
import threading
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Optional


@dataclass
class User:
    user_id: str
    name: str
    api_key: str
    created_at: str
    enabled: bool = True
    doc_count: int = 0
    total_size_bytes: int = 0

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "User":
        return cls(**d)


class UserStore:
    _instance: Optional["UserStore"] = None
    _lock = threading.Lock()

    def __init__(self, users_file: Path):
        self.users_file = users_file
        self.users_file.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._load()

    @classmethod
    def get_instance(cls) -> "UserStore":
        if cls._instance is None:
            from .config import get_users_file
            cls._instance = cls(get_users_file())
        return cls._instance

    def _load(self) -> None:
        if not self.users_file.is_file():
            self._users: dict[str, User] = {}
            return
        with self.users_file.open("r", encoding="utf-8") as f:
            raw = json.load(f)
        self._users = {u["user_id"]: User.from_dict(u) for u in raw.get("users", [])}

    def _save(self) -> None:
        with self.users_file.open("w", encoding="utf-8") as f:
            json.dump(
                {"users": [u.to_dict() for u in self._users.values()]},
                f,
                ensure_ascii=False,
                indent=2,
            )

    def list(self) -> list[User]:
        return list(self._users.values())

    def get(self, user_id: str) -> Optional[User]:
        return self._users.get(user_id)

    def find_by_api_key(self, api_key: str) -> Optional[User]:
        for u in self._users.values():
            if u.api_key == api_key:
                return u
        return None

    def add(self, user: User) -> None:
        with self._lock:
            if user.user_id in self._users:
                raise ValueError(f"user_id 已存在: {user.user_id}")
            self._users[user.user_id] = user
            self._save()

    def update(self, user: User) -> None:
        with self._lock:
            if user.user_id not in self._users:
                raise ValueError(f"user_id 不存在: {user.user_id}")
            self._users[user.user_id] = user
            self._save()

    def delete(self, user_id: str) -> None:
        with self._lock:
            if user_id not in self._users:
                raise ValueError(f"user_id 不存在: {user_id}")
            del self._users[user_id]
            self._save()
