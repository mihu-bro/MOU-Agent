"""Memory interface."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional


class MemoryStore(ABC):
    @abstractmethod
    def add_turn(self, role: str, content: str, meta: Optional[Dict[str, Any]] = None) -> None:
        ...

    @abstractmethod
    def get_recent(self, limit: int = 20) -> List[Dict[str, Any]]:
        ...

    @abstractmethod
    def set_preference(self, key: str, value: str) -> None:
        ...

    @abstractmethod
    def get_preference(self, key: str, default: Optional[str] = None) -> Optional[str]:
        ...

    @abstractmethod
    def clear_conversation(self) -> None:
        ...

    @abstractmethod
    def search(self, query: str, limit: int = 5) -> List[Dict[str, Any]]:
        """Semantic or keyword search over stored turns / facts."""
        ...
