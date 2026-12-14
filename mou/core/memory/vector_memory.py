"""
Optional vector memory (Chroma). Only activated when Settings.ENABLE_VECTOR_MEMORY=True
and chromadb is installed. Falls back silently otherwise.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional

from mou.config.settings import Settings
from mou.core.memory.base import MemoryStore
from mou.core.memory.sqlite_memory import SQLiteMemory
from mou.utils.logger import logger

_HAS_CHROMA = False
try:
    import chromadb
    from chromadb.config import Settings as ChromaSettings

    _HAS_CHROMA = True
except ImportError:
    pass


class VectorMemory(MemoryStore):
    """Decorator over SQLite + Chroma for semantic search when resources allow."""

    def __init__(self, sqlite: Optional[SQLiteMemory] = None) -> None:
        self._sql = sqlite or SQLiteMemory()
        self._chroma = None
        self._collection = None
        if Settings.ENABLE_VECTOR_MEMORY and _HAS_CHROMA:
            try:
                persist = Settings.DATA_DIR / "chroma"
                persist.mkdir(parents=True, exist_ok=True)
                self._chroma = chromadb.PersistentClient(
                    path=str(persist),
                    settings=ChromaSettings(anonymized_telemetry=False),
                )
                self._collection = self._chroma.get_or_create_collection(
                    Settings.VECTOR_COLLECTION,
                    metadata={"hnsw:space": "cosine"},
                )
                logger.info("Vector memory (Chroma) enabled")
            except Exception as exc:
                logger.warning("Chroma init failed, using SQLite only: %s", exc)

    def add_turn(self, role: str, content: str, meta: Optional[Dict[str, Any]] = None) -> None:
        self._sql.add_turn(role, content, meta)
        if self._collection is not None and role in ("user", "assistant"):
            try:
                doc_id = f"{role}_{len(self._sql.get_recent(1000))}"
                self._collection.add(
                    documents=[content],
                    ids=[doc_id],
                    metadatas=[{"role": role}],
                )
            except Exception as exc:
                logger.debug("Vector add failed: %s", exc)

    def get_recent(self, limit: int = 20) -> List[Dict[str, Any]]:
        return self._sql.get_recent(limit)

    def set_preference(self, key: str, value: str) -> None:
        self._sql.set_preference(key, value)

    def get_preference(self, key: str, default: Optional[str] = None) -> Optional[str]:
        return self._sql.get_preference(key, default)

    def clear_conversation(self) -> None:
        self._sql.clear_conversation()
        if self._collection is not None:
            try:
                existing = self._collection.get()
                if existing and existing["ids"]:
                    self._collection.delete(ids=existing["ids"])
            except Exception:
                pass

    def search(self, query: str, limit: int = 5) -> List[Dict[str, Any]]:
        if self._collection is not None:
            try:
                res = self._collection.query(query_texts=[query], n_results=limit)
                docs = res.get("documents", [[]])[0]
                metas = res.get("metadatas", [[]])[0]
                return [
                    {"role": m.get("role", "unknown"), "content": d, "meta": m}
                    for d, m in zip(docs, metas)
                ]
            except Exception as exc:
                logger.debug("Vector search failed: %s", exc)
        return self._sql.search(query, limit)


def create_memory() -> MemoryStore:
    if Settings.ENABLE_VECTOR_MEMORY and _HAS_CHROMA:
        return VectorMemory()
    return SQLiteMemory()
