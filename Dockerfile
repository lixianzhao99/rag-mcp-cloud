# ============================================================
#  RAG MCP Cloud  ·  镜像构建
#  兼容：
#   - 本地 docker run
#   - 魔搭创空间（Docker runtime）
#   - HF Spaces / Render / Fly.io（只需挂 DATA_DIR 卷）
# ============================================================

# ---- 阶段 1：构建依赖（减小最终镜像体积） --------------------
FROM python:3.11-slim AS builder

# 国内/魔搭构建时常因网络问题需要换源，留个空 RUN 方便覆盖
RUN apt-get update && apt-get install -y --no-install-recommends \
        gcc g++ \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /build

# 单独装依赖，便于 Docker 缓存
COPY requirements.txt .
RUN pip install --no-cache-dir \
        -i https://pypi.tuna.tsinghua.edu.cn/simple \
        -r requirements.txt


# ---- 阶段 2：运行时（轻量） -------------------------------
FROM python:3.11-slim

# 运行时需要：curl（健康检查）+ tini（PID 1 信号处理）
RUN apt-get update && apt-get install -y --no-install-recommends \
        curl tini \
    && rm -rf /var/lib/apt/lists/*

# 非 root 用户（魔搭/HF 推荐）
RUN useradd -m -u 1000 appuser

WORKDIR /app

# 从构建阶段复制 site-packages
COPY --from=builder /usr/local/lib/python3.11/site-packages /usr/local/lib/python3.11/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin

# 复制代码
COPY --chown=appuser:appuser . .

# 数据目录（默认 /app/data，可被 DATA_DIR 覆盖）
# 魔搭 / HF Spaces 会挂载持久化卷到 /data，需在创空间里配
RUN mkdir -p /app/data/users && chown -R appuser:appuser /app

# 切换非 root
USER appuser

# 环境变量默认值（覆盖请在创空间里改）
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PORT=7860 \
    DATA_DIR=/app/data \
    CONFIG_PATH=/app/config.yaml

EXPOSE 7860

# 健康检查（魔搭探针用得到）
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD curl -fsS http://127.0.0.1:7860/health || exit 1

# tini 收信号
ENTRYPOINT ["/usr/bin/tini", "--"]

# 启动
CMD ["python", "-m", "src.main"]
