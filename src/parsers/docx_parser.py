"""Word .docx 解析（python-docx）。"""
from pathlib import Path

from .base import Parser


class DocxParser(Parser):
    def parse(self, path: Path) -> str:
        from docx import Document
        doc = Document(str(path))
        parts = []
        for para in doc.paragraphs:
            if para.text.strip():
                parts.append(para.text)
        # 表格
        for table in doc.tables:
            for row in table.rows:
                cells = [c.text.strip() for c in row.cells]
                parts.append(" | ".join(cells))
        return "\n\n".join(parts)
