"""Excel .xlsx 解析（openpyxl）。"""
from pathlib import Path

from .base import Parser


class ExcelParser(Parser):
    def parse(self, path: Path) -> str:
        from openpyxl import load_workbook
        wb = load_workbook(str(path), data_only=True, read_only=True)
        parts = []
        for ws in wb.worksheets:
            parts.append(f"# Sheet: {ws.title}")
            for row in ws.iter_rows(values_only=True):
                cells = [str(c) if c is not None else "" for c in row]
                line = " | ".join(cells).strip()
                if line:
                    parts.append(line)
        wb.close()
        return "\n\n".join(parts)
