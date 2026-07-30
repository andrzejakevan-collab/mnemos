from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import requests

from tridossier.config import AppConfig, default_config_path


def _db_stats(db_path: Path) -> dict:
    if not db_path.exists():
        return {"exists": False, "count": 0, "with_ai": 0}
    conn = sqlite3.connect(str(db_path))
    try:
        count = conn.execute("SELECT COUNT(*) FROM documents").fetchone()[0]
        with_ai = conn.execute(
            "SELECT COUNT(*) FROM documents WHERE TRIM(ai_summary) != ''"
        ).fetchone()[0]
        return {"exists": True, "count": count, "with_ai": with_ai}
    except Exception as exc:
        return {"exists": True, "count": 0, "with_ai": 0, "error": str(exc)}
    finally:
        conn.close()


def _ollama_ok(endpoint: str) -> bool:
    try:
        response = requests.get(f"{endpoint.rstrip('/')}/api/tags", timeout=2)
        return response.ok
    except Exception:
        return False


def collect_status(config_path: Path | None = None) -> dict:
    cfg_path = config_path or default_config_path()
    cfg = AppConfig.load(cfg_path)
    roots = []
    for root in cfg.watch_roots:
        path = Path(root)
        roots.append({"path": root, "exists": path.exists()})

    return {
        "config_path": str(cfg_path),
        "db_path": cfg.db_path,
        "ai_enabled": cfg.ai_enabled,
        "ai_endpoint": cfg.ai_endpoint,
        "ollama_reachable": _ollama_ok(cfg.ai_endpoint),
        "watch_roots": roots,
        "database": _db_stats(Path(cfg.db_path)),
    }


def print_status(config_path: Path | None = None) -> None:
    data = collect_status(config_path)
    print("=== TriDossier status ===")
    print(f"Config     : {data['config_path']}")
    print(f"Base       : {data['db_path']}")
    print(f"IA active  : {data['ai_enabled']}")
    print(f"Ollama     : {'OK' if data['ollama_reachable'] else 'INACCESSIBLE'}")
    print("Dossiers :")
    for root in data["watch_roots"]:
        mark = "OK" if root["exists"] else "MANQUANT"
        print(f"  - [{mark}] {root['path']}")
    db = data["database"]
    if not db.get("exists"):
        print("Index      : vide (pas encore indexe)")
    elif db.get("error"):
        print(f"Index      : erreur ({db['error']})")
    else:
        print(f"Index      : {db['count']} fichiers ({db['with_ai']} avec resume IA)")
    print()
    print(json.dumps(data, ensure_ascii=False, indent=2))
