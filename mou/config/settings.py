"""Centralized configuration. Env-driven + runtime overrides from hardware profiler."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict, Optional

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = BASE_DIR / "data"
LOG_DIR = BASE_DIR / "logs"
PLUGINS_DIR = Path(__file__).resolve().parents[1] / "plugins"

DATA_DIR.mkdir(parents=True, exist_ok=True)
LOG_DIR.mkdir(parents=True, exist_ok=True)


class Settings:
    """Singleton-style settings. Mutated at runtime by HardwareProfiler."""

    # Identity
    ASSISTANT_NAME: str = os.getenv("ASSISTANT_NAME", "MOU")
    SYSTEM_LANGUAGE: str = os.getenv("SYSTEM_LANGUAGE", "bn")  # bn | en

    # API Keys (never hardcode)
    GROQ_API_KEY: Optional[str] = os.getenv("GROQ_API_KEY")
    GEMINI_API_KEY: Optional[str] = os.getenv("GEMINI_API_KEY")
    OPENROUTER_API_KEY: Optional[str] = os.getenv("OPENROUTER_API_KEY")
    OPENAI_API_KEY: Optional[str] = os.getenv("OPENAI_API_KEY")
    PORCUPINE_ACCESS_KEY: Optional[str] = os.getenv("PORCUPINE_ACCESS_KEY")
    WAKE_WORD: str = os.getenv("WAKE_WORD", "mou")
    # Free Edge TTS voices (no API key)
    TTS_VOICE_BN: str = os.getenv("TTS_VOICE_BN", "bn-BD-NabanitaNeural")
    TTS_VOICE_EN: str = os.getenv("TTS_VOICE_EN", "en-US-AriaNeural")
    TTS_VOICE_GENDER: str = os.getenv("TTS_VOICE_GENDER", "female")  # female|male shortcut

    # Cloud models (free-tier friendly defaults)
    GROQ_MODEL: str = os.getenv("GROQ_MODEL", "llama-3.1-8b-instant")
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")
    OPENROUTER_MODEL: str = os.getenv("OPENROUTER_MODEL", "google/gemini-flash-1.5")
    OPENROUTER_BASE_URL: str = "https://openrouter.ai/api/v1"

    # Local (Ollama)
    OLLAMA_BASE_URL: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    OLLAMA_MODEL: str = os.getenv("OLLAMA_MODEL", "phi3:mini")
    OLLAMA_FALLBACK_MODELS: tuple = (
        "phi3:mini",
        "gemma2:2b",
        "qwen2:0.5b",
        "qwen2:1.5b",
        "llama3.2:1b",
    )

    # Runtime (overridden by HardwareProfiler)
    HARDWARE_TIER: str = "unknown"  # low | mid | high
    MAX_CONTEXT_TOKENS: int = 4096
    MAX_THREADS: int = 4
    PREFER_CLOUD: bool = True
    ENABLE_VECTOR_MEMORY: bool = False
    LOCAL_ONLY: bool = False

    # Memory
    SQLITE_PATH: Path = DATA_DIR / "mou.db"
    MAX_MEMORY_TURNS: int = int(os.getenv("MAX_MEMORY_TURNS", "20"))
    VECTOR_COLLECTION: str = "mou_memory"

    # Network
    REQUEST_TIMEOUT: int = int(os.getenv("REQUEST_TIMEOUT", "30"))
    API_RETRY_COUNT: int = 2

    # Paths
    PLUGINS_DIR: Path = PLUGINS_DIR
    DATA_DIR: Path = DATA_DIR

    @classmethod
    def apply_hardware_profile(cls, profile: Dict[str, Any]) -> None:
        """Apply dynamic adaptation from HardwareProfiler."""
        cls.HARDWARE_TIER = profile.get("tier", "mid")
        cls.MAX_CONTEXT_TOKENS = profile.get("max_context_tokens", 4096)
        cls.MAX_THREADS = profile.get("max_threads", 4)
        cls.PREFER_CLOUD = profile.get("prefer_cloud", True)
        cls.ENABLE_VECTOR_MEMORY = profile.get("enable_vector_memory", False)
        cls.LOCAL_ONLY = profile.get("local_only", False)

        # Prefer lighter local model on low-spec
        if cls.HARDWARE_TIER == "low":
            cls.OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2:0.5b")
        elif cls.HARDWARE_TIER == "mid":
            cls.OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "phi3:mini")
        else:
            cls.OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "gemma2:2b")

    @classmethod
    def has_any_cloud_key(cls) -> bool:
        return any([cls.GROQ_API_KEY, cls.GEMINI_API_KEY, cls.OPENROUTER_API_KEY, cls.OPENAI_API_KEY])

    @classmethod
    def to_dict(cls) -> Dict[str, Any]:
        return {
            "assistant": cls.ASSISTANT_NAME,
            "tier": cls.HARDWARE_TIER,
            "max_context": cls.MAX_CONTEXT_TOKENS,
            "max_threads": cls.MAX_THREADS,
            "prefer_cloud": cls.PREFER_CLOUD,
            "local_only": cls.LOCAL_ONLY,
            "vector_memory": cls.ENABLE_VECTOR_MEMORY,
            "ollama_model": cls.OLLAMA_MODEL,
            "cloud_keys_present": cls.has_any_cloud_key(),
        }
