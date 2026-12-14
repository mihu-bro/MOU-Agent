"""Groq free-tier provider (primary cloud)."""

from __future__ import annotations

from typing import Dict, List, Optional

from mou.config.settings import Settings
from mou.core.brain.providers.base import LLMProvider
from mou.utils.logger import logger

try:
    from groq import Groq
    _HAS_GROQ = True
except ImportError:
    _HAS_GROQ = False


class GroqProvider(LLMProvider):
    name = "groq"

    def __init__(self) -> None:
        self._client = None
        if _HAS_GROQ and Settings.GROQ_API_KEY:
            try:
                self._client = Groq(api_key=Settings.GROQ_API_KEY)
            except Exception as exc:
                logger.warning("Groq client init failed: %s", exc)

    def is_available(self) -> bool:
        return self._client is not None

    def generate(
        self,
        messages: List[Dict[str, str]],
        *,
        max_tokens: int = 1024,
        temperature: float = 0.7,
    ) -> Optional[str]:
        if not self._client:
            return None
        try:
            resp = self._client.chat.completions.create(
                model=Settings.GROQ_MODEL,
                messages=messages,
                max_tokens=min(max_tokens, Settings.MAX_CONTEXT_TOKENS),
                temperature=temperature,
            )
            return resp.choices[0].message.content
        except Exception as exc:
            logger.error("Groq generate failed: %s", exc)
            return None
