"""Lightweight SQLite memory — always available, zero extra deps. Resilient path fallback."""

from __future__ import annotations

import json
import os
import sqlite3
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from mou.config.settings import Settings
from mou.core.memory.base import MemoryStore
from mou.utils.logger import logger


def _resolve_db_path(preferred: Path) -> Path:
    """Try preferred path; fall back to ~/.mou then /tmp if not writable."""
    candidates = [
        preferred,
        Path.home() / ".mou" / "mou.db",
        Path(tempfile.gettempdir()) / "mou_ai" / "mou.db",
    ]
    for path in candidates:
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            test = path.parent / ".write_test"
            test.write_text("ok", encoding="utf-8")
            test.unlink(missing_ok=True)
            return path
        except OSError as exc:
            logger.debug("DB path not writable %s: %s", path, exc)
    # Last resort — in-memory (session only)
    logger.warning("No writable path for SQLite; using in-memory DB (non-persistent)")
    return Path(":memory:")


class SQLiteMemory(MemoryStore):
    def __init__(self, db_path: Optional[Path] = None) -> None:
        preferred = Path(db_path) if db_path else Path(Settings.SQLITE_PATH)
        self.path = _resolve_db_path(preferred) if str(preferred) != ":memory:" else preferred
        uri = str(self.path)
        if uri == ":memory:":
            self._conn = sqlite3.connect(":memory:", check_same_thread=False)
        else:
            self._conn = sqlite3.connect(
                uri,
                check_same_thread=False,
                timeout=30,
            )
            self._conn.execute("PRAGMA journal_mode=WAL")
            self._conn.execute("PRAGMA synchronous=NORMAL")
            self._conn.execute("PRAGMA busy_timeout=5000")
        self._conn.row_factory = sqlite3.Row
        self._init_schema()
        logger.info("Memory DB: %s", self.path)

    def _init_schema(self) -> None:
        cur = self._conn.cursor()
        cur.executescript(
            """
            CREATE TABLE IF NOT EXISTS turns (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                meta TEXT,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS preferences (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS facts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                content TEXT NOT NULL,
                tags TEXT,
                created_at TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_turns_created ON turns(created_at);
            """
        )
        self._conn.commit()

    def add_turn(self, role: str, content: str, meta: Optional[Dict[str, Any]] = None) -> None:
        cur = self._conn.cursor()
        cur.execute(
            "INSERT INTO turns (role, content, meta, created_at) VALUES (?, ?, ?, ?)",
            (
                role,
                content,
                json.dumps(meta or {}, ensure_ascii=False),
                datetime.now(timezone.utc).isoformat(),
            ),
        )
        self._conn.commit()
        limit = Settings.MAX_MEMORY_TURNS * 3
        cur.execute(
            "DELETE FROM turns WHERE id NOT IN (SELECT id FROM turns ORDER BY id DESC LIMIT ?)",
            (limit,),
        )
        self._conn.commit()

    def get_recent(self, limit: int = 20) -> List[Dict[str, Any]]:
        cur = self._conn.cursor()
        cur.execute(
            "SELECT role, content, meta, created_at FROM turns ORDER BY id DESC LIMIT ?",
            (limit,),
        )
        rows = cur.fetchall()
        result = []
        for r in reversed(rows):
            result.append(
                {
                    "role": r["role"],
                    "content": r["content"],
                    "meta": json.loads(r["meta"] or "{}"),
                    "created_at": r["created_at"],
                }
            )
        return result

    def set_preference(self, key: str, value: str) -> None:
        cur = self._conn.cursor()
        cur.execute(
            """
            INSERT INTO preferences (key, value, updated_at) VALUES (?, ?, ?)
            ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at
            """,
            (key, value, datetime.now(timezone.utc).isoformat()),
        )
        self._conn.commit()

    def get_preference(self, key: str, default: Optional[str] = None) -> Optional[str]:
        cur = self._conn.cursor()
        cur.execute("SELECT value FROM preferences WHERE key = ?", (key,))
        row = cur.fetchone()
        return row["value"] if row else default

    def clear_conversation(self) -> None:
        self._conn.execute("DELETE FROM turns")
        self._conn.commit()
        logger.info("Conversation turns cleared")

    def search(self, query: str, limit: int = 5) -> List[Dict[str, Any]]:
        cur = self._conn.cursor()
        like = f"%{query}%"
        cur.execute(
            """
            SELECT role, content, meta, created_at FROM turns
            WHERE content LIKE ? ORDER BY id DESC LIMIT ?
            """,
            (like, limit),
        )
        return [
            {
                "role": r["role"],
                "content": r["content"],
                "meta": json.loads(r["meta"] or "{}"),
                "created_at": r["created_at"],
            }
            for r in cur.fetchall()
        ]

    def add_fact(self, content: str, tags: Optional[List[str]] = None) -> None:
        cur = self._conn.cursor()
        cur.execute(
            "INSERT INTO facts (content, tags, created_at) VALUES (?, ?, ?)",
            (
                content,
                json.dumps(tags or [], ensure_ascii=False),
                datetime.now(timezone.utc).isoformat(),
            ),
        )
        self._conn.commit()

    def close(self) -> None:
        try:
            self._conn.close()
        except Exception:
            pass
