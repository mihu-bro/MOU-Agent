"""Quick notes JSON store."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

from mou.config.settings import Settings
from mou.plugins.base_plugin import BasePlugin


class QuickNotesPlugin(BasePlugin):
    name = "quick_notes"
    description = "নোট / টুডু সেভ ও লিস্ট"

    def run(self, params: Dict[str, Any]) -> Dict[str, Any]:
        path = Settings.DATA_DIR / "notes.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        if params.get("list_notes"):
            notes = self._load(path)
            if not notes:
                return {"success": True, "message": "নোট নেই। যোগ: note কাল মিটিং", "data": []}
            lines = [f"── নোট ({len(notes)}) ──"]
            for i, n in enumerate(notes[-30:], 1):
                ts = n.get("created_at", "")[:19].replace("T", " ")
                lines.append(f"{i}. [{ts}] {n.get('text', '')}")
            return {"success": True, "message": "\n".join(lines), "data": notes}

        text = params.get("note_text") or params.get("text")
        if not text or not str(text).strip():
            return {"success": False, "message": "নোট লিখুন: note কাল মিটিং", "data": None}
        text = str(text).strip()
        notes = self._load(path)
        entry = {"text": text, "created_at": datetime.now(timezone.utc).isoformat()}
        notes.append(entry)
        notes = notes[-500:]
        path.write_text(json.dumps(notes, ensure_ascii=False, indent=2), encoding="utf-8")
        return {"success": True, "message": f"নোট সেভ ✓\n→ {text}", "data": entry}

    @staticmethod
    def _load(path: Path) -> List[Dict[str, Any]]:
        if not path.exists():
            return []
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            return data if isinstance(data, list) else []
        except (json.JSONDecodeError, OSError):
            return []
