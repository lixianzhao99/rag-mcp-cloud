# 魔搭（ModelScope）创空间部署指南

> 目标：把 rag-mcp-cloud 部署到魔搭创空间，让 Trae Work 网页版能直接用 `https://xxx.modelscope.cn/mcp/mcp` 作为 MCP 服务。

---

## 0. 架构

```
┌────────────────────────────────────────────────────────────────┐
│  Trae Work（用户浏览器）                                         │
│  ↓ HTTPS                                                       │
│  https://<username>-rag-mcp-cloud.modelscope.cn                  │
│  ├─ /              （首页）                                      │
│  ├─ /upload        （用户上传页）                                 │
│  ├─ /admin         （管理员后台）                                 │
│  ├─ /docs          （API 文档）                                  │
│  └─ /mcp/mcp       （FastMCP streamable-http 端点）              │
└────────────────────────────────────────────────────────────────┘
                              ↓
┌────────────────────────────────────────────────────────────────┐
│  魔搭创空间容器（python:3.11-slim）                              │
│  - FastAPI + FastMCP                                            │
│  - ChromaDB 持久化在 /app/data（挂载卷 /data → /app/data）      │
│  - 用户认证：API Key                                            │
│  - Embedding：直接 HTTPS 调 SiliconFlow（容器内不占内存）         │
└────────────────────────────────────────────────────────────────┘
                              ↓ HTTPS（仅传文本片段）
                  ┌──────────────────────┐
                  │ SiliconFlow API      │
                  │ BAAI/bge-m3          │
                  └──────────────────────┘
```

---

## 1. 在魔搭创建创空间

1. 登录 https://modelscope.cn → 右上角 **创空间** → **创建创空间**
2. 填写：
   - **空间名**：`rag-mcp-cloud`
   - **可见性**：私有
   - **SDK / Runtime**：选 **Docker**（不是 Gradio / Streamlit，因为我们是 FastAPI + FastMCP）
   - **硬件**：CPU 即可（Embedding 都走云端），建议 ≥ 2 vCPU / 4 GB
3. 创建后魔搭会生成一个 Git 仓库地址，形如：
   ```
   https://www.modelscope.cn/<your-username>/rag-mcp-cloud.git
   ```
   （也可以绑你自己的 Gitee `https://gitee.com/zhao9969/rag-mcp-cloud`，推荐）

---

## 2. 推送代码

### 方式 A：推到魔搭自带的 Git（最简单）

```powershell
cd D:\RagMCPServer\rag-mcp-cloud

# 第一次推送
git init
git add .
git commit -m "feat: rag-mcp-cloud initial release"
git remote add modelscope https://www.modelscope.cn/zhao9969/rag-mcp-cloud.git
git push -u modelscope main
```

### 方式 B：推到 Gitee，魔搭配 webhook（推荐，国内更快）

1. 先在 Gitee 仓库 https://gitee.com/zhao9969/rag-mcp-cloud 创建空仓库
2. 推送代码（同上，把 remote 换成 Gitee URL）
3. 魔搭创空间 → 设置 → **代码源** → 选 Gitee，填仓库地址

---

## 3. 配置环境变量

在魔搭创空间 → **设置** → **环境变量 / 变量与文件** 添加：

| 变量名 | 必填 | 值 | 说明 |
|---|---|---|---|
| `SILICONFLOW_API_KEY` | ✅ | `sk-rpheyvldkkoysoqmfjyrlwacjbfmvpfaakxsauxsfzznetyo` | 你的 SF API Key |
| `ADMIN_USERNAME` | ✅ | `zhao9969` | 管理员账号 |
| `ADMIN_JWT_SECRET` | ✅ | （用 `gen_secret.py` 生成一个） | 管理员后台 Bearer Token；**每次部署固定同一个**，否则已有用户列表会丢权限 |
| `MAX_USERS` | ⬜ | `30` | 用户上限 |
| `MAX_DOC_SIZE_MB` | ⬜ | `100` | 单文档 |
| `DATA_DIR` | ⬜ | `/app/data` | 数据根目录（持久化卷挂这里） |

> ⚠️ **不要把 `config.yaml` 推到仓库**——它已在 `.gitignore`。代码层已经支持"无 yaml 纯环境变量"模式（见 `src/config.py` 的 `_build_from_env`）。

---

## 4. 配置持久化卷

魔搭创空间 → **设置** → **持久化存储**：

- 挂载路径：`/app/data`（与 `DATA_DIR` 保持一致）
- 大小：≥ 5 GB（30 用户 × 100 MB 文档 + 向量库）

> 不挂卷的话，重启容器 `data/users.json` 和 ChromaDB 会全丢。

---

## 5. 配置端口

创空间 → **设置** → **端口**：

- HTTP 端口：`7860`
- 协议：HTTP
- 不需要 HTTPS（魔搭自动给公网域名加 TLS）

---

## 6. 触发构建

创空间 → **构建** → 推代码后自动构建（或手动点 **重新构建**）：

- 构建时间：约 3-5 分钟（pip 装依赖 + 复制代码）
- 日志：实时显示 `pip install` 进度和 `python -m src.main` 启动日志

启动成功的标志：
```
INFO:     Started server process
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:7860
INFO:     mcp.server.streamable_http_manager: StreamableHTTP session manager started
```

---

## 7. 验证部署

创空间启动后，公网 URL 形如：
```
https://zhao9969-rag-mcp-cloud.modelscope.cn
```

测试：
```bash
# 健康检查
curl https://zhao9969-rag-mcp-cloud.modelscope.cn/health

# MCP 端点
curl -X POST https://zhao9969-rag-mcp-cloud.modelscope.cn/mcp/mcp \
     -H "Content-Type: application/json" \
     -H "Accept: application/json, text/event-stream" \
     -d '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"test","version":"1.0"}}}'
```

预期：返回 200 + `protocolVersion: 2024-11-05`。

---

## 8. 在 Trae Work 中配置 MCP

1. Trae Work 网页 → **MCP 服务器** → **添加**
2. 填：
   - **Name**: `RAG MCP Cloud`
   - **URL**: `https://zhao9969-rag-mcp-cloud.modelscope.cn/mcp/mcp`
   - **Transport**: `streamable-http`
   - **Auth Header**（在 tools 内部调用时使用）：
     - Header: `Authorization`
     - Value: `Bearer <user_api_key>`（用户从 `/upload` 页注册后获得）
3. 保存

> 当前架构：MCP 端点本身不需要 API Key（任何人能 initialize），但调用工具时 `Authorization: Bearer <api_key>` 头部必须有效。Trae Work 的 MCP 客户端需要在每次工具调用时动态注入用户的 API Key——这一点可能要在 Trae Work 那边的 MCP 客户端做适配，或者我们后面加一层 token 中转。

---

## 9. 初始化管理员用户

部署成功后，需要在容器内添加管理员用户。

### 方法 1：通过 Web 管理员后台（推荐）

1. 浏览器打开 `https://...modelscope.cn/admin`
2. 用 `ADMIN_USERNAME` + `ADMIN_JWT_SECRET` 登录（JWT 模式）
3. 手动添加 `zhao9969` 用户

### 方法 2：临时进入容器执行脚本

魔搭创空间 → **设置** → **开发容器**（或 Terminal）→ 执行：
```bash
python scripts/add_user.py zhao9969 "赵管理员"
```

---

## 10. 数据迁移 & 备份

### 备份
```bash
# 持久化卷挂到 /app/data，备份整个目录
tar -czf backup_$(date +%Y%m%d).tar.gz /app/data
```

### 恢复
```bash
# 解压到持久化卷
tar -xzf backup_xxx.tar.gz -C /app/data
```

### 从本地迁移到云端
1. 本地 `D:\RagMCPServer\rag-mcp-cloud\data\users.json` → 上传到创空间 `/app/data/users.json`
2. 每个用户的 `data/users/{uid}/chroma/` 目录 → 上传到 `/app/data/users/{uid}/chroma/`
3. 重启创空间容器

---

## 11. 常见问题

| 问题 | 排查 |
|---|---|
| 启动报 `ModuleNotFoundError` | 看构建日志的 `pip install` 段；requirements.txt 是否都装上 |
| `/mcp/mcp` 返回 500 | 看启动日志；多半是 lifespan 没初始化（确认用最新 main.py） |
| 容器重启后用户丢失 | 没挂持久化卷；回去配 `DATA_DIR=/app/data` 挂卷 |
| Embedding 调用超时 | SiliconFlow 偶尔抽风，前端加重试；检查 `SILICONFLOW_API_KEY` 是否对 |
| `admin.html` 改完没生效 | 模板 cache：重启创空间容器 |

---

## 12. 部署后 1 分钟冒烟测试

```bash
# 1. health
curl -s https://zhao9969-rag-mcp-cloud.modelscope.cn/health

# 2. MCP initialize
curl -s -X POST https://zhao9969-rag-mcp-cloud.modelscope.cn/mcp/mcp \
     -H "Content-Type: application/json" \
     -H "Accept: application/json, text/event-stream" \
     -d '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"smoke","version":"1.0"}}}'

# 3. 上传一个测试文件
curl -X POST https://zhao9969-rag-mcp-cloud.modelscope.cn/api/users/zhao9969/upload \
     -H "Authorization: Bearer <user_api_key>" \
     -F "files=@test.txt"

# 4. 构建知识库
curl -X POST https://zhao9969-rag-mcp-cloud.modelscope.cn/api/users/zhao9969/build \
     -H "Authorization: Bearer <user_api_key>" \
     -F "force=true"
```

全部返回 200 = 部署完成 ✅
