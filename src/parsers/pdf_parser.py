"""PDF 解析（pypdf）。"""
from pathlib import Path

from .base import Parser


class PDFParser(Parser):
    def parse(self, path: Path) -> str:
        from pypdf import PdfReader
        reader = PdfReader(str(path))
        texts = []
        for page in reader.pages:
            try:
                t = page.extract_text() or ""
            except Exception:
                t = ""
            if t.strip():
                texts.append(t)
        return "\n\n".join(texts)
