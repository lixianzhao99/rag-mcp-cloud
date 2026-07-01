"""初始化 config.yaml（基于 config.example.yaml）。"""
from __future__ import annotations
import secrets
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXAMPLE = ROOT / "config.example.yaml"
TARGET = ROOT / "config.yaml"


def main() -> int:
    if TARGET.exists():
        print(f"⚠️  {TARGET} 已存在，不覆盖")
        return 1
    if not EXAMPLE.exists():
        print(f"❌ 找不到 {EXAMPLE}")
        return 1
    content = EXAMPLE.read_text(encoding="utf-8")
    # 自动生成 admin.jwt_secret
    jwt_secret = secrets.token_urlsafe(48)
    content = content.replace(
        'jwt_secret: ""',
        f'jwt_secret: "{jwt_secret}"',
    )
    TARGET.write_text(content, encoding="utf-8")
    print(f"✅ 已创建 {TARGET}")
    print(f"   自动生成 admin.jwt_secret: {jwt_secret}")
    print(f"\n下一步：")
    print(f"   1. 编辑 {TARGET}，填入 SiliconFlow API Key")
    print(f"   2. 运行: python scripts/add_user.py <user_id> <name>")
    return 0


if __name__ == "__main__":
    sys.exit(main())
