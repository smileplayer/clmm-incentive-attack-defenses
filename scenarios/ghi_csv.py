"""Đọc và nối tiếp CSV bị ngắt giữa chừng: dòng cuối chưa có ký tự xuống dòng là dòng ghi dở, coi như chưa chạy."""
from __future__ import annotations

from pathlib import Path


def _du(b: bytes) -> int:
    return len(b) if b.endswith(b"\n") else b.rfind(b"\n") + 1


def doc_dong_du(f: Path) -> str:
    """Nội dung file bỏ dòng ghi dở ở cuối; file chưa có thì rỗng. Không sửa file (có thể tiến trình khác đang ghi)."""
    if not f.exists():
        return ""
    b = f.read_bytes()
    return b[:_du(b)].decode("utf-8")


def cat_dong_cut(f: Path) -> None:
    """Cắt dòng ghi dở ở cuối file mà chính tiến trình này sắp nối tiếp."""
    if not f.exists():
        return
    b = f.read_bytes()
    n = _du(b)
    if n < len(b):
        with f.open("r+b") as fh:
            fh.truncate(n)
