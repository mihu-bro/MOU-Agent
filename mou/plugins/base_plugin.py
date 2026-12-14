"""Base plugin interface."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict, Optional


class BasePlugin(ABC):
    name: str = "base"
    description: str = ""
    version: str = "1.0.0"

    def __init__(self, context: Optional[Dict[str, Any]] = None) -> None:
        self.context = context or {}

    @abstractmethod
    def run(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Return {"success": bool, "message": str, "data": Any}."""
        ...

    def can_handle(self, text: str) -> bool:
        return False

    def execute(self, **kwargs: Any) -> Dict[str, Any]:
        return self.run(kwargs)
