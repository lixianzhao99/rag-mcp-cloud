"""FastMCP HTTP 服务器（多用户隔离）。

暴露工具：
  - list_documents()                列出我的文档
  - search_knowledge_base(query)    检索
  - build_knowledge_base(force)     重建索引
  - delete_document(source_file)    删除单个文档的索引
  - clear_knowledge_base()          清空我的知识库
  - get_stats()                     统计信息

用户身份通过 HTTP Header 传入：
  Authorization: Bearer <api_key>
"""
from __future__ import annotations
from typing import Optional

from fastmcp import FastMCP, Context

from .auth import get_current_user
from .config import AppConfig
from .embedders import create_embedder
from .knowledge_base import KnowledgeBase
from .users import User, UserStore


# 单例（延迟初始化）
_config: AppConfig | None = None
_embedder = None
_mcp: FastMCP | None = None


def init_server(config: AppConfig) -> FastMCP:
    """初始化 FastMCP，注册所有工具。"""
    global _config, _embedder, _mcp
    _config = config
    _embedder = create_embedder(config.embedding)
    _mcp = FastMCP(
        name="rag-mcp-cloud",
        instructions=(
            "RAG 知识库 MCP Server。每个用户有自己的私有知识库。\n"
            "工具调用前需要 Bearer Token 鉴权。"
        ),
    )
    _register_tools(_mcp)
    return _mcp


def get_mcp() -> FastMCP:
    if _mcp is None:
        raise RuntimeError("MCP server 未初始化，先调用 init_server()")
    return _mcp


def _get_kb(user: User) -> KnowledgeBase:
    from .config import get_user_data_dir
    return KnowledgeBase(
        user_id=user.user_id,
        user_data_dir=get_user_data_dir(user.user_id),
        embedder=_embedder,
        chunk_size=_config.chunker.chunk_size,
        chunk_overlap=_config.chunker.chunk_overlap,
    )


def _register_tools(mcp: FastMCP) -> None:

    @mcp.tool()
    async def list_documents(ctx: Context) -> dict:
        """列出我知识库里所有文档。"""
        user = await _resolve_user(ctx)
        kb = _get_kb(user)
        docs = kb.list_documents()
        return {
            "user_id": user.user_id,
            "total_files": len(docs),
            "total_chunks": kb.count(),
            "documents": docs,
        }

    @mcp.tool()
    async def search_knowledge_base(
        query: str,
        top_k: int = 5,
        ctx: Context = None,
    ) -> dict:
        """在我的知识库中检索相关内容。

        参数:
          query: 检索关键词
          top_k: 返回前 N 条，默认 5
        """
        user = await _resolve_user(ctx)
        kb = _get_kb(user)
        hits = kb.search(query, top_k=top_k, min_score=_config.search.min_score)
        return {
            "user_id": user.user_id,
            "query": query,
            "hit_count": len(hits),
            "hits": [
                {
                    "score": round(h["score"], 4),
                    "source_file": h["metadata"].get("source_file", ""),
                    "content": h["document"][:500],
                }
                for h in hits
            ],
        }

    @mcp.tool()
    async def build_knowledge_base(force: bool = False, ctx: Context = None) -> dict:
        """构建/重建我的知识库索引。

        参数:
          force: True 表示强制重建（删掉旧的）
        """
        user = await _resolve_user(ctx)
        kb = _get_kb(user)
        if force:
            kb.clear()
        result = kb.build(force=force)
        return {
            "user_id": user.user_id,
            "total_files": result.total_files,
            "success_files": result.success_files,
            "failed_files": result.failed_files,
            "new_chunks": result.new_chunks,
            "total_chunks": result.total_chunks,
            "duration_sec": round(result.duration_sec, 2),
            "errors": result.errors[:10],
        }

    @mcp.tool()
    async def delete_document(source_file: str, ctx: Context = None) -> dict:
        """从我的知识库中删除某个文档的索引（不删除源文件）。

        参数:
          source_file: 相对 source/ 的路径，如 "合同/2024合同.pdf"
        """
        user = await _resolve_user(ctx)
        kb = _get_kb(user)
        deleted = kb.delete_document(source_file)
        return {
            "user_id": user.user_id,
            "source_file": source_file,
            "deleted_chunks": deleted,
        }

    @mcp.tool()
    async def clear_knowledge_base(ctx: Context = None) -> dict:
        """清空我的知识库所有向量（不删除源文件）。"""
        user = await _resolve_user(ctx)
        kb = _get_kb(user)
        kb.clear()
        return {"user_id": user.user_id, "status": "cleared"}

    @mcp.tool()
    async def get_stats(ctx: Context = None) -> dict:
        """获取我的知识库统计信息。"""
        user = await _resolve_user(ctx)
        kb = _get_kb(user)
        docs = kb.list_documents()
        return {
            "user_id": user.user_id,
            "name": user.name,
            "total_files": len(docs),
            "total_chunks": kb.count(),
            "total_size_bytes": sum(d.get("size_bytes", 0) for d in docs),
        }


async def _resolve_user(ctx: Context) -> User:
    """从 MCP 请求头里取 API Key，解析出 user。"""
    # FastMCP Context 暴露 request_context，可以拿 HTTP 请求
    try:
        req = ctx.request_context.request
        auth = req.headers.get("authorization", "")
    except Exception:
        auth = ""
    if not auth.startswith("Bearer "):
        raise ValueError("需要 Authorization: Bearer <api_key>")
    token = auth[7:].strip()
    user = UserStore.get_instance().find_by_api_key(token)
    if user is None:
        raise ValueError("无效的 API Key")
    if not user.enabled:
        raise ValueError(f"用户 {user.user_id} 已停用")
    return user
