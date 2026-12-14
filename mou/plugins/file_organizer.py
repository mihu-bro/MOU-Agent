"""Organize files by extension."""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any, Dict

from mou.config.intents import FILE_CATEGORIES
from mou.config.settings import Settings
from mou.plugins.base_plugin import BasePlugin


class FileOrganizerPlugin(BasePlugin):
    name = "file_organizer"
    description = "ফাইল এক্সটেনশন অনুযায়ী সাজায়"

    def run(self, params: Dict[str, Any]) -> Dict[str, Any]:
        raw = params.get("path") or params.get("folder")
        root = Path(raw).expanduser().resolve() if raw else (Path.home() / "Downloads")
        if not root.is_dir():
            # fallback to data dir if Downloads missing
            if not root.exists():
                root = Settings.DATA_DIR
            else:
                return {"success": False, "message": f"ফোল্ডার নেই: {root}", "data": None}
        ext_map = {e.lower(): cat for cat, exts in FILE_CATEGORIES.items() for e in exts}
        moved: Dict[str, int] = {}
        errors = []
        for item in list(root.iterdir()):
            if not item.is_file() or item.name.startswith("."):
                continue
            cat = ext_map.get(item.suffix.lower(), "Others")
            dest_dir = root / cat
            try:
                dest_dir.mkdir(exist_ok=True)
                dest = dest_dir / item.name
                n = 1
                while dest.exists():
                    dest = dest_dir / f"{item.stem}_{n}{item.suffix}"
                    n += 1
                shutil.move(str(item), str(dest))
                moved[cat] = moved.get(cat, 0) + 1
            except OSError as exc:
                errors.append(f"{item.name}: {exc}")
        total = sum(moved.values())
        if total == 0 and not errors:
            return {"success": True, "message": f"সাজানোর মতো ফাইল নেই।\n{root}", "data": {"moved": moved}}
        lines = [f"ফাইল সাজানো → {root}", f"মোট: {total}"]
        lines += [f"  • {c}: {n}" for c, n in sorted(moved.items())]
        if errors:
            lines.append(f"ত্রুটি: {len(errors)}")
        return {"success": not errors, "message": "\n".join(lines), "data": {"moved": moved}}
