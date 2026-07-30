from __future__ import annotations

import json
from pathlib import Path

from docx import Document
from PIL import Image, ExifTags
from pypdf import PdfReader

TEXT_FILE_EXTENSIONS = {
    ".txt",
    ".md",
    ".csv",
    ".tsv",
    ".json",
    ".xml",
    ".yaml",
    ".yml",
    ".ini",
    ".log",
    ".py",
    ".js",
    ".ts",
    ".html",
    ".css",
}


def _read_text_file(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return ""


def _extract_pdf_text(path: Path) -> str:
    chunks: list[str] = []
    try:
        reader = PdfReader(str(path))
        for page in reader.pages:
            chunks.append(page.extract_text() or "")
    except Exception:
        return ""
    return "\n".join(chunks)


def _extract_docx_text(path: Path) -> str:
    try:
        doc = Document(str(path))
        return "\n".join(p.text for p in doc.paragraphs if p.text)
    except Exception:
        return ""


def _extract_image_metadata(path: Path) -> str:
    parts: list[str] = [path.stem.replace("_", " ").replace("-", " ")]
    try:
        with Image.open(path) as img:
            exif = img.getexif()
            if exif:
                exif_payload = {}
                for key, val in exif.items():
                    exif_name = ExifTags.TAGS.get(key, str(key))
                    if isinstance(val, bytes):
                        continue
                    exif_payload[exif_name] = str(val)
                if exif_payload:
                    parts.append(json.dumps(exif_payload, ensure_ascii=True))
    except Exception:
        pass
    return "\n".join(parts)


def extract_indexable_text(path: Path) -> str:
    ext = path.suffix.lower()
    if ext in TEXT_FILE_EXTENSIONS:
        return _read_text_file(path)
    if ext == ".pdf":
        return _extract_pdf_text(path)
    if ext == ".docx":
        return _extract_docx_text(path)
    if ext in {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp", ".tiff"}:
        return _extract_image_metadata(path)
    return path.stem

