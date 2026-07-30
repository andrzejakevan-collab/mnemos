from __future__ import annotations

import os
import signal
from pathlib import Path

from tridossier.config import default_app_dir
from tridossier.paths import is_windows, process_is_alive


def daemon_pid_path() -> Path:
    return default_app_dir() / "daemon.pid"


def daemon_lock_path() -> Path:
    return default_app_dir() / "daemon.lock"


def read_daemon_pid() -> int | None:
    pid_path = daemon_pid_path()
    if not pid_path.exists():
        return None
    try:
        return int(pid_path.read_text(encoding="utf-8").strip())
    except Exception:
        return None


def stop_daemon() -> dict[str, str | int | bool]:
    """Stoppe le daemon TriDossier s'il tourne."""
    pid = read_daemon_pid()
    stopped = False
    message = "Aucun daemon actif."

    if pid is not None and process_is_alive(pid):
        try:
            if is_windows():
                # CTRL_BREAK n'est pas fiable pour pythonw; terminate suffit.
                os.kill(pid, signal.SIGTERM)
            else:
                os.kill(pid, signal.SIGTERM)
            stopped = True
            message = f"Signal d'arret envoye au daemon (PID {pid})."
        except Exception as exc:
            message = f"Impossible d'arreter le PID {pid}: {exc}"
    elif pid is not None:
        message = f"PID {pid} inactif. Nettoyage des fichiers de verrou."

    for path in (daemon_pid_path(), daemon_lock_path()):
        try:
            path.unlink(missing_ok=True)
        except Exception:
            pass

    return {"stopped": stopped, "pid": pid or 0, "message": message}
