"""Save API keys from GUI → .env + reload Settings runtime."""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Dict, Optional

from mou.config.settings import Settings, BASE_DIR
from mou.utils.logger import logger

ENV_PATH = BASE_DIR / ".env"

# Keys the GUI can edit
EDITABLE_KEYS = (
    "GROQ_API_KEY",
    "GEMINI_API_KEY",
    "OPENROUTER_API_KEY",
    "OPENAI_API_KEY",
    "PORCUPINE_ACCESS_KEY",
    "GROQ_MODEL",
    "GEMINI_MODEL",
    "OPENROUTER_MODEL",
    "OLLAMA_MODEL",
    "OLLAMA_BASE_URL",
    "ASSISTANT_NAME",
    "TTS_VOICE_BN",
    "TTS_VOICE_EN",
    "WAKE_WORD",
)


def read_env_file() -> Dict[str, str]:
    data: Dict[str, str] = {}
    if not ENV_PATH.exists():
        return data
    for line in ENV_PATH.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, _, v = line.partition("=")
        data[k.strip()] = v.strip().strip('"').strip("'")
    return data


def write_env_keys(updates: Dict[str, str]) -> Path:
    """Merge updates into .env (create if missing). Returns path."""
    current = read_env_file()
    for k, v in updates.items():
        if k not in EDITABLE_KEYS:
            continue
        if v is None:
            continue
        current[k] = str(v).strip()

    lines = ["# MOU .env — managed by Control Panel", ""]
    for k in EDITABLE_KEYS:
        if k in current and current[k] != "":
            lines.append(f"{k}={current[k]}")
    # keep unknown keys
    for k, v in current.items():
        if k not in EDITABLE_KEYS and v:
            lines.append(f"{k}={v}")

    ENV_PATH.parent.mkdir(parents=True, exist_ok=True)
    ENV_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")
    logger.info("Wrote .env at %s", ENV_PATH)
    return ENV_PATH


def apply_to_settings(updates: Dict[str, str]) -> None:
    """Hot-reload into Settings + os.environ (no process restart for keys)."""
    for k, v in updates.items():
        if k not in EDITABLE_KEYS:
            continue
        val = (v or "").strip()
        os.environ[k] = val
        if hasattr(Settings, k):
            setattr(Settings, k, val if val else None)


def mask_key(value: Optional[str]) -> str:
    if not value:
        return ""
    if len(value) <= 8:
        return "••••••••"
    return value[:4] + "••••" + value[-4:]


def public_settings() -> Dict[str, str]:
    """Values for GUI (keys masked)."""
    env = read_env_file()
    out = {}
    for k in EDITABLE_KEYS:
        raw = env.get(k) or getattr(Settings, k, None) or os.getenv(k) or ""
        raw = str(raw) if raw else ""
        if "KEY" in k and raw:
            out[k] = mask_key(raw)
            out[k + "_SET"] = "1"
        else:
            out[k] = raw
            out[k + "_SET"] = "1" if raw else "0"
    return out
