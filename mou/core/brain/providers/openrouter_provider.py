"""OpenRouter free-tier compatible provider (OpenAI-compatible API)."""

from __future__ import annotations

from typing import Dict, List, Optional

import requests

from mou.config.settings import Settings
from mou.core.brain.providers.base import LLMProvider
from mou.utils.logger import logger


class OpenRouterProvider(LLMProvider):
    name = "openrouter"

    def __init__(self) -> None:
        self._key = Settings.OPENROUTER_API_KEY
        self._url = f"{Settings.OPENROUTER_BASE_URL}/chat/completions"

    def is_available(self) -> bool:
        return bool(self._key)

    def generate(
        self,
        messages: List[Dict[str, str]],
        *,
        max_tokens: int = 1024,
        temperature: float = 0.7,
    ) -> Optional[str]:
        if not self._key:
            return None
        headers = {
            "Authorization": f"Bearer {self._key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://github.com/mou-ai",
            "X-Title": "MOU Personal AI",
        }
        payload = {
            "model": Settings.OPENROUTER_MODEL,
            "messages": messages,
            "max_tokens": min(max_tokens, Settings.MAX_CONTEXT_TOKENS),
            "temperature": temperature,
        }
        try:
            r = requests.post(
                self._url,
                json=payload,
                headers=headers,
                timeout=Settings.REQUEST_TIMEOUT,
            )
            r.raise_for_status()
            data = r.json()
            return data["choices"][0]["message"]["content"]
        except Exception as exc:
            logger.error("OpenRouter generate failed: %s", exc)
            return None
