# 阶段 1：基础镜像
FROM python:3.11-slim

# 系统依赖（构建 chromadb / pypdf 需要）
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc g++ \
    && rm -rf /var/lib/apt/lists/*

# 工作目录
WORKDIR /app

# 依赖
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 代码
COPY . .

# 数据目录
RUN mkdir -p /app/data/users

# 环境变量
ENV PYTHONUNBUFFERED=1 \
    PORT=7860

EXPOSE 7860

# 启动
CMD ["python", "-m", "src.main"]
