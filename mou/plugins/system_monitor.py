"""RAM / CPU / disk status."""

from __future__ import annotations

from typing import Any, Dict

from mou.plugins.base_plugin import BasePlugin

try:
    import psutil
    _OK = True
except ImportError:
    _OK = False


class SystemMonitorPlugin(BasePlugin):
    name = "system_monitor"
    description = "RAM, CPU, ডিস্ক স্ট্যাটাস"

    def run(self, params: Dict[str, Any]) -> Dict[str, Any]:
        if not _OK:
            return {"success": False, "message": "psutil ইনস্টল করো: pip install psutil", "data": None}
        mem = psutil.virtual_memory()
        swap = psutil.swap_memory()
        cpu = psutil.cpu_percent(interval=0.3)
        cores = psutil.cpu_count(logical=True) or 1
        freq = psutil.cpu_freq()
        disks = []
        for part in psutil.disk_partitions(all=False):
            try:
                u = psutil.disk_usage(part.mountpoint)
                disks.append({
                    "mount": part.mountpoint,
                    "total_gb": round(u.total / 1024**3, 2),
                    "used_gb": round(u.used / 1024**3, 2),
                    "percent": u.percent,
                })
            except (PermissionError, OSError):
                continue
        lines = [
            "── সিস্টেম স্ট্যাটাস ──",
            f"RAM  : {round(mem.used/1024**3,2)} / {round(mem.total/1024**3,2)} GB ({mem.percent}%) — খালি {round(mem.available/1024**3,2)} GB",
            f"Swap : {swap.percent}%",
            f"CPU  : {cpu}%  |  কোর: {cores}" + (f"  |  {round(freq.current,1)} MHz" if freq else ""),
            "ডিস্ক:",
        ]
        for d in disks[:6]:
            lines.append(f"  • {d['mount']}: {d['used_gb']}/{d['total_gb']} GB ({d['percent']}%)")
        hints = []
        if mem.percent >= 90:
            hints.append("⚠ RAM প্রায় পূর্ণ")
        if cpu >= 90:
            hints.append("⚠ CPU ব্যস্ত")
        for d in disks:
            if d["percent"] >= 90:
                hints.append(f"⚠ ডিস্ক পূর্ণ: {d['mount']}")
        lines.extend(["পরামর্শ:"] + [f"  {h}" for h in hints] if hints else ["স্বাস্থ্য: ঠিক আছে ✓"])
        return {"success": True, "message": "\n".join(lines), "data": {"ram_percent": mem.percent, "cpu": cpu}}
