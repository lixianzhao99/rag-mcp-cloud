"""添加用户（命令行）。"""
from __future__ import annotations
import argparse
import sys
from datetime import datetime
from pathlib import Path

# 让脚本能 import src.*
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.auth import generate_api_key  # noqa: E402
from src.config import get_users_file  # noqa: E402
from src.users import User, UserStore  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="添加 RAG MCP Cloud 用户")
    parser.add_argument("user_id", help="用户 ID（小写字母数字）")
    parser.add_argument("name", help="姓名")
    args = parser.parse_args()

    store = UserStore(get_users_file())
    if store.get(args.user_id):
        print(f"❌ user_id 已存在: {args.user_id}")
        return 1
    api_key = generate_api_key()
    user = User(
        user_id=args.user_id,
        name=args.name,
        api_key=api_key,
        created_at=datetime.now().isoformat(),
    )
    store.add(user)
    print(f"✅ 用户已创建")
    print(f"   user_id:  {user.user_id}")
    print(f"   姓名:     {user.name}")
    print(f"   API Key:  {api_key}")
    print(f"\n把这个 API Key 给用户，他们用：")
    print(f"   Authorization: Bearer {api_key}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
