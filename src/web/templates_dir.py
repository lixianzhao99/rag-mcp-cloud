"""模板和静态文件路径常量。"""
from pathlib import Path

_THIS_DIR = Path(__file__).resolve().parent
TEMPLATES_DIR = _THIS_DIR / "templates"
STATIC_DIR = _THIS_DIR / "static"
