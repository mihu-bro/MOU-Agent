"""Scaffold a Python project."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Dict

from mou.plugins.base_plugin import BasePlugin

_SAFE = re.compile(r"^[A-Za-z_][\w\-]{0,63}$")

GITIGNORE = "__pycache__/\n*.py[cod]\n.venv/\nvenv/\n.env\ndist/\nbuild/\n.pytest_cache/\n"
MAIN = 'def main() -> None:\n    print("Hello from {name}!")\n\nif __name__ == "__main__":\n    main()\n'
README = "# {name}\n\n```bash\ncd {name}\npython -m venv .venv\npip install -r requirements.txt\npython main.py\n```\n"


class ProjectBuilderPlugin(BasePlugin):
    name = "project_builder"
    description = "Python প্রজেক্ট স্ক্যাফোল্ড"

    def run(self, params: Dict[str, Any]) -> Dict[str, Any]:
        name = params.get("project_name") or params.get("name")
        if not name and params.get("paths"):
            name = Path(params["paths"][0]).name
        if not name:
            return {"success": False, "message": "নাম দিন: create project my_app", "data": None}
        name = str(name).strip().replace(" ", "_")
        if not _SAFE.match(name):
            return {"success": False, "message": f"অবৈধ নাম: {name}", "data": None}
        root = Path.cwd() / name
        if root.exists():
            return {"success": False, "message": f"আগেই আছে: {root}", "data": None}
        try:
            (root / "src" / name).mkdir(parents=True)
            (root / "tests").mkdir(parents=True)
            files = {
                root / "main.py": MAIN.format(name=name),
                root / "src" / name / "__init__.py": '"""Package."""\n',
                root / "tests" / "__init__.py": "",
                root / "tests" / "test_smoke.py": "def test_smoke():\n    assert True\n",
                root / ".gitignore": GITIGNORE,
                root / "requirements.txt": "# deps\n",
                root / "README.md": README.format(name=name),
            }
            for fp, content in files.items():
                fp.write_text(content, encoding="utf-8")
            return {
                "success": True,
                "message": f"প্রজেক্ট তৈরি: {root}\nচালাতে: cd {name} && python main.py",
                "data": {"root": str(root)},
            }
        except OSError as exc:
            return {"success": False, "message": str(exc), "data": None}
