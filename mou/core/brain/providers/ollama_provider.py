"""Local Ollama provider (offline fallback)."""

from __future__ import annotations

from typing import Dict, List, Optional

import requests

from mou.config.settings import Settings
from mou.core.brain.providers.base import LLMProvider
from mou.utils.logger import logger


class OllamaProvider(LLMProvider):
    name = "ollama"

    def __init__(self) -> None:
        self.base_url = Settings.OLLAMA_BASE_URL.rstrip("/")
        self.model = Settings.OLLAMA_MODEL
        self._available: Optional[bool] = None

    def is_available(self) -> bool:
        if self._available is not None:
            return self._available
        try:
            r = requests.get(f"{self.base_url}/api/tags", timeout=2)
            self._available = r.status_code == 200
            if self._available:
                # Prefer configured model; fall back to any installed lightweight
                tags = {m.get("name", "") for m in r.json().get("models", [])}
                if self.model not in tags:
                    for candidate in Settings.OLLAMA_FALLBACK_MODELS:
                        if candidate in tags or any(candidate.split(":")[0] in t for t in tags):
                            self.model = candidate
                            logger.info("Ollama using available model: %s", self.model)
                            break
        except Exception:
            self._available = False
        return bool(self._available)

    def generate(
        self,
        messages: List[Dict[str, str]],
        *,
        max_tokens: int = 1024,
        temperature: float = 0.7,
    ) -> Optional[str]:
        if not self.is_available():
            return None
        try:
            r = requests.post(
                f"{self.base_url}/api/chat",
                json={
                    "model": self.model,
                    "messages": messages,
                    "stream": False,
                    "options": {
                        "num_predict": min(max_tokens, Settings.MAX_CONTEXT_TOKENS),
                        "temperature": temperature,
                        "num_ctx": Settings.MAX_CONTEXT_TOKENS,
                    },
                },
                timeout=max(Settings.REQUEST_TIMEOUT, 60),
            )
            r.raise_for_status()
            return r.json().get("message", {}).get("content")
        except Exception as exc:
            logger.error("Ollama generate failed: %s", exc)
            self._available = None  # force re-check next time
            return None
