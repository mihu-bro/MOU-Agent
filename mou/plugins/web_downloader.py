"""Download file from URL."""

from __future__ import annotations

import re
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict
from urllib.parse import unquote, urlparse

from mou.config.settings import Settings
from mou.plugins.base_plugin import BasePlugin

_MAX = 200 * 1024 * 1024

try:
    import requests
    _REQ = True
except ImportError:
    _REQ = False


class WebDownloaderPlugin(BasePlugin):
    name = "web_downloader"
    description = "URL থেকে ফাইল ডাউনলোড"

    def run(self, params: Dict[str, Any]) -> Dict[str, Any]:
        url = params.get("url") or (params.get("urls") or [None])[0]
        if not url:
            return {"success": False, "message": "URL দিন: download https://...", "data": None}
        url = str(url).strip()
        if urlparse(url).scheme not in ("http", "https"):
            return {"success": False, "message": "শুধু http/https", "data": None}
        dest_dir = Path.home() / "Downloads"
        if not dest_dir.is_dir():
            dest_dir = Settings.DATA_DIR
        dest_dir.mkdir(parents=True, exist_ok=True)
        name = Path(unquote(urlparse(url).path)).name or "download.bin"
        name = re.sub(r"[^\w.\-() ]+", "_", name).strip("._")[:180] or "download.bin"
        dest = dest_dir / name
        n = 1
        while dest.exists():
            dest = dest_dir / f"{Path(name).stem}_{n}{Path(name).suffix}"
            n += 1
        try:
            size = self._dl(url, dest)
            return {
                "success": True,
                "message": f"ডাউনলোড ✓\n{dest}\nসাইজ: {size/1024:.1f} KB",
                "data": {"path": str(dest), "bytes": size},
            }
        except Exception as exc:
            if dest.exists():
                dest.unlink(missing_ok=True)
            return {"success": False, "message": f"ব্যর্থ: {exc}", "data": None}

    def _dl(self, url: str, dest: Path) -> int:
        headers = {"User-Agent": "MOU/1.0"}
        if _REQ:
            with requests.get(url, stream=True, timeout=60, headers=headers) as r:
                r.raise_for_status()
                total = 0
                with open(dest, "wb") as f:
                    for chunk in r.iter_content(65536):
                        if chunk:
                            total += len(chunk)
                            if total > _MAX:
                                raise ValueError("ফাইল খুব বড়")
                            f.write(chunk)
                return total
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=60) as resp, open(dest, "wb") as f:
            total = 0
            while True:
                chunk = resp.read(65536)
                if not chunk:
                    break
                total += len(chunk)
                if total > _MAX:
                    raise ValueError("ফাইল খুব বড়")
                f.write(chunk)
            return total
