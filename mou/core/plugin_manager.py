"""Dynamic plugin loader — scans mou/plugins/*.py."""

from __future__ import annotations

import importlib.util
import inspect
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

from mou.config.settings import Settings
from mou.plugins.base_plugin import BasePlugin
from mou.utils.logger import logger


class PluginManager:
    def __init__(self, plugins_dir: Optional[Path] = None, context: Optional[Dict[str, Any]] = None) -> None:
        self.plugins_dir = Path(plugins_dir or Settings.PLUGINS_DIR)
        self.context = context or {}
        self._plugins: Dict[str, BasePlugin] = {}

    def discover(self) -> Dict[str, BasePlugin]:
        self.plugins_dir.mkdir(parents=True, exist_ok=True)
        self._plugins.clear()
        root = str(Path(__file__).resolve().parents[2])
        if root not in sys.path:
            sys.path.insert(0, root)

        for path in sorted(self.plugins_dir.glob("*.py")):
            if path.name.startswith("_") or path.name == "base_plugin.py":
                continue
            self._load(path)
        logger.info("Plugins: %s", list(self._plugins.keys()) or "none")
        return self._plugins

    def _load(self, path: Path) -> None:
        mod_name = f"mou.plugins.{path.stem}"
        try:
            spec = importlib.util.spec_from_file_location(mod_name, path)
            if not spec or not spec.loader:
                return
            mod = importlib.util.module_from_spec(spec)
            sys.modules[mod_name] = mod
            spec.loader.exec_module(mod)
            for _, obj in inspect.getmembers(mod, inspect.isclass):
                if issubclass(obj, BasePlugin) and obj is not BasePlugin:
                    inst = obj(context=self.context)
                    self._plugins[inst.name or path.stem] = inst
        except Exception as exc:
            logger.error("Plugin load failed %s: %s", path.name, exc)

    def get(self, name: str) -> Optional[BasePlugin]:
        return self._plugins.get(name)

    def dispatch(self, name: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        plugin = self.get(name)
        if not plugin:
            return {"success": False, "message": f"প্লাগইন নেই: {name}", "data": None}
        try:
            return plugin.run(params or {})
        except Exception as exc:
            logger.error("Plugin %s error: %s", name, exc)
            return {"success": False, "message": str(exc), "data": None}

    def list_plugins(self) -> List[Dict[str, str]]:
        return [{"name": p.name, "description": p.description, "version": p.version} for p in self._plugins.values()]

    @property
    def names(self) -> List[str]:
        return list(self._plugins.keys())
