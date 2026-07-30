from __future__ import annotations

import hashlib
import sqlite3
from pathlib import Path

from tridossier.extractors import extract_indexable_text
from tridossier.file_types import categorize_extension, should_skip_path
from tridossier.local_ai import LocalAISummarizer

MAX_HASH_BYTES = 50 * 1024 * 1024


def _sha1_for_file(path: Path, size: int) -> str:
    if size > MAX_HASH_BYTES:
        return f"size:{size}"
    sha1 = hashlib.sha1()
    try:
        with path.open("rb") as f:
            while True:
                chunk = f.read(1024 * 1024)
                if not chunk:
                    break
                sha1.update(chunk)
    except Exception:
        return f"size:{size}"
    return sha1.hexdigest()


def init_db(conn: sqlite3.Connection) -> None:
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=NORMAL")
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS documents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            path TEXT UNIQUE NOT NULL,
            filename TEXT NOT NULL,
            category TEXT NOT NULL,
            mtime REAL NOT NULL,
            size INTEGER NOT NULL,
            filehash TEXT NOT NULL,
            content TEXT NOT NULL DEFAULT '',
            ai_summary TEXT NOT NULL DEFAULT ''
        )
        """
    )
    columns = {row[1] for row in conn.execute("PRAGMA table_info(documents)").fetchall()}
    if "ai_summary" not in columns:
        conn.execute("ALTER TABLE documents ADD COLUMN ai_summary TEXT NOT NULL DEFAULT ''")

    # FTS autonome (sans content=) pour eviter les corruptions de sync externe.
    conn.execute(
        """
        CREATE VIRTUAL TABLE IF NOT EXISTS documents_fts USING fts5(
            filename, path, category, content, ai_summary
        )
        """
    )
    conn.commit()


def reset_database(db_path: Path) -> None:
    db_path = db_path.resolve()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    for suffix in ("", "-wal", "-shm"):
        candidate = Path(str(db_path) + suffix) if suffix else db_path
        if candidate.exists():
            candidate.unlink()


def _upsert_document(conn: sqlite3.Connection, payload: dict) -> None:
    conn.execute(
        """
        INSERT INTO documents(path, filename, category, mtime, size, filehash, content, ai_summary)
        VALUES(:path, :filename, :category, :mtime, :size, :filehash, :content, :ai_summary)
        ON CONFLICT(path) DO UPDATE SET
            filename = excluded.filename,
            category = excluded.category,
            mtime = excluded.mtime,
            size = excluded.size,
            filehash = excluded.filehash,
            content = excluded.content,
            ai_summary = excluded.ai_summary
        """,
        payload,
    )
    row = conn.execute("SELECT id FROM documents WHERE path = ?", (payload["path"],)).fetchone()
    if not row:
        return
    rowid = row[0]
    conn.execute("DELETE FROM documents_fts WHERE rowid = ?", (rowid,))
    conn.execute(
        """
        INSERT INTO documents_fts(rowid, filename, path, category, content, ai_summary)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            rowid,
            payload["filename"],
            payload["path"],
            payload["category"],
            payload["content"],
            payload["ai_summary"],
        ),
    )


def _build_ai_summary(
    file_path: Path,
    category: str,
    content: str,
    ai: LocalAISummarizer | None,
) -> str:
    if ai is None:
        return ""
    try:
        if category == "images":
            return ai.describe_image(file_path)
        if category in {"documents", "other"}:
            base = content.strip() or f"Document nomme {file_path.name} (peu ou pas de texte extractible)."
            return ai.summarize_text(file_path.name, base)
        return ""
    except Exception:
        return ""


def _build_payload(file_path: Path, ai: LocalAISummarizer | None) -> dict:
    stat = file_path.stat()
    category = categorize_extension(file_path)
    content = extract_indexable_text(file_path)[:200_000]
    ai_summary = _build_ai_summary(file_path=file_path, category=category, content=content, ai=ai)
    return {
        "path": str(file_path),
        "filename": file_path.name,
        "category": category,
        "mtime": stat.st_mtime,
        "size": stat.st_size,
        "filehash": _sha1_for_file(file_path, stat.st_size),
        "content": content,
        "ai_summary": ai_summary[:3000],
    }


def _remove_document(conn: sqlite3.Connection, path: Path) -> None:
    row = conn.execute("SELECT id FROM documents WHERE path = ?", (str(path),)).fetchone()
    if not row:
        return
    rowid = row[0]
    conn.execute("DELETE FROM documents WHERE id = ?", (rowid,))
    conn.execute("DELETE FROM documents_fts WHERE rowid = ?", (rowid,))


def _make_ai(
    ai_enabled: bool,
    ai_endpoint: str,
    ai_text_model: str,
    ai_vision_model: str,
) -> LocalAISummarizer | None:
    if not ai_enabled:
        return None
    ai = LocalAISummarizer(
        endpoint=ai_endpoint,
        text_model=ai_text_model,
        vision_model=ai_vision_model,
    )
    if not ai.is_available():
        return None
    return ai


def index_single_file(
    file_path: Path,
    db_path: Path,
    ai_enabled: bool = False,
    ai_endpoint: str = "http://127.0.0.1:11434",
    ai_text_model: str = "qwen2.5:3b-instruct",
    ai_vision_model: str = "moondream",
) -> None:
    file_path = file_path.resolve()
    if should_skip_path(file_path):
        return

    db_path = db_path.resolve()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    ai = _make_ai(ai_enabled, ai_endpoint, ai_text_model, ai_vision_model)

    conn = sqlite3.connect(str(db_path), timeout=30)
    try:
        init_db(conn)
        if not file_path.exists() or not file_path.is_file():
            _remove_document(conn, file_path)
            conn.commit()
            return

        payload = _build_payload(file_path=file_path, ai=ai)
        _upsert_document(conn, payload)
        conn.commit()
    finally:
        conn.close()


def index_folder(
    root: Path,
    db_path: Path,
    ai_enabled: bool = False,
    ai_endpoint: str = "http://127.0.0.1:11434",
    ai_text_model: str = "qwen2.5:3b-instruct",
    ai_vision_model: str = "moondream",
    progress_every: int = 200,
) -> dict[str, int]:
    root = root.resolve()
    db_path = db_path.resolve()
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(db_path), timeout=30)
    try:
        init_db(conn)
        stats = {
            "scanned": 0,
            "indexed": 0,
            "updated": 0,
            "skipped": 0,
            "errors": 0,
            "ai_summaries": 0,
        }
        ai = _make_ai(ai_enabled, ai_endpoint, ai_text_model, ai_vision_model)
        last_error = ""

        for file_path in root.rglob("*"):
            if not file_path.is_file():
                continue
            if should_skip_path(file_path):
                stats["skipped"] += 1
                continue

            stats["scanned"] += 1
            try:
                existing = conn.execute(
                    "SELECT mtime, size, filehash, ai_summary FROM documents WHERE path = ?",
                    (str(file_path),),
                ).fetchone()

                if existing is not None:
                    old_mtime, old_size, _old_hash, old_ai_summary = existing
                    stat = file_path.stat()
                    needs_ai = ai is not None and (old_ai_summary or "").strip() == ""
                    if old_mtime == stat.st_mtime and old_size == stat.st_size and not needs_ai:
                        if stats["scanned"] % progress_every == 0:
                            print(
                                f"  ... {stats['scanned']} scannes "
                                f"({stats['indexed']} nouveaux, {stats['updated']} maj, "
                                f"{stats['errors']} erreurs)",
                                flush=True,
                            )
                        continue

                payload = _build_payload(file_path=file_path, ai=ai)
                if payload["ai_summary"]:
                    stats["ai_summaries"] += 1

                if existing is None:
                    _upsert_document(conn, payload)
                    stats["indexed"] += 1
                else:
                    _upsert_document(conn, payload)
                    stats["updated"] += 1

                if (stats["indexed"] + stats["updated"]) % 25 == 0:
                    conn.commit()
            except Exception as exc:
                stats["errors"] += 1
                last_error = f"{file_path.name}: {exc}"

            if stats["scanned"] % progress_every == 0:
                print(
                    f"  ... {stats['scanned']} scannes "
                    f"({stats['indexed']} nouveaux, {stats['updated']} maj, "
                    f"{stats['errors']} erreurs)",
                    flush=True,
                )
                if last_error:
                    print(f"     derniere erreur: {last_error}", flush=True)

        root_prefix = str(root).rstrip("\\/") + "\\"
        rows = conn.execute("SELECT path, id FROM documents").fetchall()
        for old_path, rowid in rows:
            if not str(old_path).lower().startswith(root_prefix.lower()):
                continue
            if not Path(old_path).exists():
                conn.execute("DELETE FROM documents WHERE id = ?", (rowid,))
                conn.execute("DELETE FROM documents_fts WHERE rowid = ?", (rowid,))

        conn.commit()
        return stats
    finally:
        conn.close()


def enrich_ai_summaries(
    db_path: Path,
    ai_endpoint: str = "http://127.0.0.1:11434",
    ai_text_model: str = "qwen2.5:3b-instruct",
    ai_vision_model: str = "moondream",
    limit: int = 50,
    categories: list[str] | None = None,
) -> dict[str, int]:
    """Ajoute des resumes IA uniquement aux fichiers qui n'en ont pas encore."""
    db_path = db_path.resolve()
    ai = _make_ai(True, ai_endpoint, ai_text_model, ai_vision_model)
    if ai is None:
        raise RuntimeError("Ollama inaccessible. Verifie que le service tourne.")

    conn = sqlite3.connect(str(db_path), timeout=30)
    try:
        init_db(conn)
        query = "SELECT path, category FROM documents WHERE TRIM(ai_summary) = ''"
        params: list = []
        if categories:
            placeholders = ",".join("?" for _ in categories)
            query += f" AND category IN ({placeholders})"
            params.extend(categories)
        query += " ORDER BY id ASC LIMIT ?"
        params.append(limit)

        rows = conn.execute(query, params).fetchall()
        stats = {"candidates": len(rows), "enriched": 0, "errors": 0, "missing": 0}

        for path_str, category in rows:
            path = Path(path_str)
            if not path.exists() or not path.is_file():
                stats["missing"] += 1
                continue
            try:
                payload = _build_payload(path, ai)
                if not payload["ai_summary"]:
                    stats["errors"] += 1
                    print(f"  ! {path.name}: resume vide (modele occupe ou echec)", flush=True)
                    continue
                _upsert_document(conn, payload)
                conn.commit()
                stats["enriched"] += 1
                print(f"  + {path.name}: {payload['ai_summary'][:120]}", flush=True)
            except Exception as exc:
                stats["errors"] += 1
                print(f"  ! {path.name}: {exc}", flush=True)
        return stats
    finally:
        conn.close()
