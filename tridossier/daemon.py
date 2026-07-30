from __future__ import annotations

import atexit
import os
import threading
import time
from pathlib import Path

from watchdog.events import FileSystemEvent, FileSystemEventHandler
from watchdog.observers import Observer

from tridossier.config import AppConfig, _default_app_dir
from tridossier.file_types import should_skip_path
from tridossier.indexer import index_folder, index_single_file
from tridossier.logging_utils import setup_logger


class _AutoIndexHandler(FileSystemEventHandler):
    def __init__(self, config: AppConfig, debounce_seconds: float = 1.5) -> None:
        self.config = config
        self.debounce_seconds = debounce_seconds
        self._timers: dict[str, threading.Timer] = {}
        self._lock = threading.Lock()
        self.logger = setup_logger("tridossier.daemon")

    def on_created(self, event: FileSystemEvent) -> None:
        self._schedule(event)

    def on_modified(self, event: FileSystemEvent) -> None:
        self._schedule(event)

    def on_moved(self, event: FileSystemEvent) -> None:
        self._schedule(event)

    def on_deleted(self, event: FileSystemEvent) -> None:
        self._schedule(event)

    def _schedule(self, event: FileSystemEvent) -> None:
        if event.is_directory:
            return
        raw_path = getattr(event, "dest_path", None) or event.src_path
        path = Path(str(raw_path))
        if should_skip_path(path):
            return
        key = str(path).lower()

        with self._lock:
            old_timer = self._timers.get(key)
            if old_timer is not None:
                old_timer.cancel()

            timer = threading.Timer(self.debounce_seconds, self._index_one, args=(path, key))
            self._timers[key] = timer
            timer.daemon = True
            timer.start()

    def _index_one(self, path: Path, key: str) -> None:
        try:
            index_single_file(
                file_path=path,
                db_path=Path(self.config.db_path),
                ai_enabled=self.config.ai_enabled,
                ai_endpoint=self.config.ai_endpoint,
                ai_text_model=self.config.ai_text_model,
                ai_vision_model=self.config.ai_vision_model,
            )
            self.logger.info("Indexe: %s", path)
        except Exception as exc:
            self.logger.warning("Echec indexation %s: %s", path, exc)
        finally:
            with self._lock:
                self._timers.pop(key, None)


def _pid_file() -> Path:
    return _default_app_dir() / "daemon.pid"


def _acquire_single_instance() -> bool:
    pid_path = _pid_file()
    pid_path.parent.mkdir(parents=True, exist_ok=True)
    lock_path = pid_path.with_suffix(".lock")

    # Verrou fichier exclusif pour eviter les doubles demarrages.
    try:
        fd = os.open(str(lock_path), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        os.write(fd, str(os.getpid()).encode("ascii"))
        os.close(fd)
    except FileExistsError:
        try:
            old_pid = int(lock_path.read_text(encoding="utf-8").strip())
            import ctypes

            kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
            handle = kernel32.OpenProcess(0x1000, False, old_pid)
            if handle:
                kernel32.CloseHandle(handle)
                return False
            lock_path.unlink(missing_ok=True)
            fd = os.open(str(lock_path), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, str(os.getpid()).encode("ascii"))
            os.close(fd)
        except Exception:
            return False

    pid_path.write_text(str(os.getpid()), encoding="utf-8")

    def _cleanup() -> None:
        try:
            if pid_path.exists() and pid_path.read_text(encoding="utf-8").strip() == str(os.getpid()):
                pid_path.unlink(missing_ok=True)
            if lock_path.exists() and lock_path.read_text(encoding="utf-8").strip() == str(os.getpid()):
                lock_path.unlink(missing_ok=True)
        except Exception:
            pass

    atexit.register(_cleanup)
    return True


def run_daemon(config: AppConfig, do_initial_scan: bool = False) -> None:
    log_path = _default_app_dir() / "daemon.log"
    logger = setup_logger("tridossier.daemon", log_path=log_path)

    if not _acquire_single_instance():
        logger.warning("Daemon deja en cours. Sortie.")
        return

    db_path = Path(config.db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    logger.info("Daemon demarre. Roots=%s AI=%s", config.watch_roots, config.ai_enabled)

    if do_initial_scan:
        for root in config.watch_roots:
            root_path = Path(root)
            if root_path.exists():
                logger.info("Scan initial: %s", root_path)
                stats = index_folder(
                    root=root_path,
                    db_path=db_path,
                    ai_enabled=config.ai_enabled,
                    ai_endpoint=config.ai_endpoint,
                    ai_text_model=config.ai_text_model,
                    ai_vision_model=config.ai_vision_model,
                )
                logger.info("Scan termine %s: %s", root_path, stats)

    observer = Observer()
    handler = _AutoIndexHandler(config=config)
    watched = 0
    for root in config.watch_roots:
        root_path = Path(root)
        if root_path.exists():
            observer.schedule(handler, str(root_path), recursive=True)
            watched += 1
            logger.info("Surveillance active: %s", root_path)

    if watched == 0:
        logger.error("Aucun dossier a surveiller.")
        return

    observer.start()
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        logger.info("Arret demande.")
    finally:
        observer.stop()
        observer.join()
        logger.info("Daemon arrete.")
