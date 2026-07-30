from __future__ import annotations

import re
import sqlite3
from pathlib import Path


def normalize_fts_query(query: str) -> str:
    """Transforme une phrase naturelle en requete FTS5 OR-safe."""
    tokens = re.findall(r"[0-9A-Za-zÀ-ÿ_]{2,}", query, flags=re.UNICODE)
    if not tokens:
        return ""
    # Prefix match pour mieux retrouver les variantes.
    return " OR ".join(f"{token}*" for token in tokens[:12])


def search_documents(db_path: Path, query: str, limit: int = 10) -> list[dict]:
    db_path = db_path.resolve()
    fts_query = normalize_fts_query(query)
    if not fts_query:
        return []

    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    try:
        rows = conn.execute(
            """
            SELECT
                d.path,
                d.filename,
                d.category,
                d.ai_summary,
                bm25(documents_fts) AS score,
                snippet(documents_fts, 3, '[', ']', ' ... ', 24) AS snippet
            FROM documents_fts
            JOIN documents d ON d.id = documents_fts.rowid
            WHERE documents_fts MATCH ?
            ORDER BY score
            LIMIT ?
            """,
            (fts_query, limit),
        ).fetchall()

        return [
            {
                "path": row["path"],
                "filename": row["filename"],
                "category": row["category"],
                "score": row["score"],
                "snippet": row["snippet"],
                "ai_summary": row["ai_summary"],
            }
            for row in rows
        ]
    finally:
        conn.close()
