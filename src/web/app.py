"""FastAPI 应用：上传页 + 管理员后台 + REST API。"""
from __future__ import annotations
import shutil
from datetime import datetime
from pathlib import Path
from typing import Annotated, Optional

from fastapi import (
    Body, Depends, FastAPI, File, Form, HTTPException, Header, Request, UploadFile,
)
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel

from ..config import AppConfig, get_user_data_dir
from ..embedders import create_embedder
from ..knowledge_base import KnowledgeBase
from ..users import User, UserStore
from .templates_dir import TEMPLATES_DIR, STATIC_DIR


# 顶层定义，避免 from __future__ import annotations 导致的 Pydantic 前向引用问题
class UserCreateReq(BaseModel):
    user_id: str
    name: str


# 全局（main.py 注入）
_config: AppConfig | None = None
_embedder = None


def init_web(config: AppConfig) -> FastAPI:
    global _config, _embedder
    _config = config
    _embedder = create_embedder(config.embedding)

    app = FastAPI(title="RAG MCP Cloud", version="0.1.0")

    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
    templates = Jinja2Templates(directory=str(TEMPLATES_DIR))

    # --------------------------------------------------------- 页面
    @app.get("/", response_class=HTMLResponse)
    async def index():
        return HTMLResponse(
            "<h1>RAG MCP Cloud</h1>"
            "<ul>"
            "<li><a href=\"/docs\">API 文档 (Swagger)</a></li>"
            "<li><a href=\"/upload\">用户上传页</a></li>"
            "<li><a href=\"/admin\">管理员后台</a></li>"
            "</ul>"
        )

    @app.get("/upload", response_class=HTMLResponse)
    async def upload_page(request: Request):
        return templates.TemplateResponse(request, "upload.html")

    @app.get("/admin", response_class=HTMLResponse)
    async def admin_page(request: Request):
        return templates.TemplateResponse(request, "admin.html")

    @app.get("/health")
    async def health():
        return {"status": "ok", "time": datetime.now().isoformat()}

    # --------------------------------------------------------- 用户 REST API
    @app.get("/api/users")
    async def list_users(_: Annotated[None, Depends(_require_admin)]):
        return {"users": [u.to_dict() for u in UserStore.get_instance().list()]}

    @app.post("/api/users")
    async def create_user(
        _admin: Annotated[None, Depends(_require_admin)],
        req: UserCreateReq = Body(...),
    ):
        from ..auth import generate_api_key
        store = UserStore.get_instance()
        if store.get(req.user_id):
            raise HTTPException(400, f"user_id 已存在: {req.user_id}")
        if len(store.list()) >= _config.quota.max_users:
            raise HTTPException(403, f"已达用户数上限 ({_config.quota.max_users})")
        api_key = generate_api_key()
        user = User(
            user_id=req.user_id,
            name=req.name,
            api_key=api_key,
            created_at=datetime.now().isoformat(),
        )
        store.add(user)
        return user.to_dict()

    @app.delete("/api/users/{user_id}")
    async def delete_user(user_id: str, _: None = Depends(_require_admin)):
        store = UserStore.get_instance()
        if not store.get(user_id):
            raise HTTPException(404, "user 不存在")
        store.delete(user_id)
        # 同时删除数据目录
        user_dir = get_user_data_dir(user_id)
        if user_dir.exists():
            shutil.rmtree(user_dir, ignore_errors=True)
        return {"deleted": user_id}

    @app.post("/api/users/{user_id}/enable")
    async def enable_user(user_id: str, enabled: bool = True, _: None = Depends(_require_admin)):
        store = UserStore.get_instance()
        user = store.get(user_id)
        if not user:
            raise HTTPException(404, "user 不存在")
        user.enabled = enabled
        store.update(user)
        return user.to_dict()

    # --------------------------------------------------------- 上传 API
    @app.post("/api/users/{user_id}/upload")
    async def upload_files(
        user_id: str,
        files: list[UploadFile] = File(...),
        authorization: Optional[str] = Header(None),
    ):
        # 用户鉴权（自己上传自己，或管理员）
        user = _resolve_user_or_admin(user_id, authorization)
        if not files:
            raise HTTPException(400, "未选择文件")
        user_dir = get_user_data_dir(user.user_id)
        source_dir = user_dir / "source"
        source_dir.mkdir(parents=True, exist_ok=True)

        # 检查总大小
        max_doc_size = _config.quota.max_doc_size_mb * 1024 * 1024
        current_size = sum(f.stat().st_size for f in source_dir.rglob("*") if f.is_file())
        saved = []
        for f in files:
            suffix = Path(f.filename).suffix.lower()
            if suffix not in _config.quota.allowed_extensions:
                raise HTTPException(400, f"不支持的文件类型: {suffix}")
            # 读全部检查大小
            content = await f.read()
            if len(content) > max_doc_size:
                raise HTTPException(400, f"{f.filename} 超过单文件 {max_doc_size // 1024 // 1024}MB 限制")
            current_size += len(content)
            if current_size > _config.quota.max_total_size_mb * 1024 * 1024:
                raise HTTPException(400, f"超过总容量 {_config.quota.max_total_size_mb}MB 限制")
            # 保存（用相对路径，允许子目录）
            rel = f.filename.replace("\\", "/").lstrip("/")
            target = source_dir / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content)
            saved.append(str(target.relative_to(source_dir)).replace("\\", "/"))

        # 更新用户统计
        user.total_size_bytes = sum(p.stat().st_size for p in source_dir.rglob("*") if p.is_file())
        user.doc_count = sum(1 for p in source_dir.rglob("*") if p.is_file())
        UserStore.get_instance().update(user)
        return {"saved": saved, "total_size_bytes": user.total_size_bytes}

    @app.post("/api/users/{user_id}/build")
    async def build_kb(
        user_id: str,
        force: bool = Form(False),
        authorization: Optional[str] = Header(None),
    ):
        user = _resolve_user_or_admin(user_id, authorization)
        kb = KnowledgeBase(
            user_id=user.user_id,
            user_data_dir=get_user_data_dir(user.user_id),
            embedder=_embedder,
            chunk_size=_config.chunker.chunk_size,
            chunk_overlap=_config.chunker.chunk_overlap,
        )
        if force:
            kb.clear()
        result = kb.build(force=force)
        return {
            "total_files": result.total_files,
            "success_files": result.success_files,
            "failed_files": result.failed_files,
            "new_chunks": result.new_chunks,
            "total_chunks": result.total_chunks,
            "duration_sec": round(result.duration_sec, 2),
            "errors": result.errors[:10],
        }

    @app.get("/api/users/{user_id}/documents")
    async def list_user_documents(user_id: str, authorization: Optional[str] = Header(None)):
        user = _resolve_user_or_admin(user_id, authorization)
        kb = KnowledgeBase(
            user_id=user.user_id,
            user_data_dir=get_user_data_dir(user.user_id),
            embedder=_embedder,
            chunk_size=_config.chunker.chunk_size,
            chunk_overlap=_config.chunker.chunk_overlap,
        )
        return {
            "documents": kb.list_documents(),
            "total_chunks": kb.count(),
        }

    @app.delete("/api/users/{user_id}/documents/{source_file:path}")
    async def delete_document(
        user_id: str,
        source_file: str,
        authorization: Optional[str] = Header(None),
    ):
        user = _resolve_user_or_admin(user_id, authorization)
        kb = KnowledgeBase(
            user_id=user.user_id,
            user_data_dir=get_user_data_dir(user.user_id),
            embedder=_embedder,
            chunk_size=_config.chunker.chunk_size,
            chunk_overlap=_config.chunker.chunk_overlap,
        )
        deleted = kb.delete_document(source_file)
        return {"deleted_chunks": deleted, "source_file": source_file}

    return app


# --------------------------------------------------------- helpers
def _resolve_user_or_admin(user_id: str, authorization: Optional[str]) -> User:
    """要么是用户本人（Bearer api_key），要么是管理员（Bearer admin_secret）。"""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "需要 Authorization 头")
    token = authorization[7:].strip()
    # 管理员
    if token == _config.admin.jwt_secret:
        user = UserStore.get_instance().get(user_id)
        if not user:
            raise HTTPException(404, "user 不存在")
        return user
    # 普通用户
    user = UserStore.get_instance().find_by_api_key(token)
    if user is None or not user.enabled:
        raise HTTPException(401, "无效或已停用的 API key")
    if user.user_id != user_id:
        raise HTTPException(403, "只能操作自己的知识库")
    return user


def _require_admin(authorization: Optional[str] = Header(None)) -> None:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "需要管理员 Bearer Token")
    token = authorization[7:].strip()
    if token != _config.admin.jwt_secret:
        raise HTTPException(401, "无效的管理员 Token")
