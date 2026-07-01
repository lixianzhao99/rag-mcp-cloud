# RAG MCP Cloud

云端多用户 RAG 知识库 MCP Server。

* 单一服务实例，承载多个用户的私有知识库
* Trae Work / Claude Desktop 等 MCP 客户端直连
* 文档数据云端存储，**用户完全零本地安装**
* 适合 < 30 人的小团队试用

## 架构

```
┌──────────────────┐    HTTPS/Bearer Token    ┌──────────────────────────┐
│ Trae Work 网页版 │ ───────────────────────► │  RAG MCP Cloud Server   │
│ Claude Desktop   │                          │  (ModelScope / Docker)  │
└──────────────────┘                          │  ┌────────────────────┐  │
                                              │  │ FastMCP (/mcp)     │  │
                                              │  │ FastAPI (/, /api)  │  │
                                              │  └────────────────────┘  │
                                              │  ┌────────────────────┐  │
                                              │  │ data/users/        │  │
                                              │  │  ├── alice/        │  │
                                              │  │  │   ├── source/    │  │
                                              │  │  │   └── chroma/    │  │
                                              │  │  └── bob/          │  │
                                              │  └────────────────────┘  │
                                              │  ┌────────────────────┐  │
                                              │  │ SiliconFlow API    │  │
                                              │  │ (云端 Embedding)    │  │
                                              │  └────────────────────┘  │
                                              └──────────────────────────┘
```

## 快速开始

### 1. 准备 SiliconFlow API Key

注册 https://cloud.siliconflow.cn/  →  API 密钥  →  新建一个 key

### 2. 本地启动

```bash
cd D:\\rag-mcp-cloud

# 安装依赖
pip install -r requirements.txt

# 初始化 config.yaml
python scripts/init_config.py
# 编辑 config.yaml，填入 SiliconFlow API Key

# 添加用户（手动）
python scripts/add_user.py alice 张三
python scripts/add_user.py bob   李四

# 启动服务
python -m src.main
```

服务地址：
* MCP 端点：`http://localhost:7860/mcp`
* Web 上传：`http://localhost:7860/upload`
* 管理后台：`http://localhost:7860/admin`
* API 文档：`http://localhost:7860/docs`

### 3. Trae Work 配置

在 Trae Work 中：
1. 设置 → MCP 服务器 → 添加
2. 名称：`rag`
3. 类型：`HTTP`
4. URL：`https://你的域名/mcp`
5. Headers：`Authorization: Bearer user_xxx的完整_key`

### 4. 用户上传文档

浏览器打开 `https://你的域名/upload`：
1. 输入 user_id
2. 输入 API Key
3. 选择文件 → 上传
4. 点「构建知识库索引」

## 部署到魔搭 ModelScope

1. 注册 https://www.modelscope.cn/
2. 我的创空间 → 创建创空间 → Docker
3. 关联 Gitee 仓库 `rag-mcp-cloud`
4. 配置环境变量：
   * `SILICONFLOW_API_KEY` = `sk-...`
   * `PORT` = `7860`
5. 启动

## MCP 工具列表

| 工具 | 说明 |
|------|------|
| `list_documents` | 列出我的知识库文档 |
| `search_knowledge_base` | 检索我的知识库 |
| `build_knowledge_base` | 重建索引 |
| `delete_document` | 删除某个文档的索引 |
| `clear_knowledge_base` | 清空我的知识库 |
| `get_stats` | 统计信息 |

## 配置项（config.yaml）

| 项 | 默认 | 说明 |
|------|------|------|
| `server.port` | 7860 | HTTP 端口 |
| `embedding.model` | BAAI/bge-m3 | 向量模型 |
| `quota.max_users` | 30 | 用户数上限 |
| `quota.max_doc_size_mb` | 100 | 单文档大小 |
| `quota.max_total_size_mb` | 500 | 单用户总容量 |
| `quota.allowed_extensions` | 见 yaml | 支持的文件类型 |
| `admin.jwt_secret` | 随机生成 | 管理员 Token |

## 项目结构

```
rag-mcp-cloud/
├── config.example.yaml     # 配置模板
├── requirements.txt
├── Dockerfile
├── data/                   # 运行时数据（gitignore）
│   ├── users.json          # 用户清单
│   └── users/              # 用户数据
│       ├── alice/
│       │   ├── source/     # 源文档
│       │   └── chroma/     # 向量库
│       └── bob/
├── src/
│   ├── main.py             # 入口
│   ├── config.py
│   ├── auth.py             # Bearer 鉴权
│   ├── users.py            # 用户管理
│   ├── chunker.py
│   ├── knowledge_base.py   # 知识库核心
│   ├── server.py           # FastMCP
│   ├── web/                # FastAPI Web
│   │   ├── app.py
│   │   ├── templates/
│   │   └── static/
│   ├── embedders/          # Embedding
│   │   └── siliconflow.py
│   ├── parsers/            # 5 种文件解析
│   └── vector_store/
│       └── chroma_store.py
└── scripts/
    ├── init_config.py      # 初始化配置
    ├── add_user.py         # 添加用户
    ├── list_users.py       # 列出用户
    └── gen_secret.py       # 生成密钥
```

## License

MIT
