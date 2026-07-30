from __future__ import annotations

import os
import sys
from pathlib import Path

from tridossier.config import AppConfig, default_config_path
from tridossier.paths import is_windows, preferred_desktop


def _require_windows() -> None:
    if not is_windows():
        raise RuntimeError("Les raccourcis Windows ne sont disponibles que sous Windows.")


def _startup_folder() -> Path:
    appdata = Path(os.environ["APPDATA"])
    return appdata / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"


def _desktop_folder() -> Path:
    return preferred_desktop()


def _local_bin_folder() -> Path:
    localappdata = Path(os.environ.get("LOCALAPPDATA", str(Path.home())))
    return localappdata / "TriDossier" / "bin"


def _resolve_python_binaries(project_root: Path) -> tuple[Path, Path]:
    if os.name == "nt":
        pythonw = project_root / ".venv" / "Scripts" / "pythonw.exe"
        python = project_root / ".venv" / "Scripts" / "python.exe"
    else:
        pythonw = project_root / ".venv" / "bin" / "python"
        python = pythonw
    return pythonw, python


def create_windows_launchers(project_root: Path, config_path: Path | None = None) -> dict[str, str]:
    _require_windows()
    cfg_path = config_path or default_config_path()
    cfg_path.parent.mkdir(parents=True, exist_ok=True)
    if not cfg_path.exists():
        AppConfig.default().save(cfg_path)

    pythonw, python = _resolve_python_binaries(project_root)

    startup_cmd = _startup_folder() / "TriDossierDaemon.cmd"
    search_cmd = _desktop_folder() / "TriDossier Recherche.cmd"

    startup_cmd.write_text(
        "@echo off\n"
        f"cd /d \"{project_root}\"\n"
        f"\"{pythonw}\" -m tridossier daemon --config \"{cfg_path}\"\n",
        encoding="utf-8",
    )
    search_cmd.write_text(
        "@echo off\n"
        f"cd /d \"{project_root}\"\n"
        f"\"{pythonw}\" -m tridossier search-ui --config \"{cfg_path}\"\n",
        encoding="utf-8",
    )

    reindex_cmd = _desktop_folder() / "TriDossier Reindex.cmd"
    reindex_cmd.write_text(
        "@echo off\n"
        f"cd /d \"{project_root}\"\n"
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
    # Echappe les guillemets pour VBS.
    safe_target = target.replace('"', '""')
    safe_args = args.replace('"', '""')
    safe_cwd = str(working_dir).replace('"', '""')
    content = (
        'Set shell = CreateObject("WScript.Shell")\n'
        f'shell.CurrentDirectory = "{safe_cwd}"\n'
        f'shell.Run Chr(34) & "{safe_target}" & Chr(34) & " {safe_args}", 0, False\n'
    )
    vbs_path.write_text(content, encoding="utf-8")


def install_clean_windows(
    project_root: Path,
    config_path: Path | None = None,
) -> dict[str, str]:
    _require_windows()
    cfg_path = config_path or default_config_path()
    cfg_path.parent.mkdir(parents=True, exist_ok=True)
    if not cfg_path.exists():
        AppConfig.default().save(cfg_path)

    pythonw, python = _resolve_python_binaries(project_root)
    if not pythonw.exists() or not python.exists():
        raise FileNotFoundError(
            "Python de l'environnement virtuel introuvable. "
            "Cree d'abord .venv puis installe le projet (pip install -e .)."
        )

    bin_dir = _local_bin_folder()
    bin_dir.mkdir(parents=True, exist_ok=True)

    daemon_vbs = bin_dir / "tridossier-daemon.vbs"
    search_vbs = bin_dir / "tridossier-search.vbs"
    reindex_cmd = bin_dir / "tridossier-reindex.cmd"
    stop_cmd = bin_dir / "tridossier-stop.cmd"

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
        f"cd /d \"{project_root}\"\n"
        f"\"{python}\" -m tridossier reindex --config \"{cfg_path}\"\n"
        "pause\n",
        encoding="utf-8",
    )
    stop_cmd.write_text(
        "@echo off\n"
        f"cd /d \"{project_root}\"\n"
        f"\"{python}\" -m tridossier stop\n"
        "pause\n",
        encoding="utf-8",
    )

    startup_launcher = _startup_folder() / "TriDossier.vbs"
    desktop_search_launcher = _desktop_folder() / "TriDossier Recherche.vbs"
    desktop_reindex_launcher = _desktop_folder() / "TriDossier Reindex.cmd"
    desktop_stop_launcher = _desktop_folder() / "TriDossier Pause.cmd"

    startup_launcher.write_text(daemon_vbs.read_text(encoding="utf-8"), encoding="utf-8")
    desktop_search_launcher.write_text(search_vbs.read_text(encoding="utf-8"), encoding="utf-8")
    desktop_reindex_launcher.write_text(reindex_cmd.read_text(encoding="utf-8"), encoding="utf-8")
    desktop_stop_launcher.write_text(stop_cmd.read_text(encoding="utf-8"), encoding="utf-8")

    return {
        "config_path": str(cfg_path),
        "startup_launcher": str(startup_launcher),
        "desktop_search_launcher": str(desktop_search_launcher),
        "desktop_reindex_launcher": str(desktop_reindex_launcher),
        "desktop_stop_launcher": str(desktop_stop_launcher),
        "bin_dir": str(bin_dir),
        "python": str(sys.version),
    }
