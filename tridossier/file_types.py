from __future__ import annotations

from pathlib import Path


DOCUMENT_EXTENSIONS = {
    ".txt",
    ".md",
    ".rtf",
    ".pdf",
    ".doc",
    ".docx",
    ".odt",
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

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp", ".tiff"}
VIDEO_EXTENSIONS = {".mp4", ".mkv", ".avi", ".mov", ".webm"}
AUDIO_EXTENSIONS = {".mp3", ".wav", ".flac", ".aac", ".ogg", ".m4a"}
ARCHIVE_EXTENSIONS = {".zip", ".rar", ".7z", ".tar", ".gz", ".bz2", ".xz"}

SKIP_DIR_NAMES = {
    ".git",
    ".hg",
    ".svn",
    ".venv",
    "venv",
    "node_modules",
    "__pycache__",
    ".cache",
    ".pytest_cache",
    ".mypy_cache",
    ".idea",
    ".vs",
    ".vscode",
    "appdata",
    "dist",
    "build",
}

SKIP_FILE_SUFFIXES = {
    ".tmp",
    ".temp",
    ".part",
    ".crdownload",
    ".lnk",
    ".exe",
    ".dll",
    ".sys",
    ".msi",
}


def categorize_extension(path: Path) -> str:
    ext = path.suffix.lower()
    if ext in DOCUMENT_EXTENSIONS:
        return "documents"
    if ext in IMAGE_EXTENSIONS:
        return "images"
    if ext in VIDEO_EXTENSIONS:
        return "videos"
    if ext in AUDIO_EXTENSIONS:
        return "audio"
    if ext in ARCHIVE_EXTENSIONS:
        return "archives"
    return "other"


def should_skip_path(path: Path) -> bool:
    if any(part.lower() in SKIP_DIR_NAMES for part in path.parts):
        return True
    if path.suffix.lower() in SKIP_FILE_SUFFIXES:
        return True
    if path.name.startswith("~$"):
        return True
    return False
