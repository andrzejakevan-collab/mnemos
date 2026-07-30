from __future__ import annotations

import os
from pathlib import Path

from tridossier.config import AppConfig, default_config_path


def _startup_folder() -> Path:
    appdata = Path(os.environ["APPDATA"])
    return appdata / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"


def _desktop_folder() -> Path:
    return Path.home() / "Desktop"


def _local_bin_folder() -> Path:
    localappdata = Path(os.environ.get("LOCALAPPDATA", str(Path.home())))
    return localappdata / "TriDossier" / "bin"


def create_windows_launchers(project_root: Path, config_path: Path | None = None) -> dict[str, str]:
    cfg_path = config_path or default_config_path()
    cfg_path.parent.mkdir(parents=True, exist_ok=True)
    if not cfg_path.exists():
        AppConfig.default().save(cfg_path)

    pythonw = project_root / ".venv" / "Scripts" / "pythonw.exe"
    python = project_root / ".venv" / "Scripts" / "python.exe"

    startup_cmd = _startup_folder() / "TriDossierDaemon.cmd"
    search_cmd = _desktop_folder() / "TriDossier Recherche.cmd"

    startup_cmd.write_text(
        "@echo off\n"
        f"\"{pythonw}\" -m tridossier daemon --config \"{cfg_path}\"\n",
        encoding="utf-8",
    )
    search_cmd.write_text(
        "@echo off\n"
        f"\"{pythonw}\" -m tridossier search-ui --config \"{cfg_path}\"\n",
        encoding="utf-8",
    )

    # Outil manuel pour lancer un scan complet quand voulu.
    reindex_cmd = _desktop_folder() / "TriDossier Reindex.cmd"
    reindex_cmd.write_text(
        "@echo off\n"
        f"\"{python}\" -m tridossier reindex --config \"{cfg_path}\"\n"
        "pause\n",
        encoding="utf-8",
    )

    return {
        "startup_cmd": str(startup_cmd),
        "search_cmd": str(search_cmd),
        "reindex_cmd": str(reindex_cmd),
        "config_path": str(cfg_path),
    }


def _write_vbs_launcher(vbs_path: Path, target: str, args: str, working_dir: Path) -> None:
    content = (
        'Set shell = CreateObject("WScript.Shell")\n'
        f'shell.CurrentDirectory = "{str(working_dir)}"\n'
        f'shell.Run Chr(34) & "{target}" & Chr(34) & " {args}", 0, False\n'
    )
    vbs_path.write_text(content, encoding="utf-8")


def install_clean_windows(
    project_root: Path,
    config_path: Path | None = None,
) -> dict[str, str]:
    cfg_path = config_path or default_config_path()
    cfg_path.parent.mkdir(parents=True, exist_ok=True)
    if not cfg_path.exists():
        AppConfig.default().save(cfg_path)

    pythonw = project_root / ".venv" / "Scripts" / "pythonw.exe"
    python = project_root / ".venv" / "Scripts" / "python.exe"
    if not pythonw.exists() or not python.exists():
        raise FileNotFoundError(
            "Python de l'environnement virtuel introuvable. Cree d'abord .venv puis installe requirements."
        )

    bin_dir = _local_bin_folder()
    bin_dir.mkdir(parents=True, exist_ok=True)

    daemon_vbs = bin_dir / "tridossier-daemon.vbs"
    search_vbs = bin_dir / "tridossier-search.vbs"
    reindex_cmd = bin_dir / "tridossier-reindex.cmd"

    _write_vbs_launcher(
        vbs_path=daemon_vbs,
        target=str(pythonw),
        args=f'-m tridossier daemon --config "{cfg_path}"',
        working_dir=project_root,
    )
    _write_vbs_launcher(
        vbs_path=search_vbs,
        target=str(pythonw),
        args=f'-m tridossier search-ui --config "{cfg_path}"',
        working_dir=project_root,
    )
    reindex_cmd.write_text(
        "@echo off\n"
        f"\"{python}\" -m tridossier reindex --config \"{cfg_path}\"\n"
        "pause\n",
        encoding="utf-8",
    )

    startup_launcher = _startup_folder() / "TriDossier.vbs"
    desktop_search_launcher = _desktop_folder() / "TriDossier Recherche.vbs"
    desktop_reindex_launcher = _desktop_folder() / "TriDossier Reindex.cmd"

    startup_launcher.write_text(daemon_vbs.read_text(encoding="utf-8"), encoding="utf-8")
    desktop_search_launcher.write_text(search_vbs.read_text(encoding="utf-8"), encoding="utf-8")
    desktop_reindex_launcher.write_text(reindex_cmd.read_text(encoding="utf-8"), encoding="utf-8")

    return {
        "config_path": str(cfg_path),
        "startup_launcher": str(startup_launcher),
        "desktop_search_launcher": str(desktop_search_launcher),
        "desktop_reindex_launcher": str(desktop_reindex_launcher),
        "bin_dir": str(bin_dir),
    }

