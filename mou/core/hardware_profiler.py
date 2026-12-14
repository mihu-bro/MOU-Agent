"""
Runtime hardware inspection and adaptive parameter selection.
Uses psutil (required) and GPUtil (optional).
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Dict, Optional

import psutil

from mou.config.settings import Settings
from mou.utils.logger import logger

try:
    import GPUtil
    _HAS_GPUTIL = True
except ImportError:
    _HAS_GPUTIL = False


@dataclass
class HardwareProfile:
    total_ram_gb: float
    available_ram_gb: float
    cpu_count: int
    cpu_freq_mhz: float
    has_gpu: bool
    gpu_name: Optional[str]
    gpu_memory_total_mb: float
    tier: str  # low | mid | high
    max_context_tokens: int
    max_threads: int
    prefer_cloud: bool
    enable_vector_memory: bool
    local_only: bool
    recommended_local_model: str

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class HardwareProfiler:
    """Inspect machine once at startup and derive execution policy."""

    # Thresholds (GB / cores)
    LOW_RAM = 4.0
    MID_RAM = 12.0
    LOW_CPU = 2
    MID_CPU = 6

    def __init__(self) -> None:
        self._profile: Optional[HardwareProfile] = None

    def profile(self) -> HardwareProfile:
        if self._profile is not None:
            return self._profile

        mem = psutil.virtual_memory()
        total_ram = mem.total / (1024 ** 3)
        avail_ram = mem.available / (1024 ** 3)
        cpu_count = psutil.cpu_count(logical=True) or 1
        freq = psutil.cpu_freq()
        cpu_freq = freq.current if freq else 0.0

        has_gpu = False
        gpu_name = None
        gpu_mem = 0.0
        if _HAS_GPUTIL:
            try:
                gpus = GPUtil.getGPUs()
                if gpus:
                    has_gpu = True
                    gpu_name = gpus[0].name
                    gpu_mem = gpus[0].memoryTotal
            except Exception as exc:
                logger.debug("GPU probe failed: %s", exc)

        tier = self._classify(total_ram, cpu_count, has_gpu)
        params = self._params_for_tier(tier, total_ram, cpu_count)

        self._profile = HardwareProfile(
            total_ram_gb=round(total_ram, 2),
            available_ram_gb=round(avail_ram, 2),
            cpu_count=cpu_count,
            cpu_freq_mhz=round(cpu_freq, 1),
            has_gpu=has_gpu,
            gpu_name=gpu_name,
            gpu_memory_total_mb=gpu_mem,
            **params,
        )
        logger.info(
            "Hardware profile: tier=%s RAM=%.1fGB CPU=%d GPU=%s",
            self._profile.tier,
            self._profile.total_ram_gb,
            self._profile.cpu_count,
            self._profile.gpu_name or "none",
        )
        return self._profile

    def apply_to_settings(self) -> HardwareProfile:
        profile = self.profile()
        Settings.apply_hardware_profile(profile.to_dict())
        return profile

    def _classify(self, ram_gb: float, cpu: int, has_gpu: bool) -> str:
        if ram_gb < self.LOW_RAM or cpu <= self.LOW_CPU:
            return "low"
        if ram_gb >= self.MID_RAM and cpu >= self.MID_CPU:
            return "high" if has_gpu or ram_gb >= 16 else "mid"
        return "mid"

    def _params_for_tier(self, tier: str, ram_gb: float, cpu: int) -> Dict[str, Any]:
        if tier == "low":
            return {
                "tier": "low",
                "max_context_tokens": 1024,
                "max_threads": max(1, min(2, cpu)),
                "prefer_cloud": True,
                "enable_vector_memory": False,
                "local_only": False,
                "recommended_local_model": "qwen2:0.5b",
            }
        if tier == "mid":
            return {
                "tier": "mid",
                "max_context_tokens": 4096,
                "max_threads": max(2, min(4, cpu)),
                "prefer_cloud": True,
                "enable_vector_memory": ram_gb >= 8,
                "local_only": False,
                "recommended_local_model": "phi3:mini",
            }
        return {
            "tier": "high",
            "max_context_tokens": 8192,
            "max_threads": max(4, min(8, cpu)),
            "prefer_cloud": True,
            "enable_vector_memory": True,
            "local_only": False,
            "recommended_local_model": "gemma2:2b",
        }


def get_hardware_profile() -> HardwareProfile:
    return HardwareProfiler().apply_to_settings()
