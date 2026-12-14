"""
Hybrid Brain — Cloud-first with automatic local fallback.
Priority (when prefer_cloud=True):
  Groq → Gemini → OpenRouter → Ollama
When local_only or all cloud fail → Ollama only.
"""

from __future__ import annotations

from typing import Dict, List, Optional, Sequence

from mou.config.settings import Settings
from mou.core.brain.providers import (
    GeminiProvider,
    GroqProvider,
    LLMProvider,
    OllamaProvider,
    OpenRouterProvider,
)
from mou.utils.logger import logger

SYSTEM_PROMPT_BN = """তুমি MOU — একটি দক্ষ, সহায়ক ব্যক্তিগত AI এজেন্ট।
- সবসময় বাংলায় উত্তর দাও (non-technical আলোচনায়)।
- কোড, ভেরিয়েবল, কমান্ড, লগ এবং টেকনিক্যাল টার্ম ইংরেজিতে রাখো।
- সংক্ষিপ্ত, স্পষ্ট এবং কার্যকর উত্তর দাও।
- অনুমান করো না; জান না জানলে বলো।"""


class HybridBrain:
    def __init__(self) -> None:
        self._providers: List[LLMProvider] = []
        self._build_chain()
        self._last_provider: Optional[str] = None

    def _build_chain(self) -> None:
        cloud = [GroqProvider(), GeminiProvider(), OpenRouterProvider()]
        local = [OllamaProvider()]

        if Settings.LOCAL_ONLY:
            self._providers = local
        elif Settings.PREFER_CLOUD:
            self._providers = cloud + local
        else:
            self._providers = local + cloud

        available = [p.name for p in self._providers if p.is_available()]
        logger.info("Brain providers ready: %s", available or "NONE")

    def generate(
        self,
        user_message: str,
        history: Optional[Sequence[Dict[str, str]]] = None,
        *,
        max_tokens: Optional[int] = None,
        temperature: float = 0.7,
    ) -> Dict[str, Optional[str]]:
        """
        Returns {"response": str|None, "provider": str|None, "error": str|None}
        """
        max_tokens = max_tokens or min(1024, Settings.MAX_CONTEXT_TOKENS // 2)
        messages = self._build_messages(user_message, history)

        for provider in self._providers:
            if not provider.is_available():
                continue
            logger.debug("Trying provider: %s", provider.name)
            text = provider.generate(messages, max_tokens=max_tokens, temperature=temperature)
            if text:
                self._last_provider = provider.name
                return {"response": text.strip(), "provider": provider.name, "error": None}
            logger.warning("Provider %s returned empty / failed", provider.name)

        return {
            "response": None,
            "provider": None,
            "error": "All providers failed. Check API keys or start Ollama.",
        }

    def _build_messages(
        self,
        user_message: str,
        history: Optional[Sequence[Dict[str, str]]],
    ) -> List[Dict[str, str]]:
        messages: List[Dict[str, str]] = [
            {"role": "system", "content": SYSTEM_PROMPT_BN},
        ]
        if history:
            # Keep last N turns within context budget (rough char estimate)
            budget = Settings.MAX_CONTEXT_TOKENS * 3  # ~chars
            used = len(SYSTEM_PROMPT_BN)
            selected: List[Dict[str, str]] = []
            for msg in reversed(list(history)):
                c = len(msg.get("content", ""))
                if used + c > budget:
                    break
                selected.append(msg)
                used += c
            messages.extend(reversed(selected))
        messages.append({"role": "user", "content": user_message})
        return messages

    @property
    def last_provider(self) -> Optional[str]:
        return self._last_provider

    def status(self) -> Dict[str, bool]:
        return {p.name: p.is_available() for p in self._providers}
