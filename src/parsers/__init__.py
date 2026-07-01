"""文件解析器。"""
from pathlib import Path

from .base import Parser
from .pdf_parser import PDFParser
from .docx_parser import DocxParser
from .excel_parser import ExcelParser
from .markdown_parser import MarkdownParser
from .text_parser import TextParser


# 扩展名 → Parser 实例
_PARSERS = {
    ".pdf": PDFParser(),
    ".docx": DocxParser(),
    ".xlsx": ExcelParser(),
    ".md": MarkdownParser(),
    ".txt": TextParser(),
}


def get_parser(suffix: str) -> Parser | None:
    return _PARSERS.get(suffix.lower())


def parse_file(path: str | Path) -> str:
    """便捷函数：解析文件返回文本。"""
    p = Path(path)
    parser = get_parser(p.suffix)
    if parser is None:
        raise ValueError(f"不支持的文件类型: {p.suffix}")
    return parser.parse(p)
