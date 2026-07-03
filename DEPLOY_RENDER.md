# 部署到 Render.com（免费 Web Service + 公网 HTTPS URL）

本文档说明如何把 `rag-mcp-cloud` 部署到 Render.com，获得公网 HTTPS URL（格式：`https://<service-name>.onrender.com`），再把这个 URL 填进魔搭 MCP 广场。

---

## 为什么选 Render？

- **免费** Web Service（CPU 0.1 / 512MB RAM，足够 BGE-small）
- **自动 HTTPS** + 公网 URL
- 支持 Docker / Public Git Repo 两种方式
- 国内访问不需梯子（裸 TCP/HTTPS）
- 不需要云服务器、不要账号余额

---

## 步骤 1：注册 Render 账号

- 注册：https://dashboard.render.com/register
- 选 **Sign up with Email**（国内邮箱即可，不用 GitHub）
- 验证邮箱后登录

---

## 步骤 2：创建 Web Service

1. 打开 https://dashboard.render.com/create
2. 选 **Public Git Repository**
3. **Git URL** 填：`https://gitee.com/zhao9969/rag-mcp-cloud.git`
4. 点 **Continue**

---

## 步骤 3：配置服务

| 字段 | 值 |
|---|---|
| **Name** | `rag-mcp-cloud`（URL 会变成 `https://rag-mcp-cloud.onrender.com`）|
| **Region** | Singapore（离国内最近）|
| **Branch** | `master` |
| **Runtime** | Docker |
| **Instance Type** | Free（512MB RAM）|

---

## 步骤 4：环境变量（Advanced → Add Environment Variable）

逐条添加（**Key / Value**）：

| Key | Value |
|---|---|
| `EMBEDDING_PROVIDER` | `local` |
| `EMBEDDING_MODEL` | `BAAI/bge-small-zh-v1.5` |
| `EMBEDDING_DEVICE` | `cpu` |
| `EMBEDDING_BATCH_SIZE` | `8`（512MB 内存要更小）|
| `EMBEDDING_LOCAL_DIR` | `/var/data/hf_cache` |
| `HF_HOME` | `/var/data/hf_cache` |
| `ADMIN_JWT_SECRET` | `fxnparDwEKwHQi92YSBSoKmy4p7IkqZIkmNlm7icYb28fGST3M4_iazwrKkPKqNS` |
| `ADMIN_USERNAME` | `zhao9969` |
| `MAX_USERS` | `30` |
| `MAX_DOC_SIZE_MB` | `100` |
| `MAX_TOTAL_SIZE_MB` | `500` |
| `DATA_DIR` | `/var/data` |

⚠️ **不要加** `SILICONFLOW_API_KEY`（用 local provider 不需要）

---

## 步骤 5：持久化磁盘（Disk）

1. 页面底部 **Add Disk**
2. **Name**: `data`
3. **Mount Path**: `/var/data`
4. **Size**: 1 GB（免费 plan 最大）

⚠️ Render 免费 plan 的磁盘是**临时的**：服务重启会清空，但不会丢（跟实例生命周期绑定）。HF Spaces 那种"容器重启丢数据"在 Render 上不存在。

但 Render Free 实例**空闲 15 分钟后会休眠**，下次请求会冷启动（~30s）。

---

## 步骤 6：触发部署

1. 拉到底，点 **Create Web Service**
2. Render 会从 Gitee clone 代码、build Docker 镜像（首次约 8-15 分钟）
3. 实时看 **Logs** 标签，看到 `Uvicorn running on http://0.0.0.0:7860` 表示成功

---

## 步骤 7：验证公网访问

部署完成后，公网 URL 是：**`https://rag-mcp-cloud.onrender.com`**

依次测：

1. `https://rag-mcp-cloud.onrender.com/health` → `{"status":"ok",...}`
2. `https://rag-mcp-cloud.onrender.com/docs` → Swagger 页面
3. `https://rag-mcp-cloud.onrender.com/upload` → 用户上传页

---

## 步骤 8：MCP 协议冒烟测试

在本地跑（替换 BASE）：

```python
import json, urllib.request

BASE = "https://rag-mcp-cloud.onrender.com"
API_KEY = "user_xxxxxxxxxxxxx"  # 在 /admin 后台创建用户后拿到

# 1. initialize
payload = json.dumps({"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"smoke","version":"1.0"}}}).encode()
req = urllib.request.Request(f"{BASE}/mcp/mcp", data=payload, headers={"Content-Type":"application/json","Accept":"application/json, text/event-stream"}, method="POST")
print(urllib.request.urlopen(req, timeout=60).read().decode())
```

期望返回 `serverInfo.name: "rag-mcp-cloud"`。

---

## 步骤 9：在魔搭 MCP 广场创建服务

1. 打开 https://modelscope.cn/mcp/servers/create
2. 切到 **自定义创建**
3. **服务类型**：StreamableHttp
4. **URL**：`https://rag-mcp-cloud.onrender.com/mcp/mcp`
5. **托管类型**：`仅本地可用`（BGE 模型 + 用户数据，不适合魔搭托管）
6. 平台自动 fetch 验证，通过后即可发布

---

## 常见问题

**Q: 冷启动慢？**
A: Render Free 15 分钟无请求会休眠。下次访问需 ~30s 启动（装 sentence-transformers + 加载 BGE 模型）。建议 24/7 在线（升级到 7 美元/月 Starter plan 解决）。

**Q: 512MB 内存够吗？**
A: BGE-small-zh-v1.5 占约 300MB 内存，chromadb 启动约 100MB，系统 100MB，刚好够。如果 OOM 就把 `EMBEDDING_BATCH_SIZE` 改成 `4`。

**Q: Gitee 私有仓库能拉吗？**
A: 不能，Render 公共仓库才拉得到。我们的 `rag-mcp-cloud` 是 public 的 ✅。

**Q: 构建失败（timeout）？**
A: 首次构建要装 torch (~900MB) + sentence-transformers。Gitee → Render 网络偶有抖动，重试就好。

**Q: 访问被 Render 拦截（"Service Unavailable"）？**
A: Render Free plan 有 750 小时/月额度，月初会重置。或者流量超限。
