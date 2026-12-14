"""Unified Router — Offline NLU plugins first, then Hybrid Brain."""

from __future__ import annotations

from typing import Any, Dict, List

from mou.config.settings import Settings
from mou.core.brain.hybrid_brain import HybridBrain
from mou.core.memory.base import MemoryStore
from mou.core.memory.vector_memory import create_memory
from mou.core.nlu import parse
from mou.core.plugin_manager import PluginManager
from mou.utils.logger import logger

HELP_MSG = """── MOU সাহায্য ──
Offline (API লাগে না):
  • র‍্যাম কত / system status
  • নতুন ফোল্ডার খোলো [নাম]
  • ফাইল সাজাও
  • note কাল মিটিং  |  list notes
  • download https://...
  • create project my_app
  • search python

Chat: যেকোনো প্রশ্ন (GROQ_API_KEY বা Ollama)
Voice: python -m mou --voice
Web UI: python -m mou --web
"""


class UnifiedRouter:
    def __init__(self) -> None:
        self.memory: MemoryStore = create_memory()
        self.brain = HybridBrain()
        self.plugins = PluginManager(context={"memory": self.memory, "settings": Settings})
        self.plugins.discover()

    def process(self, text: str) -> Dict[str, Any]:
        text = (text or "").strip()
        if not text:
            return self._out(False, "", "builtin", None, 0)

        low = text.lower()
        if low in ("clear", "মুছে ফেল", "clear memory", "forget memory"):
            self.memory.clear_conversation()
            return self._out(True, "মেমোরি মুছে ফেলা হয়েছে।", "builtin", "clear", 100)

        result = parse(text)

        if result.intent == "exit":
            return self._out(True, "exit", "builtin", "exit", result.confidence)
        if result.intent == "help":
            return self._out(True, HELP_MSG, "builtin", "help", result.confidence)

        if result.intent and result.plugin and result.confidence >= 62:
            out = self.plugins.dispatch(result.plugin, result.params)
            msg = out.get("message") or ""
            tag = f"\n〔offline · {result.intent} · {result.confidence}%〕"
            self._remember(text, msg, {"source": "offline", "intent": result.intent})
            return {
                "success": bool(out.get("success", True)),
                "message": msg + tag,
                "source": "offline",
                "intent": result.intent,
                "confidence": result.confidence,
                "provider": None,
                "data": out.get("data"),
            }

        history: List[Dict[str, str]] = []
        try:
            history = [
                {"role": t["role"], "content": t["content"]}
                for t in self.memory.get_recent(Settings.MAX_MEMORY_TURNS)
                if t["role"] in ("user", "assistant")
            ]
        except Exception:
            pass

        br = self.brain.generate(text, history=history)
        if br.get("response"):
            provider = br.get("provider") or "?"
            self._remember(text, br["response"], {"provider": provider})
            return {
                "success": True,
                "message": f"{br['response']}\n\n〔brain · {provider}〕",
                "source": "brain",
                "intent": "chat",
                "confidence": 100,
                "provider": provider,
                "data": None,
            }

        err = br.get("error") or "দুঃখিত, উত্তর দিতে পারছি না।"
        if not any(self.brain.status().values()):
            err += (
                "\n\nকোনো AI provider নেই।\n"
                "• .env এ GROQ_API_KEY দাও\n"
                "• বা: ollama pull phi3:mini\n"
                "• Offline কমান্ড তবু কাজ করবে।"
            )
        return self._out(False, err, "brain", "chat", 0)

    def _remember(self, user: str, assistant: str, meta: dict) -> None:
        try:
            self.memory.add_turn("user", user)
            self.memory.add_turn("assistant", assistant, meta=meta)
        except Exception as exc:
            logger.warning("memory write: %s", exc)

    @staticmethod
    def _out(ok: bool, msg: str, source: str, intent, conf: float) -> Dict[str, Any]:
        return {
            "success": ok,
            "message": msg,
            "source": source,
            "intent": intent,
            "confidence": conf,
            "provider": None,
            "data": None,
        }

    def status(self) -> Dict[str, Any]:
        return {
            "brain": self.brain.status(),
            "last_provider": self.brain.last_provider,
            "offline_plugins": self.plugins.names,
            "settings": Settings.to_dict(),
            "memory_turns": len(self.memory.get_recent(100)),
        }
