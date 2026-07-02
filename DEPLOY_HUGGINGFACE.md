# 部署到 Hugging Face Spaces（免费 Docker + 公网 HTTPS URL）

本文档说明如何把 `rag-mcp-cloud` 部署到 Hugging Face Spaces，获得公网 HTTPS URL（格式：`https://<user>-<space>.hf.space`），再把这个 URL 填进魔搭 MCP 广场。

---

## 为什么选 HF Spaces？

- **免费 Docker 部署**（比 Render 国内访问稍好，比 cpolar 简单）
- **自动 HTTPS** + 公网 URL
- **StreamableHttp 类型** MCP 服务的天然目标
- 不需要云服务器、不需要账号余额

---

## 步骤 1：创建 Hugging Face 账号（已有可跳过）

- 注册：https://huggingface.co/join
- 用户名建议简短（会成为 URL 一部分）：`zhao9969`

---

## 步骤 2：创建 Space（用浏览器）

1. 打开 https://huggingface.co/new-space
2. 填写：
   - **Owner**：选自己（`zhao9969`）
   - **Space name**：`rag-mcp-cloud`（最终 URL：`https://zhao9969-rag-mcp-cloud.hf.space`）
   - **License**：MIT
   - **Space SDK**：`Docker` ← 关键，必须选 Docker
   - **Space hardware**：`CPU basic`（免费，足够 BGE-small）
   - **Visibility**：`Public`
3. 点 **Create Space**
4. 浏览器会跳转到 Space 页面，提示 "Your Space is being created"

---

## 步骤 3：在 Space 仓库配环境变量（Secret）

在 Space 页面顶部点 **Settings** → **Variables and secrets**：

| Key | Value | 备注 |
|---|---|---|
| `EMBEDDING_PROVIDER` | `local` | 本地 BGE，不需 API key |
| `EMBEDDING_MODEL` | `BAAI/bge-small-zh-v1.5` | 100MB，CPU 跑 |
| `EMBEDDING_DEVICE` | `cpu` | HF Space 免费 plan 没 GPU |
| `EMBEDDING_BATCH_SIZE` | `16` | CPU 跑小一点 |
| `EMBEDDING_LOCAL_DIR` | `/app/data/hf_cache` | 模型缓存在数据卷里（容器重启不重下） |
| `HF_HOME` | `/app/data/hf_cache` | HuggingFace 官方缓存目录 |
| `ADMIN_JWT_SECRET` | `fxnparDwEKwHQi92YSBSoKmy4p7IkqZIkmNlm7icYb28fGST3M4_iazwrKkPKqNS` | 管理员后台 Bearer Token |
| `ADMIN_USERNAME` | `zhao9969` | 管理员登录名 |
| `MAX_USERS` | `30` | 用户数上限 |
| `MAX_DOC_SIZE_MB` | `100` | 单文档大小上限 |
| `MAX_TOTAL_SIZE_MB` | `500` | 总容量上限 |

注意：
- **不要把 `SILICONFLOW_API_KEY` 加进 HF Space**（用 local provider 不需要）
- 第一次构建会下载 BGE-small-zh 模型（100MB），耗时约 1-2 分钟；后续启动用 `/app/data/hf_cache` 缓存

---

## 步骤 4：准备持久化卷

HF Space 的容器重启会丢数据，**必须**给 `/app/data` 挂持久化卷：

1. Space 页面 **Settings** → **Storage**（或 **Files and versions** 旁边的 Settings）
2. **Persistent storage**：打开开关
3. **Mount path**：`/app/data`
4. 容量：默认 50GB 够用（可改 1-50GB）

---

## 步骤 5：把代码 push 到 Space 仓库

HF Space 创建后会给你一个 git 仓库地址（浏览器顶部会显示 SSH 和 HTTPS 两种 URL）。

需要：
1. 在 HF 账号设置里创建一个 **Write 权限的 Access Token**（https://huggingface.co/settings/tokens → New token → Role: Write → name: `rag-mcp-deploy`）
2. 把 token 复制下来（只显示一次）
3. 在本地执行：

```powershell
# 假设你的 HF 用户名是 zhao9969，Space 名是 rag-mcp-cloud
cd d:\rag-mcp-cloud

# 1. 添加 HF Space 远程仓库
git remote add hf https://oauth2:<HF_TOKEN>@huggingface.co/spaces/zhao9969/rag-mcp-cloud

# 2. 推送代码
git push hf master:main
```

第一次 push 会触发 Docker 镜像构建（约 5-10 分钟，因为要装 sentence-transformers + torch CPU）。

---

## 步骤 6：等待构建完成 + 验证

- 在 Space 页面看 **Logs** 标签，看到 `Uvicorn running on http://0.0.0.0:7860` 表示成功
- 公网 URL：`https://zhao9969-rag-mcp-cloud.hf.space`
- 健康检查：浏览器打开 `https://zhao9969-rag-mcp-cloud.hf.space/health` → `{"status":"ok",...}`
- 上传页：`https://zhao9969-rag-mcp-cloud.hf.space/upload`
- 管理后台：`https://zhao9969-rag-mcp-cloud.hf.space/admin`

---

## 步骤 7：在魔搭 MCP 广场创建服务

1. 打开 https://modelscope.cn/mcp/servers/create
2. 左上角切到 **自定义创建**
3. 填：
   - **服务类型**：StreamableHttp
   - **URL**：`https://zhao9969-rag-mcp-cloud.hf.space/mcp/mcp`
   - **托管类型**：`仅本地可用`（因为我们用 BGE 模型 + 用户数据，不适合魔搭托管）
4. 平台会自动 fetch 一次 URL 验证连通性，并通过 MCP list_tools 工具验证
5. 创建成功后，魔搭代理会给你的 MCP 服务一个分发 ID（形如 `zhao9969/rag-mcp-cloud`）
6. 别的 Trae / Claude Desktop 用户可以一键接入

---

## 常见问题

**Q: HF Space 构建失败 / 卡住？**
A: 大概率是 sentence-transformers 装 torch 慢。看 Logs 标签的报错，常见是网络拉包超时 — 等几分钟后 HF 会自动重试。

**Q: BGE 模型没下载？**
A: 第一次启动会从 huggingface.co 拉 BGE-small-zh-v1.5 模型（100MB）。如果 HF_HOME 配在 /app/data 下，下载完后会缓存到持久化卷，重启不重下。

**Q: 内存不够？**
A: HF Space CPU basic 给 16GB RAM，BGE-small 跑绰绰有余。如果用 bge-m3（1500MB）就需要 CPU upgrade 硬件。

**Q: 第一次启动慢？**
A: 加载 sentence-transformers + 模型需要 5-15 秒（一次性），第二次冷启动会快。
