from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path


def is_windows() -> bool:
    return sys.platform.startswith("win")


def user_home() -> Path:
    return Path.home()


def _existing(paths: list[Path]) -> list[Path]:
    seen: set[str] = set()
    out: list[Path] = []
    for path in paths:
        try:
            resolved = path.resolve()
        except Exception:
            resolved = path
        key = str(resolved).lower()
        if key in seen:
            continue
        if path.exists():
            seen.add(key)
            out.append(path)
    return out


def _onedrive_candidates(folder_name: str) -> list[Path]:
    candidates: list[Path] = []
    for env_name in ("OneDrive", "OneDriveConsumer", "OneDriveCommercial"):
        root = os.environ.get(env_name)
        if root:
            candidates.append(Path(root) / folder_name)
    return candidates


def user_documents_dirs() -> list[Path]:
    home = user_home()
    names = ["Documents", "Mes Documents", "Dokumente"]
    candidates = [home / name for name in names]
    candidates.extend(_onedrive_candidates("Documents"))
    return _existing(candidates)


def user_desktop_dirs() -> list[Path]:
    home = user_home()
    names = ["Desktop", "Bureau", "Schreibtisch"]
    candidates = [home / name for name in names]
    candidates.extend(_onedrive_candidates("Desktop"))
    return _existing(candidates)


def user_downloads_dirs() -> list[Path]:
    home = user_home()
    names = ["Downloads", "Téléchargements", "Telechargements"]
    candidates = [home / name for name in names]
    candidates.extend(_onedrive_candidates("Downloads"))
    return _existing(candidates)


def user_pictures_dirs() -> list[Path]:
    home = user_home()
    names = ["Pictures", "Images", "Bilder"]
    candidates = [home / name for name in names]
    candidates.extend(_onedrive_candidates("Pictures"))
    return _existing(candidates)


def default_watch_roots() -> list[Path]:
    roots: list[Path] = []
    for group in (
        user_documents_dirs(),
        user_desktop_dirs(),
        user_downloads_dirs(),
        user_pictures_dirs(),
    ):
        roots.extend(group)
    return _existing(roots)


def preferred_desktop() -> Path:
    desks = user_desktop_dirs()
    if desks:
        return desks[0]
    fallback = user_home() / "Desktop"
    fallback.mkdir(parents=True, exist_ok=True)
    return fallback


def open_path(path: str | Path) -> None:
    target = str(path)
    if is_windows():
        os.startfile(target)  # type: ignore[attr-defined]
        return
    if sys.platform == "darwin":
        subprocess.Popen(["open", target])
        return
    subprocess.Popen(["xdg-open", target])


def open_containing_folder(path: str | Path) -> None:
    folder = Path(path).parent
    if is_windows():
        subprocess.Popen(["explorer", str(folder)])
        return
    open_path(folder)


def process_is_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    if is_windows():
        try:
            import ctypes

            kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
            handle = kernel32.OpenProcess(0x1000, False, pid)
            if handle:
                kernel32.CloseHandle(handle)
                return True
            return False
        except Exception:
            return False
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False
