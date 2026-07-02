"""为管理员后台登录生成 bcrypt 密码哈希。

用法：
    D:\\RagMCPServer\\.venv\\Scripts\\python.exe scripts\\gen_password.py
    D:\\RagMCPServer\\.venv\\Scripts\\python.exe scripts\\gen_password.py MyPass123

输出：
    bcrypt hash，可以粘到 config.yaml -> admin.password_hash

依赖：bcrypt（已在 D:\\RagMCPServer\\.venv）
"""
from __future__ import annotations
import sys
import secrets
import hashlib

try:
    import bcrypt
except ImportError:
    print("ERROR: bcrypt 未安装。在 D:\\RagMCPServer\\.venv 下 pip install bcrypt")
    sys.exit(1)


def hash_password(plain: str) -> str:
    salt = bcrypt.gensalt(rounds=12)
    return bcrypt.hashpw(plain.encode("utf-8"), salt).decode("utf-8")


def verify(plain: str, hashed: str) -> bool:
    return bcrypt.checkpw(plain.encode("utf-8"), hashed.encode("utf-8"))


if __name__ == "__main__":
    if len(sys.argv) > 1:
        password = sys.argv[1]
    else:
        # 交互：随机生成强密码 + 打印哈希
        password = secrets.token_urlsafe(16)
        print(f"🔑 随机生成密码: {password}\n")

    hashed = hash_password(password)
    print(f"bcrypt hash: {hashed}")
    print(f"\n→ 复制到 config.yaml:\n  admin:\n    password_hash: \"{hashed}\"")
    print(f"\n→ 验证 OK: {verify(password, hashed)}")
