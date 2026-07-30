from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path

from tridossier.paths import default_watch_roots, is_windows


def default_app_dir() -> Path:
    if is_windows():
        appdata = os.environ.get("APPDATA")
        if appdata:
            return Path(appdata) / "TriDossier"
    xdg = os.environ.get("XDG_CONFIG_HOME")
    if xdg:
        return Path(xdg) / "tridossier"
    return Path.home() / ".tridossier"


# Compatibilite avec les imports existants.
_default_app_dir = default_app_dir


def default_db_path() -> Path:
    return default_app_dir() / "tridossier.db"


def default_config_path() -> Path:
    return default_app_dir() / "config.json"


@dataclass
class AppConfig:
    watch_roots: list[str]
    db_path: str
    ai_enabled: bool
    ai_endpoint: str
    ai_text_model: str
    ai_vision_model: str

    @classmethod
    def default(cls) -> "AppConfig":
        watch_roots = [str(p) for p in default_watch_roots()]
        return cls(
            watch_roots=watch_roots,
            db_path=str(default_db_path()),
            ai_enabled=False,
            ai_endpoint="http://127.0.0.1:11434",
            ai_text_model="qwen2.5:3b-instruct",
            ai_vision_model="moondream",
        )

    @classmethod
    def load(cls, path: Path | None = None) -> "AppConfig":
        cfg_path = path or default_config_path()
        if not cfg_path.exists():
            cfg = cls.default()
            cfg.save(cfg_path)
            return cfg

        data = json.loads(cfg_path.read_text(encoding="utf-8"))
        return cls(
            watch_roots=data.get("watch_roots", []),
            db_path=data.get("db_path", str(default_db_path())),
            ai_enabled=bool(data.get("ai_enabled", False)),
            ai_endpoint=data.get("ai_endpoint", "http://127.0.0.1:11434"),
            ai_text_model=data.get("ai_text_model", "qwen2.5:3b-instruct"),
            ai_vision_model=data.get("ai_vision_model", "moondream"),
        )

    def save(self, path: Path | None = None) -> None:
        cfg_path = path or default_config_path()
        cfg_path.parent.mkdir(parents=True, exist_ok=True)
        cfg_path.write_text(
            json.dumps(
                {
                    "watch_roots": self.watch_roots,
                    "db_path": self.db_path,
                    "ai_enabled": self.ai_enabled,
                    "ai_endpoint": self.ai_endpoint,
                    "ai_text_model": self.ai_text_model,
                    "ai_vision_model": self.ai_vision_model,
                },
                indent=2,
            ),
            encoding="utf-8",
        )
