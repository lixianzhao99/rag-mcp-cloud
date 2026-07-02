# RAG MCP Cloud 用户手册

> 适用角色：**终端用户**（用 AI 查文档的人）和**管理员**（管账号的人）。
> 读完这份就能用，不用再问别人。

---

## 0. 先搞清楚 3 个 URL

| 用途 | 地址（本地） | 地址（云端） |
|------|-------------|-------------|
| **MCP 端点**（AI 客户端连这里） | `http://localhost:7860/mcp/mcp` | `https://zhao9969-rag-mcp-cloud.modelscope.cn/mcp/mcp` |
| **用户上传页**（浏览器上传文档） | `http://localhost:7860/upload` | `https://zhao9969-rag-mcp-cloud.modelscope.cn/upload` |
| **管理员后台**（管理用户） | `http://localhost:7860/admin` | `https://zhao9969-rag-mcp-cloud.modelscope.cn/admin` |
| 健康检查 | `http://localhost:7860/health` | `/health` |
| API 文档（Swagger） | `http://localhost:7860/docs` | `/docs` |

> **本地** = 你自己电脑上跑的服务（`python -m src.main`）
> **云端** = 部署到魔搭后的公网地址（所有人共用，但数据隔离）

---

# A. 终端用户篇

## A1. 我怎么连上 RAG MCP Cloud？

### 步骤 1：拿到你的 2 个东西
| 项 | 哪里来 |
|----|--------|
| `user_id`（如 `zhao9969`） | 管理员给你 |
| `API Key`（如 `user_utVVhMzVWZJqOiMSjp2gLMTIydUNpGl6`） | 管理员给你（**妥善保管，不要外泄**） |

### 步骤 2：在 Trae Work 网页版配 MCP

1. 打开 Trae Work 网页版 → 右上角 ⚙️ → **Settings** → **MCP** → 找到 **手动配置 / Edit JSON** 入口
2. 把下面 JSON 粘到配置框里：

```json
{
  "mcpServers": {
    "rag-cloud": {
      "url": "http://localhost:7860/mcp/mcp",
      "headers": {
        "Authorization": "Bearer user_utVVhMzVWZJqOiMSjp2gLMTIydUNpGl6"
      }
    }
  }
}
```

> ⚠️ **3 个必看**：
> - 名称 `rag-cloud` 只是个名字，**可以改成 `my-kb` / `公司知识库` 等任何名**——但**不能和已有的重名**！如果报"MCP 服务名称已存在"，换个名字或先删除旧的。
> - URL 路径是 **`/mcp/mcp`**（双 mcp），不是 `/mcp`
> - 本地地址是 `http://`（不是 https），云端才是 `https://`

3. 点「确认」→ Trae Work 显示 **6 个工具已发现**：
   - `list_documents` 列出我的文档
   - `search_knowledge_base` 检索
   - `build_knowledge_base` 重建索引
   - `delete_document` 删除某文档
   - `clear_knowledge_base` 清空
   - `get_stats` 统计

4. **如果配错 / 名称冲突**：去 MCP 列表里**删除**旧条目，再回来加新的。

---

## A2. 我怎么往知识库加文档？

### 方式 1：浏览器上传（推荐新手）

1. 浏览器打开 **`http://localhost:7860/upload`**
2. 填表：
   - **用户 ID**：`zhao9969`
   - **API Key**：粘贴 `user_utVVhMzVWZJqOiMSjp2gLMTIydUNpGl6`（输入框是密码框）
   - **选择文件**：点选 1 个或多个文件（PDF/Word/Excel/MD/TXT）
3. 点 **「上传」** → 看到 `saved: [...]` 表示成功
4. **关键步骤**：点 **「🔨 构建知识库索引」** ← 漏了这一步 AI 就搜不到

### 方式 2：命令行上传（适合脚本）

```powershell
# 上传单个文件
curl.exe -X POST http://localhost:7860/api/users/zhao9969/upload `
  -H "Authorization: Bearer user_utVVhMzVWZJqOiMSjp2gLMTIydUNpGl6" `
  -F "files=@D:\docs\合同.pdf"

# 一次性上传多个
curl.exe -X POST http://localhost:7860/api/users/zhao9969/upload `
  -H "Authorization: Bearer user_utVVhMzVWZJqOiMSjp2gLMTIydUNpGl6" `
  -F "files=@D:\docs\1.pdf" -F "files=@D:\docs\2.docx"

# 触发重建索引
curl.exe -X POST http://localhost:7860/api/users/zhao9969/build `
  -H "Authorization: Bearer user_utVVhMzVWZJqOiMSjp2gLMTIydUNpGl6" `
  -F "force=false"
```

---

## A3. 我可以传什么格式？

支持 **5 种**：

| 后缀 | 类型 |
|------|------|
| `.pdf` | PDF 文档 |
| `.docx` | Word 文档 |
| `.xlsx` | Excel 表格 |
| `.md` | Markdown |
| `.txt` | 纯文本 |

> 不支持：`.doc`（旧 Word）、`.ppt`、图片、`.csv`、代码文件等。

## A4. 容量限制

- **单文件**：最大 100 MB
- **我的总容量**：最大 500 MB
- **上传文件数**：无硬限，但越多构建越慢

---

## A5. 在 Trae Work 里怎么用？

直接跟 AI 对话，AI 会**自动**调用知识库工具。例：

- "查一下我上传的医疗器械分类"
- "总结我所有技术文档里关于 Transformer 的内容"
- "我的合同里 2024 年的付款条款是怎么写的？"

AI 内部流程：
```
你提问 → AI 调 search_knowledge_base("你的问题") → 返回相关片段 → AI 整理成答案
```

## A6. 我想删某个文档怎么办？

两种方法：

**方法 1：用 Trae Work 调工具**
> "帮我删除 source_file 是 '合同/2023.pdf' 的索引"

AI 会调 `delete_document("合同/2023.pdf")` 工具。

**方法 2：直接上传同名文件覆盖 + 重建索引**
> 删不了源文件（Trae Work 没这能力），但**向量索引可以删**。

---

## A7. 常见问题（用户篇）

**Q1：上传后 AI 搜不到内容？**
A：你**漏点了「🔨 构建知识库索引」**。上传 ≠ 入库，必须点构建。

**Q2：构建索引要多久？**
A：100 个文档约 1-3 分钟，文档越多越久。期间可以继续上传。

**Q3：API Key 泄露了怎么办？**
A：**立即找管理员重置**。管理员后台 → 选用户 → 重新生成 API Key（或删除重建）。

**Q4：能传多少文档？**
A：总大小不超过 500 MB；文件数无硬限。

**Q5：上传的文件存在哪里？**
A：服务端 `data/users/<你的user_id>/source/`。云端持久化卷里。**不会泄漏给其他用户**——每人独立目录 + 独立 ChromaDB collection。

**Q6：MCP 工具调成功了但 AI 没回答？**
A：MCP 只是给 AI 提供"工具"，AI 用不用、怎么用是 AI 自己的事。问得太模糊 AI 可能不用工具——把问题说具体点。

---

# B. 管理员篇

## B1. 管理员后台在哪里？

浏览器打开 **`http://localhost:7860/admin`**

在「管理员 Token」输入框粘贴：
```
fxnparDwEKwHQi92YSBSoKmy4p7IkqZIkmNlm7icYb28fGST3M4_iazwrKkPKqNS
```
（这串在 `config.yaml` 的 `admin.jwt_secret` 字段，部署到魔搭时也要作为环境变量填）

点 **「加载用户列表」** → 看到所有用户。

## B2. 后台能做什么？

| 操作 | 怎么操作 | 效果 |
|------|---------|------|
| **看所有用户** | 点「加载用户列表」 | 显示 user_id / 姓名 / API Key / 状态 / 文档数 / 占用大小 |
| **添加新用户** | 底部填 `user_id` + `姓名` → 添加 | 立即生成新 API Key，复制给用户 |
| **停用用户** | 列表点「停用」 | 用户立即无法调任何工具（但数据保留） |
| **启用用户** | 列表点「启用」 | 恢复使用 |
| **删除用户** | 列表点「删除」→ 确认 | ⚠️ **用户、所有文档、所有向量库全删**，不可恢复 |

## B3. 命令行管理（更稳）

后台页面只适合偶尔操作。如果你常加用户，命令行更快：

```powershell
# 添加用户
D:\RagMCPServer\.venv\Scripts\python.exe D:\rag-mcp-cloud\scripts\add_user.py alice 张三

# 列出所有用户
D:\RagMCPServer\.venv\Scripts\python.exe D:\rag-mcp-cloud\scripts\list_users.py

# 重置某用户 API Key：先在后台删除再重建
# （脚本暂未提供 update，删除+重建最干净）
```

## B4. 容量 / 配额在哪改？

打开 `config.yaml`：

```yaml
quota:
  max_users: 30          # 用户数上限
  max_doc_size_mb: 100   # 单文档
  max_total_size_mb: 500 # 单用户总容量
  allowed_extensions:    # 支持的文件类型
    - .pdf
    - .docx
    - .xlsx
    - .md
    - .txt
```

改完**重启服务**生效。部署到云端时用环境变量（`MAX_USERS` 等）。

## B5. 我加满了 30 个用户怎么办？

- 改 `quota.max_users`（在 `config.yaml`），重启
- 或在云端改 `MAX_USERS` 环境变量

## B6. 用户说"AI 找不到我刚上传的文档"

排查步骤：
1. 让用户**重新点「🔨 构建知识库索引」**（99% 的情况是漏了）
2. 后台看 `doc_count` 是否 > 0，不为 0 说明源文件在
3. 看 `total_size_bytes` > 0 吗
4. 不行就 `force=true` 强制重建

## B7. 用户数据在哪里？备份怎么做？

数据都在：`D:\rag-mcp-cloud\data\` （本地） 或 `/app/data/` （云端）

```
data/
├── users.json              ← 用户清单
└── users/
    ├── zhao9969/
    │   ├── source/         ← 源文档
    │   └── chroma/         ← 向量库
    ├── alice/
    │   ├── source/
    │   └── chroma/
```

**备份 = 备份整个 `data/` 目录**：

```powershell
# 本地
Compress-Archive -Path D:\rag-mcp-cloud\data -DestinationPath D:\backup\data-20260701.zip

# 云端（魔搭）
# 进容器 → tar -czf /tmp/backup.tar.gz /app/data
```

---

# C. 故障排查速查表

| 症状 | 原因 | 解决 |
|------|------|------|
| `MCP 服务名称已存在` | 名称重复 | 改名（如 `rag-cloud`）或先删旧的 |
| `localhost:7860` 连不上 | 服务没跑 | `scripts\start.bat` 启动 |
| `/mcp/mcp` 报 `Parse error` | JSON 格式错 | 检查配置文件 JSON 语法 |
| `MCP initialize` 返回非 200 | 端口被占 | `netstat -ano | findstr 7860` 看谁占着 |
| `搜索返回空 hits` | 没构建索引 | 重新点「构建知识库索引」 |
| `Embedding 失败 HTTP 401` | SF API Key 错 | 检查 `config.yaml` 的 `embedding.api_key` |
| `Embedding 失败 HTTP 429` | SF 限流 | 改小 `embedding.batch_size`（默认 32 → 8） |
| `/admin` 报"无效的管理员 Token" | Token 错 | 复制 `config.yaml` 的 `admin.jwt_secret` |
| 上传报"超过总容量 500MB 限制" | 用户已满 | 让用户删旧文档 |
| 容器重启后用户数据全丢 | 没挂持久化卷 | 魔搭 → 创空间设置 → 挂 `/app/data` 卷 |
| `get_stats` 返回 0 但有 source 文件 | 没构建 | 调 `build_knowledge_base(force=true)` |

---

# D. 联系 / 反馈

- 部署/账号问题 → 找管理员（你拿到 API Key 的人）
- 代码 Bug → 提 Issue 到 Gitee: https://gitee.com/zhao9969/rag-mcp-cloud
- 模型相关（Embedding 慢/失败）→ 查 SiliconFlow 状态: https://status.siliconflow.cn/

---

**版本**：v0.1.0
**最后更新**：2026-07-01
