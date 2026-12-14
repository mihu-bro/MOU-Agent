"""DuckDuckGo search — no API key."""

from __future__ import annotations

from typing import Any, Dict
from urllib.parse import quote_plus

import requests
from bs4 import BeautifulSoup

from mou.plugins.base_plugin import BasePlugin
from mou.utils.logger import logger


class WebSearchPlugin(BasePlugin):
    name = "web_search"
    description = "ওয়েব সার্চ (DuckDuckGo)"

    def run(self, params: Dict[str, Any]) -> Dict[str, Any]:
        query = params.get("query") or params.get("text") or ""
        if not query:
            return {"success": False, "message": "কী খুঁজবেন? search python", "data": None}
        for prefix in ("search for ", "search ", "google ", "খুঁজ ", "সার্চ করো ", "সার্চ "):
            if query.lower().startswith(prefix):
                query = query[len(prefix):].strip()
        try:
            url = f"https://html.duckduckgo.com/html/?q={quote_plus(query)}"
            r = requests.get(url, headers={"User-Agent": "MOU/1.0"}, timeout=12)
            r.raise_for_status()
            soup = BeautifulSoup(r.text, "html.parser")
            results = []
            for a in soup.select("a.result__a")[:5]:
                results.append({"title": a.get_text(strip=True), "url": a.get("href", "")})
            if not results:
                return {"success": True, "message": "কিছু পাওয়া যায়নি।", "data": []}
            summary = "\n".join(f"- {x['title']}: {x['url']}" for x in results)
            return {"success": True, "message": summary, "data": results}
        except Exception as exc:
            logger.error("web_search: %s", exc)
            return {"success": False, "message": str(exc), "data": None}
