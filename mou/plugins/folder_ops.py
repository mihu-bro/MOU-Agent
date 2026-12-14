"""Create / open folder."""

from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict

from mou.plugins.base_plugin import BasePlugin

_SAFE = re.compile(r"^[A-Za-z0-9_\u0980-\u09FF][\w\u0980-\u09FF\-]{0,63}$")


class FolderOpsPlugin(BasePlugin):
    name = "folder_ops"
    description = "নতুন ফোল্ডার তৈরি ও খোলা"

    def run(self, params: Dict[str, Any]) -> Dict[str, Any]:
        name = params.get("folder_name") or params.get("name")
        parent = Path.cwd()
        if not name:
            name = "New_Folder"
            n = 1
            while (parent / name).exists():
                name = f"New_Folder_{n}"
                n += 1
        name = str(name).strip().replace(" ", "_")
        if not _SAFE.match(name):
            return {"success": False, "message": f"অবৈধ নাম: {name}", "data": None}
        target = (parent / name).resolve()
        try:
            created = False
            if target.exists():
                if not target.is_dir():
                    return {"success": False, "message": f"ফাইল আছে একই নামে: {target}", "data": None}
            else:
                target.mkdir(parents=True)
                created = True
            opened = self._open(target)
            msg = (f"নতুন ফোল্ডার তৈরি হয়েছে ✓\n{target}" if created else f"ফোল্ডার আগেই আছে:\n{target}")
            if opened:
                msg += "\nফোল্ডার খোলা হয়েছে।"
            return {"success": True, "message": msg, "data": {"path": str(target), "created": created}}
        except OSError as exc:
            return {"success": False, "message": f"ব্যর্থ: {exc}", "data": None}

    @staticmethod
    def _open(path: Path) -> bool:
        try:
            if sys.platform == "win32":
                os.startfile(path)  # type: ignore
            elif sys.platform == "darwin":
                subprocess.Popen(["open", str(path)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            else:
                subprocess.Popen(["xdg-open", str(path)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return True
        except Exception:
            return False
