"""Abstract LLM provider interface."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Dict, List, Optional


class LLMProvider(ABC):
    name: str = "base"

    @abstractmethod
    def is_available(self) -> bool:
        """Fast availability check (no network if possible)."""
        ...

    @abstractmethod
    def generate(
        self,
        messages: List[Dict[str, str]],
        *,
        max_tokens: int = 1024,
        temperature: float = 0.7,
    ) -> Optional[str]:
        """Return assistant text or None on failure."""
        ...

    def health_check(self) -> bool:
        """Optional deeper check; default = is_available."""
        return self.is_available()
