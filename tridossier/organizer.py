from __future__ import annotations

import shutil
from datetime import datetime
from pathlib import Path

from tridossier.file_types import categorize_extension


def _safe_destination_path(destination: Path) -> Path:
    if not destination.exists():
        return destination

    stem = destination.stem
    suffix = destination.suffix
    parent = destination.parent
    i = 1
    while True:
        candidate = parent / f"{stem} ({i}){suffix}"
        if not candidate.exists():
            return candidate
        i += 1


def organize_folder(source: Path, target: Path, move: bool = True) -> dict[str, int]:
    source = source.resolve()
    target = target.resolve()
    target.mkdir(parents=True, exist_ok=True)

    stats = {"processed": 0, "moved": 0, "copied": 0, "skipped": 0}

    for file_path in source.rglob("*"):
        if not file_path.is_file():
            continue

        # Ne jamais deplacer le contenu deja dans target.
        if target in file_path.parents:
            stats["skipped"] += 1
            continue

        stats["processed"] += 1
        category = categorize_extension(file_path)
        mtime = datetime.fromtimestamp(file_path.stat().st_mtime)
        destination_dir = target / category / f"{mtime.year}" / f"{mtime.month:02d}"
        destination_dir.mkdir(parents=True, exist_ok=True)
        destination = _safe_destination_path(destination_dir / file_path.name)

        if move:
            shutil.move(str(file_path), str(destination))
            stats["moved"] += 1
        else:
            shutil.copy2(str(file_path), str(destination))
            stats["copied"] += 1

    return stats

