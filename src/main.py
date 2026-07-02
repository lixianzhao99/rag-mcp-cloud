"""主入口：把 FastMCP 和 FastAPI 挂在同一个 ASGI app 上。

路由：
  /mcp/         → MCP 协议（Trae Work / Claude Desktop 连接这里）
  /             → 主页
  /upload       → 用户上传页
  /admin        → 管理员后台
  /api/...      → REST API
  /docs         → Swagger
  /health       → 健康检查
"""
from __future__ import annotations
import logging
import sys
from pathlib import Path

import uvicorn
from starlette.applications import Starlette
from starlette.middleware import Middleware
from starlette.middleware.cors import CORSMiddleware
from starlette.routing import Mount, Route

# 把 src 加进 sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.config import load_config  # noqa: E402
from src.server import init_server  # noqa: E402
from src.web.app import init_web  # noqa: E402

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
log = logging.getLogger("rag-mcp-cloud")


def create_app() -> Starlette:
    config = load_config()
    log.info("配置加载完成: server=%s:%s", config.server.host, config.server.port)
    log.info("Embedding: %s @ %s", config.embedding.model, config.embedding.base_url)
    log.info("配额: max_users=%s, max_doc_size=%sMB, max_total=%sMB",
             config.quota.max_users, config.quota.max_doc_size_mb, config.quota.max_total_size_mb)

    # 初始化 MCP
    mcp = init_server(config)
    # 初始化 Web
    web = init_web(config)

    # FastMCP 3.x 的 http_app 需要 lifespan 注入到父 app，
    # 否则 StreamableHTTPSessionManager 不会启动（Task group not initialized）
    mcp_app = mcp.http_app(transport="streamable-http")

    app = Starlette(
        routes=[
            # MCP 端点：FastMCP 内部 path 是 /mcp，外层再 Mount 一层变成 /mcp/mcp
            # Trae / Claude Desktop 连 http://host:7860/mcp/mcp
            Mount("/mcp", mcp_app),
            Mount("/", web),
        ],
        middleware=[
            Middleware(
                CORSMiddleware,
                allow_origins=["*"],
                allow_methods=["*"],
                allow_headers=["*"],
            ),
        ],
        lifespan=mcp_app.lifespan,
    )
    return app


app = create_app()


if __name__ == "__main__":
    config = load_config()
    uvicorn.run(
        "src.main:app",
        host=config.server.host,
        port=config.server.port,
        log_level="info",
        access_log=True,
    )
