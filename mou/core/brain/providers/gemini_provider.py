"""Google Gemini provider (free tier)."""

from __future__ import annotations

from typing import Dict, List, Optional

from mou.config.settings import Settings
from mou.core.brain.providers.base import LLMProvider
from mou.utils.logger import logger

try:
    import google.generativeai as genai
    _HAS_GEMINI = True
except ImportError:
    _HAS_GEMINI = False


class GeminiProvider(LLMProvider):
    name = "gemini"

    def __init__(self) -> None:
        self._model = None
        if _HAS_GEMINI and Settings.GEMINI_API_KEY:
            try:
                genai.configure(api_key=Settings.GEMINI_API_KEY)
                self._model = genai.GenerativeModel(Settings.GEMINI_MODEL)
            except Exception as exc:
                logger.warning("Gemini init failed: %s", exc)

    def is_available(self) -> bool:
        return self._model is not None

    def generate(
        self,
        messages: List[Dict[str, str]],
        *,
        max_tokens: int = 1024,
        temperature: float = 0.7,
    ) -> Optional[str]:
        if not self._model:
            return None
        try:
            # Convert OpenAI-style messages to Gemini history + last user turn
            history = []
            last_user = ""
            for m in messages:
                role = m.get("role", "user")
                content = m.get("content", "")
                if role == "system":
                    history.append({"role": "user", "parts": [f"[System]\n{content}"]})
                    history.append({"role": "model", "parts": ["Understood."]})
                elif role == "user":
                    last_user = content
                elif role == "assistant":
                    if last_user:
                        history.append({"role": "user", "parts": [last_user]})
                        history.append({"role": "model", "parts": [content]})
                        last_user = ""
            if not last_user and messages:
                last_user = messages[-1].get("content", "")

            chat = self._model.start_chat(history=history)
            resp = chat.send_message(
                last_user,
                generation_config={
                    "max_output_tokens": min(max_tokens, Settings.MAX_CONTEXT_TOKENS),
                    "temperature": temperature,
                },
            )
            return resp.text
        except Exception as exc:
            logger.error("Gemini generate failed: %s", exc)
            return None
