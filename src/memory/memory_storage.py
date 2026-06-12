"""
SQLite persistence for structured memory entries.
Wraps the existing app.db via direct sqlite3 so it stays dependency-free.
"""
import json
import logging
import sqlite3
import time
import uuid
from pathlib import Path
from typing import Optional

from src.constants import APP_DB
from src.memory.memory_models import MemoryEntry

logger = logging.getLogger(__name__)

_CREATE_TABLE = """
CREATE TABLE IF NOT EXISTS memory_entries (
    id          TEXT PRIMARY KEY,
    owner       TEXT NOT NULL,
    text        TEXT NOT NULL,
    category    TEXT DEFAULT 'general',
    created_at  REAL NOT NULL,
    updated_at  REAL NOT NULL,
    metadata    TEXT DEFAULT '{}'
)
"""


def _conn() -> sqlite3.Connection:
    Path(APP_DB).parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(APP_DB, check_same_thread=False)
    con.row_factory = sqlite3.Row
    con.execute(_CREATE_TABLE)
    con.commit()
    return con


def add_entry(owner: str, text: str, category: str = "general", metadata: dict = None) -> MemoryEntry:
    entry = MemoryEntry(
        id=str(uuid.uuid4()),
        owner=owner,
        text=text,
        category=category,
        metadata=metadata or {},
    )
    with _conn() as con:
        con.execute(
            "INSERT INTO memory_entries VALUES (?,?,?,?,?,?,?)",
            (entry.id, entry.owner, entry.text, entry.category,
             entry.created_at, entry.updated_at, json.dumps(entry.metadata)),
        )
    return entry


def get_entries(owner: str, category: Optional[str] = None, limit: int = 50) -> list[MemoryEntry]:
    with _conn() as con:
        if category:
            rows = con.execute(
                "SELECT * FROM memory_entries WHERE owner=? AND category=? ORDER BY updated_at DESC LIMIT ?",
                (owner, category, limit),
            ).fetchall()
        else:
            rows = con.execute(
                "SELECT * FROM memory_entries WHERE owner=? ORDER BY updated_at DESC LIMIT ?",
                (owner, limit),
            ).fetchall()
    return [_row_to_entry(r) for r in rows]


def delete_entry(entry_id: str, owner: str) -> bool:
    with _conn() as con:
        cur = con.execute(
            "DELETE FROM memory_entries WHERE id=? AND owner=?",
            (entry_id, owner),
        )
    return cur.rowcount > 0


def _row_to_entry(row: sqlite3.Row) -> MemoryEntry:
    return MemoryEntry(
        id=row["id"],
        owner=row["owner"],
        text=row["text"],
        category=row["category"],
        created_at=row["created_at"],
        updated_at=row["updated_at"],
        metadata=json.loads(row["metadata"] or "{}"),
    )
