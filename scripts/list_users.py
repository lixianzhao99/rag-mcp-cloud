"""列出所有用户。"""
from __future__ import annotations
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.config import get_users_file  # noqa: E402
from src.users import UserStore  # noqa: E402


def main() -> int:
    store = UserStore(get_users_file())
    users = store.list()
    if not users:
        print("📭 暂无用户")
        return 0
    print(f"📋 共 {len(users)} 个用户：\n")
    print(f"{'user_id':<20} {'姓名':<10} {'API Key':<40} {'状态':<6} {'文档':<6} {'大小':<10}")
    print("-" * 100)
    for u in users:
        size = f"{u.total_size_bytes/1024/1024:.1f}MB"
        print(f"{u.user_id:<20} {u.name:<10} {u.api_key:<40} "
              f"{'✅' if u.enabled else '❌':<6} {u.doc_count:<6} {size:<10}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
